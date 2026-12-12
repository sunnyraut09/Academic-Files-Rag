import { useMemo, useState } from "react";
import { deleteDocument } from "../api/client";
import { formatFileSize } from "../utils/formatters";
import { DeleteConfirmModal } from "./DeleteConfirmModal";
import { DocumentCard } from "./DocumentCard";
import {
  AlertTriangleIcon,
  CheckIcon,
  CloseIcon,
  FilesIcon,
  RefreshIcon,
  SearchIcon,
} from "./Icons";
import { UploadZone } from "./UploadZone";

export function DocumentsView({
  files,
  loadingFiles,
  filesError,
  sessionFileMeta,
  onRefreshFiles,
  onUploadComplete,
  onGoToAssistant,
}) {
  const [searchQuery, setSearchQuery] = useState("");
  const [sortBy, setSortBy] = useState("newest");
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState(null);
  const [deleteBanner, setDeleteBanner] = useState(null);

  const totalBytes = useMemo(
    () => files.reduce((sum, f) => sum + (Number(f.size_bytes) || 0), 0),
    [files]
  );

  const filteredFiles = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    const list = query
      ? files.filter((f) => f.name.toLowerCase().includes(query))
      : [...files];

    list.sort((a, b) => {
      if (sortBy === "name") {
        return a.name.localeCompare(b.name);
      }
      if (sortBy === "size") {
        return (b.size_bytes || 0) - (a.size_bytes || 0);
      }
      return new Date(b.modified || 0) - new Date(a.modified || 0);
    });

    return list;
  }, [files, searchQuery, sortBy]);

  async function handleConfirmDelete(doc) {
    setDeleting(true);
    setDeleteError(null);
    setDeleteBanner(null);

    try {
      const result = await deleteDocument(doc.name);
      setDeleteTarget(null);
      setDeleteBanner({
        type: "success",
        title: "Document removed",
        message:
          result?.message || `"${doc.name}" was deleted from the backend.`,
      });
      await onRefreshFiles();
    } catch (err) {
      setDeleteError(
        err?.message || `Failed to remove "${doc.name}". Please try again.`
      );
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div className="workspace-container">
      <header className="view-header">
        <div>
          <h1>Document Library</h1>
          <p className="view-subtitle">
            Upload, inspect, and manage the PDF documents powering your DocuMind
            RAG workspace.
          </p>
        </div>
        <div className="view-header-actions">
          <div className="stat-chips">
            <span className="stat-chip">
              <strong>{files.length}</strong>{" "}
              {files.length === 1 ? "PDF" : "PDFs"}
            </span>
            <span className="stat-chip">
              <strong>{formatFileSize(totalBytes)}</strong> total
            </span>
          </div>
          {files.length > 0 && (
            <button
              type="button"
              className="btn btn-secondary"
              onClick={onGoToAssistant}
            >
              Ask Questions
            </button>
          )}
        </div>
      </header>

      <UploadZone onUploadComplete={onUploadComplete} />

      {deleteBanner && (
        <div className={`alert alert-${deleteBanner.type}`} role="status">
          <div className="alert-icon">
            <CheckIcon size={16} />
          </div>
          <div className="alert-body">
            <strong>{deleteBanner.title}</strong>
            <p>{deleteBanner.message}</p>
          </div>
          <button
            type="button"
            className="icon-btn"
            onClick={() => setDeleteBanner(null)}
            aria-label="Dismiss message"
          >
            <CloseIcon size={15} />
          </button>
        </div>
      )}

      <section className="library-section" aria-label="Uploaded documents">
        <div className="library-toolbar">
          <div className="search-input-wrap">
            <SearchIcon size={15} />
            <input
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Filter documents by filename..."
              aria-label="Filter documents by filename"
            />
          </div>

          <div className="toolbar-right">
            <select
              className="select-input"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              aria-label="Sort documents"
            >
              <option value="newest">Newest first</option>
              <option value="name">Name (A–Z)</option>
              <option value="size">Largest first</option>
            </select>

            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={onRefreshFiles}
              disabled={loadingFiles}
            >
              <RefreshIcon size={14} />
              <span>{loadingFiles ? "Refreshing..." : "Refresh"}</span>
            </button>
          </div>
        </div>

        {filesError ? (
          <div className="alert alert-error" role="alert">
            <div className="alert-icon">
              <AlertTriangleIcon size={16} />
            </div>
            <div className="alert-body">
              <strong>Could not load uploaded files</strong>
              <p>{filesError}</p>
            </div>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={onRefreshFiles}
            >
              Retry
            </button>
          </div>
        ) : loadingFiles && files.length === 0 ? (
          <div className="doc-list-skeleton" aria-busy="true">
            {[1, 2, 3].map((n) => (
              <div key={n} className="skeleton-card" />
            ))}
          </div>
        ) : files.length === 0 ? (
          <div className="empty-card">
            <div className="empty-icon">
              <FilesIcon size={24} />
            </div>
            <h3>No documents uploaded yet</h3>
            <p>
              Drop a PDF lecture note, textbook chapter, or research paper above
              to index it into Pinecone.
            </p>
          </div>
        ) : filteredFiles.length === 0 ? (
          <div className="empty-card">
            <h3>No matching PDFs</h3>
            <p>No documents matched &ldquo;{searchQuery}&rdquo;.</p>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setSearchQuery("")}
            >
              Clear filter
            </button>
          </div>
        ) : (
          <div className="doc-list">
            {filteredFiles.map((doc) => (
              <DocumentCard
                key={doc.name}
                doc={doc}
                sessionMeta={sessionFileMeta[doc.name]}
                onRequestDelete={(target) => {
                  setDeleteError(null);
                  setDeleteTarget(target);
                }}
              />
            ))}
          </div>
        )}
      </section>

      <DeleteConfirmModal
        doc={deleteTarget}
        deleting={deleting}
        error={deleteError}
        onConfirm={handleConfirmDelete}
        onCancel={() => {
          if (!deleting) {
            setDeleteTarget(null);
            setDeleteError(null);
          }
        }}
      />
    </div>
  );
}

