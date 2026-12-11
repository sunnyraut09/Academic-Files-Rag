
import os
import time

from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.rag import ask_rag
from backend.ingestion_pipeline import ingest_document
from backend.document_deletion import (
    DocumentDeletionError,
    DocumentNotFoundError,
    InvalidFilenameError,
    delete_uploaded_document,
)
from backend.config import (
    UPLOAD_DIR,
    ALLOWED_EXTENSIONS,
    MAX_FILE_SIZE_MB
)

router = APIRouter()


class QuestionInput(BaseModel):
    question: str = Field(..., max_length=2000)


@router.get("/")
def home():
    return {"message": "Backend is working!"}


@router.post("/ask")
def ask(request: QuestionInput):
    start_time = time.perf_counter()

    print("HELLO FROM BACKEND FOLDER!")

    try:
        result = ask_rag(request.question)

        elapsed = time.perf_counter() - start_time
        print(f"[LATENCY] /ask total: {elapsed:.2f} seconds")

        return result

    except Exception as e:
        elapsed = time.perf_counter() - start_time

        print(f"[ASK ERROR]: {e}")
        print(f"[LATENCY] /ask failed after: {elapsed:.2f} seconds")

        raise HTTPException(
            status_code=500,
            detail="The server encountered an error."
        )


def get_unique_upload_path(filename, upload_folder):
    """Avoid overwriting an existing uploaded file."""
    original_path = Path(filename)
    stem = original_path.stem
    suffix = original_path.suffix

    candidate = upload_folder / f"{stem}{suffix}"
    counter = 1

    while candidate.exists():
        candidate = upload_folder / f"{stem} ({counter}){suffix}"
        counter += 1

    return candidate


@router.post("/upload")
def upload_file(file: UploadFile = File(...)):
    start_time = time.perf_counter()
    file_path = None

    try:
        upload_folder = Path(UPLOAD_DIR)
        upload_folder.mkdir(parents=True, exist_ok=True)

        # Use only the filename, not any client-supplied directory path.
        original_filename = Path(file.filename or "").name

        if not original_filename:
            raise HTTPException(
                status_code=400,
                detail="A filename is required."
            )

        extension = Path(original_filename).suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail="Unsupported file type. Please upload a PDF."
            )

        file_path = get_unique_upload_path(
            original_filename,
            upload_folder
        )

        save_start = time.perf_counter()
        total_bytes = 0
        max_bytes = MAX_FILE_SIZE_MB * 1024 * 1024

        # Stream the upload instead of loading the entire file into memory.
        with open(file_path, "wb") as buffer:
            while True:
                content = file.file.read(1024 * 1024)

                if not content:
                    break

                total_bytes += len(content)

                if total_bytes > max_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=(
                            f"File is too large. Maximum allowed size is "
                            f"{MAX_FILE_SIZE_MB} MB."
                        )
                    )

                buffer.write(content)

        save_time = time.perf_counter() - save_start

        if total_bytes == 0:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty."
            )

        ingestion_start = time.perf_counter()

        result = ingest_document(str(file_path))

        ingestion_time = time.perf_counter() - ingestion_start

        # If it was already indexed, remove this redundant uploaded copy.
        if result.get("duplicate"):
            file_path.unlink(missing_ok=True)

        total_time = time.perf_counter() - start_time

        print(f"[LATENCY] File saving: {save_time:.2f} seconds")
        print(
            f"[LATENCY] Document ingestion: "
            f"{ingestion_time:.2f} seconds"
        )
        print(f"[LATENCY] Total upload: {total_time:.2f} seconds")

        return result

    except HTTPException:
        if file_path and file_path.exists():
            file_path.unlink(missing_ok=True)
        raise

    except Exception as e:
        if file_path and file_path.exists():
            file_path.unlink(missing_ok=True)

        total_time = time.perf_counter() - start_time

        print(f"UPLOAD ERROR: {e}")
        print(f"[LATENCY] Upload failed after: {total_time:.2f} seconds")

        raise HTTPException(
            status_code=500,
            detail="Failed to process the document."
        )

    finally:
        file.file.close()


@router.get("/files")
def list_files():
    try:
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        upload_folder = Path(UPLOAD_DIR)

        files = []

        for entry in upload_folder.iterdir():
            if entry.is_file():
                stat = entry.stat()

                files.append({
                    "name": entry.name,
                    "size_bytes": stat.st_size,
                    "size_mb": round(
                        stat.st_size / (1024 * 1024), 2
                    ),
                    "modified": datetime.fromtimestamp(
                        stat.st_mtime
                    ).isoformat()
                })

        files.sort(
            key=lambda f: f["modified"],
            reverse=True
        )

        return {"files": files}

    except Exception as e:
        print(f"LIST FILES ERROR: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to list uploaded files."
        )


@router.get("/files/{filename}")
def get_file(filename: str):
    upload_folder = Path(UPLOAD_DIR).resolve()
    file_path = (upload_folder / filename).resolve()

    # The requested file must remain inside the uploads folder.
    if not file_path.is_relative_to(upload_folder):
        raise HTTPException(
            status_code=400,
            detail="Invalid file name."
        )

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="File not found."
        )

    media_type = (
        "application/pdf"
        if file_path.suffix.lower() == ".pdf"
        else "application/octet-stream"
    )

    return FileResponse(
        path=file_path,
        media_type=media_type,
        filename=file_path.name
    )


@router.delete("/files/{filename}")
def delete_file(filename: str):
    try:
        return delete_uploaded_document(filename)

    except InvalidFilenameError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except DocumentNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error

    except DocumentDeletionError as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        ) from error

    except Exception as error:
        print(f"[DELETE UNEXPECTED ERROR]: {error}")
        raise HTTPException(
            status_code=500,
            detail="Failed to delete the document."
        ) from error
