import { useRef, useState } from "react";
import { MAX_FILE_SIZE_MB, uploadPdf } from "../api/client";
import { formatFileSize } from "../utils/formatters";
import {
  AlertTriangleIcon,
  CheckIcon,
  CloseIcon,
  UploadCloudIcon,
} from "./Icons";

export function UploadZone({ onUploadComplete }) {
  const inputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [activeFile, setActiveFile] = useState(null);
  const [uploadState, setUploadState] = useState({
    phase: "uploading",
    progress: 0,
  });
  const [feedback, setFeedback] = useState(null);

  function validateFile(file) {
    if (!file) return "No file selected.";
    const isPdf =
      file.name.toLowerCase().endsWith(".pdf") ||
      file.type === "application/pdf";
    if (!isPdf) {
      return `"${file.name}" is not a PDF. Please upload a .pdf file.`;
    }
    if (file.size === 0) {
      return `"${file.name}" is empty (0 bytes).`;
    }
    const maxBytes = MAX_FILE_SIZE_MB * 1024 * 1024;
    if (file.size > maxBytes) {
      return `"${file.name}" exceeds the ${MAX_FILE_SIZE_MB} MB limit (${formatFileSize(file.size)}).`;
    }
    return null;
  }

  async function handleFileUpload(file) {
    if (uploading || !file) return;

    const validationError = validateFile(file);
    if (validationError) {
      setFeedback({
        type: "error",
        title: "Invalid file",
        message: validationError,
      });
      return;
    }

    setFeedback(null);
    setUploading(true);
    setActiveFile(file);
    setUploadState({ phase: "uploading", progress: 0 });

    try {
      const result = await uploadPdf(file, (nextState) => {
        setUploadState(nextState);
      });

      if (result?.duplicate) {
        setFeedback({
          type: "warning",
          title: "Duplicate document detected",
          message:
            result.message ||
            `"${file.name}" matches an already indexed PDF (identical SHA-256 content) and was skipped.`,
        });
      } else if (result?.total_chunks === 0) {
        setFeedback({
          type: "warning",
          title: "No extractable text found",
          message:
            result.message ||
            `"${file.name}" was uploaded, but no text chunks could be extracted for indexing.`,
        });
      } else {
        const pageInfo =
          typeof result?.total_pages === "number"
            ? `${result.total_pages} page${result.total_pages === 1 ? "" : "s"}`
            : null;
        const chunkInfo =
          typeof result?.total_chunks === "number"
            ? `${result.total_chunks} chunk${result.total_chunks === 1 ? "" : "s"}`
            : null;
        const stats = [pageInfo, chunkInfo].filter(Boolean).join(" · ");

        setFeedback({
          type: "success",
          title: "Document uploaded & indexed",
          message: stats
            ? `"${file.name}" is ready (${stats} stored in Pinecone).`
            : result?.message || `"${file.name}" ingested successfully.`,
        });
      }

      if (typeof onUploadComplete === "function") {
        await onUploadComplete({
          filename: file.name,
          result,
        });
      }
    } catch (err) {
      setFeedback({
        type: "error",
        title: "Upload failed",
        message:
          err?.message || "An unexpected error occurred while uploading.",
      });
    } finally {
      setUploading(false);
      setActiveFile(null);
      if (inputRef.current) {
        inputRef.current.value = "";
      }
    }
  }

  function onDragOver(e) {
    e.preventDefault();
    if (!uploading) {
      setIsDragging(true);
    }
  }

  function onDragLeave(e) {
    e.preventDefault();
    setIsDragging(false);
  }

  function onDrop(e) {
    e.preventDefault();
    setIsDragging(false);
    if (uploading) return;
    const droppedFile = e.dataTransfer?.files?.[0];
    if (droppedFile) {
      handleFileUpload(droppedFile);
    }
  }

  function onFileInputChange(e) {
    const picked = e.target.files?.[0];
    if (picked) {
      handleFileUpload(picked);
    }
  }

  return (
    <section className="upload-section" aria-label="Upload PDF document">
      <div
        className={`dropzone ${isDragging ? "is-dragging" : ""} ${uploading ? "is-disabled" : ""}`}
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onDrop={onDrop}
        role="region"
        aria-busy={uploading}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,application/pdf"
          className="sr-only"
          onChange={onFileInputChange}
          disabled={uploading}
          id="pdf-upload-input"
        />

        {uploading && activeFile ? (
          <div className="upload-progress-card">
            <div className="upload-progress-top">
              <div>
                <div className="upload-progress-title">{activeFile.name}</div>
                <div className="upload-progress-meta">
                  {formatFileSize(activeFile.size)} ·{" "}
                  {uploadState.phase === "uploading"
                    ? `Uploading file (${uploadState.progress}%)...`
                    : "Parsing PDF, running OCR & indexing vectors in Pinecone..."}
                </div>
              </div>
              <span className="spinner" aria-hidden="true" />
            </div>

            <div
              className="progress-track"
              role="progressbar"
              aria-valuenow={
                uploadState.phase === "uploading"
                  ? uploadState.progress
                  : undefined
              }
              aria-valuemin={0}
              aria-valuemax={100}
            >
              <div
                className={`progress-fill ${uploadState.phase === "processing" ? "is-indeterminate" : ""}`}
                style={
                  uploadState.phase === "uploading"
                    ? { width: `${uploadState.progress}%` }
                    : undefined
                }
              />
            </div>
          </div>
        ) : (
          <div className="dropzone-content">
            <div className="dropzone-icon">
              <UploadCloudIcon size={24} />
            </div>
            <div className="dropzone-copy">
              <h3>Upload PDF documents</h3>
              <p>
                Drag and drop a PDF here, or{" "}
                <label htmlFor="pdf-upload-input" className="dropzone-link">
                  browse your files
                </label>
                .
              </p>
              <span className="dropzone-hint">
                PDF only · Up to {MAX_FILE_SIZE_MB} MB · Duplicate content is
                automatically detected
              </span>
            </div>
            <label htmlFor="pdf-upload-input" className="btn btn-primary">
              Select PDF
            </label>
          </div>
        )}
      </div>

      {feedback && (
        <div
          className={`alert alert-${feedback.type}`}
          role={feedback.type === "error" ? "alert" : "status"}
        >
          <div className="alert-icon">
            {feedback.type === "success" ? (
              <CheckIcon size={16} />
            ) : (
              <AlertTriangleIcon size={16} />
            )}
          </div>
          <div className="alert-body">
            <strong>{feedback.title}</strong>
            <p>{feedback.message}</p>
          </div>
          <button
            type="button"
            className="icon-btn"
            onClick={() => setFeedback(null)}
            aria-label="Dismiss notification"
          >
            <CloseIcon size={15} />
          </button>
        </div>
      )}
    </section>
  );
}

