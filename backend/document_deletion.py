from pathlib import Path

from backend.config import (
    DOCUMENT_MANIFEST_PATH,
    OCR_CACHE_DIR,
    UPLOAD_DIR,
)
from backend.document_manifest import (
    get_document_record,
    remove_document_record,
    update_document_source,
    validate_manifest,
)
from backend.ingestion_pipeline import calculate_file_hash
from backend.vectorstore import delete_document_vectors


class InvalidFilenameError(ValueError):
    """Raised when a requested filename is malformed or attempts path traversal."""


class DocumentNotFoundError(FileNotFoundError):
    """Raised when the requested PDF does not exist in the uploads folder."""


class DocumentDeletionError(RuntimeError):
    """Raised when vector deletion or required cleanup fails."""


def resolve_upload_file_path(filename: str, upload_dir: Path | str) -> Path:
    """
    Validate a client-supplied filename and resolve it strictly inside upload_dir.
    Rejects empty names, path separators, traversal segments, and outside symlinks.
    """
    if not isinstance(filename, str) or not filename.strip():
        raise InvalidFilenameError("Invalid file name.")

    if (
        "\x00" in filename
        or "/" in filename
        or "\\" in filename
        or filename in {".", ".."}
        or Path(filename).name != filename
    ):
        raise InvalidFilenameError("Invalid file name.")

    upload_folder = Path(upload_dir).resolve()
    candidate = upload_folder / filename
    resolved_path = candidate.resolve()

    if (
        not resolved_path.is_relative_to(upload_folder)
        or resolved_path == upload_folder
    ):
        raise InvalidFilenameError("Invalid file name.")

    return resolved_path


def _find_other_files_with_hash(
    upload_folder: Path,
    target_path: Path,
    target_hash: str,
    target_size: int,
) -> list[Path]:
    """Return other files in upload_folder whose SHA-256 content matches target_hash."""
    matches = []

    if not upload_folder.exists():
        return matches

    for entry in sorted(upload_folder.iterdir(), key=lambda p: p.name):
        if not entry.is_file():
            continue
        if entry.resolve() == target_path:
            continue
        try:
            if entry.stat().st_size != target_size:
                continue
            if calculate_file_hash(str(entry)) == target_hash:
                matches.append(entry)
        except OSError:
            continue

    return matches


def delete_uploaded_document(
    filename: str,
    upload_dir: Path | str | None = None,
    manifest_path: Path | str | None = None,
    ocr_cache_dir: Path | str | None = None,
    vector_deleter=None,
) -> dict:
    """
    Safely delete an uploaded PDF and its associated index artifacts:
    1. Validate filename and verify file exists inside upload_dir.
    2. Compute SHA-256 content hash and inspect manifest + duplicate files.
    3. If other uploaded files share the same SHA-256 hash, remove only this
       PDF copy and preserve shared Pinecone vectors, manifest, and OCR cache.
    4. Otherwise, delete Pinecone vectors first (precise document_id filter),
       then remove the PDF file, manifest record, and OCR cache file.
    """
    upload_folder = Path(upload_dir if upload_dir is not None else UPLOAD_DIR).resolve()
    resolved_manifest_path = (
        manifest_path if manifest_path is not None else DOCUMENT_MANIFEST_PATH
    )
    resolved_ocr_cache_dir = (
        ocr_cache_dir if ocr_cache_dir is not None else OCR_CACHE_DIR
    )
    file_path = resolve_upload_file_path(filename, upload_folder)

    if not file_path.exists() or not file_path.is_file():
        raise DocumentNotFoundError("File not found.")

    file_size = file_path.stat().st_size
    file_hash = calculate_file_hash(str(file_path))

    # Validate manifest readability before making destructive changes.
    validate_manifest(manifest_path=resolved_manifest_path)
    record = get_document_record(file_hash, manifest_path=resolved_manifest_path)
    document_id = (record.get("document_id") if record else None) or file_hash

    remaining_duplicates = _find_other_files_with_hash(
        upload_folder=upload_folder,
        target_path=file_path,
        target_hash=file_hash,
        target_size=file_size,
    )

    if remaining_duplicates:
        try:
            file_path.unlink()
        except OSError as error:
            print(f"[DELETE FILE ERROR] Could not unlink '{file_path.name}': {error}")
            raise DocumentDeletionError(
                "Failed to delete the PDF file from storage."
            ) from error

        if record and record.get("source") == file_path.name:
            update_document_source(
                file_hash=file_hash,
                new_source=remaining_duplicates[0].name,
                manifest_path=resolved_manifest_path,
            )

        print(
            f"[DELETE] Removed duplicate PDF '{file_path.name}'; "
            f"preserved shared document_id={document_id} for "
            f"'{remaining_duplicates[0].name}'."
        )

        return {
            "message": (
                f"Removed '{file_path.name}'. Shared vectors and index metadata "
                f"were preserved for remaining copy '{remaining_duplicates[0].name}'."
            ),
            "filename": file_path.name,
            "document_id": document_id,
            "vectors_deleted": False,
            "manifest_removed": False,
            "ocr_cache_removed": False,
            "shared_content_remaining": True,
        }

    # Step 1: Delete Pinecone vectors first so a vector failure never leaves
    # orphaned embeddings after the local PDF disappears.
    deleter = vector_deleter or delete_document_vectors
    try:
        deleter(document_id)
    except Exception as error:
        print(
            f"[DELETE PINECONE ERROR] Failed deleting vectors for "
            f"'{file_path.name}' (document_id={document_id}): {error}"
        )
        raise DocumentDeletionError(
            "Failed to delete document vectors from Pinecone."
        ) from error

    # Step 2: Delete physical PDF from uploads directory.
    try:
        file_path.unlink()
    except OSError as error:
        print(f"[DELETE FILE ERROR] Could not unlink '{file_path.name}': {error}")
        raise DocumentDeletionError(
            "Failed to delete the PDF file from storage."
        ) from error

    # Step 3: Remove manifest entry (if recorded).
    manifest_removed = False
    try:
        removed_record = remove_document_record(
            file_hash=file_hash,
            manifest_path=resolved_manifest_path,
        )
        manifest_removed = removed_record is not None
    except Exception as error:
        print(
            f"[DELETE MANIFEST ERROR] Failed updating manifest for "
            f"'{file_path.name}': {error}"
        )
        raise DocumentDeletionError(
            "Failed to update the document manifest after file removal."
        ) from error

    # Step 4: Clean up associated OCR cache file if present.
    ocr_cache_removed = False
    ocr_dir = Path(resolved_ocr_cache_dir).resolve()
    ocr_cache_path = (ocr_dir / f"{file_hash}.json").resolve()
    if ocr_cache_path.is_relative_to(ocr_dir) and ocr_cache_path.is_file():
        try:
            ocr_cache_path.unlink()
            ocr_cache_removed = True
        except OSError as error:
            print(
                f"[DELETE OCR CACHE ERROR] Could not remove OCR cache for "
                f"'{file_path.name}': {error}"
            )
            raise DocumentDeletionError(
                "Failed to clean up the associated OCR cache file."
            ) from error

    print(
        f"[DELETE] Successfully removed '{file_path.name}' "
        f"(document_id={document_id}, manifest_removed={manifest_removed}, "
        f"ocr_cache_removed={ocr_cache_removed})."
    )

    return {
        "message": f"Document '{file_path.name}' deleted successfully.",
        "filename": file_path.name,
        "document_id": document_id,
        "vectors_deleted": True,
        "manifest_removed": manifest_removed,
        "ocr_cache_removed": ocr_cache_removed,
        "shared_content_remaining": False,
    }
