
import json
import os
import re
import tempfile
import threading

from datetime import datetime, timezone
from pathlib import Path

from backend.config import DOCUMENT_MANIFEST_PATH


_MANIFEST_LOCK = threading.Lock()

_EMPTY_MANIFEST = {
    "version": 1,
    "documents": {}
}


def _validate_hash(file_hash):
    """Validate that the supplied hash is a SHA-256 hexadecimal digest."""
    if not isinstance(file_hash, str):
        raise ValueError("File hash must be a string.")

    if not re.fullmatch(r"[a-fA-F0-9]{64}", file_hash):
        raise ValueError("Invalid SHA-256 file hash.")

    return file_hash.lower()


def _read_manifest(manifest_path):
    """Read the manifest, creating an empty structure if it does not exist."""
    manifest_path = Path(manifest_path)

    if not manifest_path.exists():
        return {
            "version": 1,
            "documents": {}
        }

    try:
        with open(manifest_path, "r", encoding="utf-8") as file:
            manifest = json.load(file)

    except json.JSONDecodeError as error:
        raise RuntimeError(
            f"Document manifest is corrupted: {manifest_path}"
        ) from error

    if not isinstance(manifest, dict):
        raise RuntimeError("Invalid document manifest structure.")

    if not isinstance(manifest.get("documents"), dict):
        raise RuntimeError("Document manifest has no valid documents section.")

    return manifest


def _write_manifest(manifest, manifest_path):
    """Write the manifest atomically to avoid partially written JSON files."""
    manifest_path = Path(manifest_path)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=manifest_path.parent,
            prefix=".document_manifest_",
            suffix=".tmp",
            delete=False
        ) as temporary_file:

            temporary_path = Path(temporary_file.name)

            json.dump(
                manifest,
                temporary_file,
                indent=4,
                ensure_ascii=False
            )

            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        os.replace(temporary_path, manifest_path)

    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()


def is_document_indexed(file_hash, manifest_path=None):
    """
    Return True if the SHA-256 hash is already recorded
    as successfully indexed.
    """
    file_hash = _validate_hash(file_hash)

    path = Path(manifest_path or DOCUMENT_MANIFEST_PATH)

    with _MANIFEST_LOCK:
        manifest = _read_manifest(path)
        return file_hash in manifest["documents"]


def get_document_record(file_hash, manifest_path=None):
    """Return the stored record for a hash, or None if it is not present."""
    file_hash = _validate_hash(file_hash)

    path = Path(manifest_path or DOCUMENT_MANIFEST_PATH)

    with _MANIFEST_LOCK:
        manifest = _read_manifest(path)
        return manifest["documents"].get(file_hash)


def mark_document_indexed(
    file_hash,
    source="",
    document_id="",
    manifest_path=None
):
    """
    Record a document only after its ingestion and Pinecone upsert succeed.
    """
    file_hash = _validate_hash(file_hash)

    path = Path(manifest_path or DOCUMENT_MANIFEST_PATH)

    record = {
        "source": str(source),
        "document_id": str(document_id),
        "indexed_at": datetime.now(timezone.utc).isoformat()
    }

    with _MANIFEST_LOCK:
        manifest = _read_manifest(path)

        manifest["documents"][file_hash] = record

        _write_manifest(manifest, path)

    return record


def validate_manifest(manifest_path=None):
    """Read and validate the manifest structure under lock."""
    path = Path(manifest_path or DOCUMENT_MANIFEST_PATH)

    with _MANIFEST_LOCK:
        return _read_manifest(path)


def remove_document_record(file_hash, manifest_path=None):
    """
    Remove a document record by SHA-256 hash if present.
    Returns the removed record dict, or None if no entry existed.
    """
    file_hash = _validate_hash(file_hash)
    path = Path(manifest_path or DOCUMENT_MANIFEST_PATH)

    with _MANIFEST_LOCK:
        manifest = _read_manifest(path)

        if file_hash not in manifest["documents"]:
            return None

        removed_record = manifest["documents"].pop(file_hash)
        _write_manifest(manifest, path)

    return removed_record


def update_document_source(file_hash, new_source, manifest_path=None):
    """
    Update the source filename for an existing manifest entry when a
    duplicate filename sharing the same content hash is deleted.
    """
    file_hash = _validate_hash(file_hash)
    path = Path(manifest_path or DOCUMENT_MANIFEST_PATH)

    with _MANIFEST_LOCK:
        manifest = _read_manifest(path)

        if file_hash not in manifest["documents"]:
            return None

        manifest["documents"][file_hash]["source"] = str(new_source)
        _write_manifest(manifest, path)
        return dict(manifest["documents"][file_hash])
