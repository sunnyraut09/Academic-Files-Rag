
import os
import time
import hashlib

from backend.config import MAX_FILE_SIZE_MB

os.environ["TESSDATA_PREFIX"] = r"C:\Program Files\Tesseract-OCR\tessdata"

from backend.document_loader import load_document
from backend.document_metadata import add_metadata
from backend.chunking import split_documents
from backend.embeddings import get_embeddings
from backend.vectorstore import (
    store_chunks,
    get_pinecone_index,
    delete_document_vectors
)
from backend.document_manifest import (
    is_document_indexed,
    mark_document_indexed
)
from backend.timing import timed, log_summary


def calculate_file_hash(file_path):
    """Calculate SHA-256 of a file without loading it entirely into memory."""
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def ingest_document(file_path, force_reindex=False):
    total_start = time.perf_counter()
    timings = {}

    file_size_mb = os.path.getsize(file_path) / (1024 * 1024)

    if file_size_mb > MAX_FILE_SIZE_MB:
        raise ValueError(
            f"File is too large. Maximum allowed size is "
            f"{MAX_FILE_SIZE_MB} MB."
        )

    # 1. Calculate content hash
    with timed("ingest", "file_hash", timings):
        file_hash = calculate_file_hash(file_path)

    # 2. Check whether identical content was already indexed
    if is_document_indexed(file_hash) and not force_reindex:
        total_ingestion = time.perf_counter() - total_start

        print(
            f"[DUPLICATE] Document already indexed. "
            f"SHA-256: {file_hash}"
        )
        print(
            f"[PROFILE][ingest] total_ingestion: "
            f"{total_ingestion:.2f}s (duplicate skipped)"
        )

        log_summary("ingest", timings, status="duplicate")

        record = None
        try:
            from backend.document_manifest import get_document_record
            record = get_document_record(file_hash)
        except Exception as error:
            print(
                f"[MANIFEST WARNING] "
                f"Could not read duplicate record: {error}"
            )

        return {
            "message": "This document has already been uploaded and indexed.",
            "duplicate": True,
            "file_hash": file_hash,
            "existing_document": record
        }

    # 3. Load document (PDF parsing + OCR)
    with timed("ingest", "document_loading", timings) as info:
        documents = load_document(file_path)
        info["pages"] = len(documents) if documents else 0

    # 4. Add metadata
    with timed("ingest", "metadata", timings):
        documents = add_metadata(documents)

        # Content-based ID prevents different files with the same
        # filename from sharing Pinecone vector IDs.
        for document in documents:
            document.metadata["document_id"] = file_hash

    print(
        f"DEBUG 1: Loaded "
        f"{len(documents) if documents else 0} pages from the PDF."
    )

    # 5. Split into chunks
    with timed("ingest", "chunking", timings) as info:
        chunks = split_documents(documents)
        info["chunks"] = len(chunks) if chunks else 0

    print(
        f"DEBUG 2: Created "
        f"{len(chunks) if chunks else 0} chunks from the pages."
    )

    if not chunks:
        print("DEBUG 3: No chunks to store, stopping ingestion.")

        total_ingestion = time.perf_counter() - total_start

        print(
            f"[PROFILE][ingest] total_ingestion: "
            f"{total_ingestion:.2f}s (no chunks created)"
        )

        log_summary("ingest", timings, status="no_chunks")

        return {
            "message": "Failed: No chunks created",
            "total_pages": len(documents) if documents else 0,
            "total_chunks": 0,
            "duplicate": False
        }

    # 6. Generate embeddings
    embeddings_model = get_embeddings()

    with timed("ingest", "embedding_generation", timings) as info:
        embed_start = time.perf_counter()

        embeddings = embeddings_model.embed_documents(
            [chunk.page_content for chunk in chunks]
        )

        info["chunks"] = len(chunks)
        info["ms_per_chunk"] = round(
            (time.perf_counter() - embed_start) * 1000 / len(chunks),
            1
        )

    # 7. Initialize Pinecone and store new chunks first
    get_pinecone_index()

    with timed("ingest", "pinecone_upsert", timings) as info:
        store_chunks(chunks, embeddings)
        info["vectors"] = len(chunks)

    # 8. Remove legacy vectors only after successful upsert
    # Old vectors used MD5(filename) as document_id.
    # New vectors use SHA-256(file contents).
    if force_reindex:
        legacy_document_id = hashlib.md5(
            os.path.basename(file_path).encode()
        ).hexdigest()

        with timed("ingest", "pinecone_delete_old_vectors", timings):
            delete_document_vectors(legacy_document_id)

    # 9. Update manifest after successful indexing
    with timed("ingest", "manifest_update", timings):
        mark_document_indexed(
            file_hash=file_hash,
            source=os.path.basename(file_path),
            document_id=file_hash
        )

    # 10. Final ingestion profiling
    total_ingestion = time.perf_counter() - total_start

    print(
        f"[PROFILE][ingest] total_ingestion: "
        f"{total_ingestion:.2f}s"
    )

    log_summary("ingest", timings, status="ok")

    return {
        "message": "Document ingested successfully",
        "total_pages": len(documents),
        "total_chunks": len(chunks),
        "duplicate": False,
        "file_hash": file_hash
    }
