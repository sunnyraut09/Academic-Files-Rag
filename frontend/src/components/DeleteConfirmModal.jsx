import { useEffect } from "react";
import { AlertTriangleIcon, CloseIcon, TrashIcon } from "./Icons";

export function DeleteConfirmModal({
  doc,
  deleting,
  error,
  onConfirm,
  onCancel,
}) {
  useEffect(() => {
    if (!doc) return undefined;
    function handleKeyDown(e) {
      if (e.key === "Escape" && !deleting) {
        onCancel();
      }
    }
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [doc, deleting, onCancel]);

  if (!doc) return null;

  return (
    <div
      className="modal-backdrop"
      role="presentation"
      onClick={() => {
        if (!deleting) onCancel();
      }}
    >
      <div
        className="modal-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="delete-modal-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-header">
          <div className="modal-title-group">
            <span className="modal-danger-icon" aria-hidden="true">
              <TrashIcon size={18} />
            </span>
            <h2 id="delete-modal-title">Remove document?</h2>
          </div>
          <button
            type="button"
            className="icon-btn"
            onClick={onCancel}
            disabled={deleting}
            aria-label="Close dialog"
          >
            <CloseIcon size={16} />
          </button>
        </div>

        <div className="modal-body">
          <p>
            Are you sure you want to remove{" "}
            <strong className="modal-filename">{doc.name}</strong>?
          </p>
          <p className="modal-subcopy">
            This requests permanent removal of the PDF file and its indexed
            vector embeddings from the backend server.
          </p>

          {error && (
            <div className="alert alert-error" role="alert">
              <div className="alert-icon">
                <AlertTriangleIcon size={16} />
              </div>
              <div className="alert-body">
                <strong>Deletion unavailable</strong>
                <p>{error}</p>
              </div>
            </div>
          )}
        </div>

        <div className="modal-footer">
          <button
            type="button"
            className="btn btn-secondary"
            onClick={onCancel}
            disabled={deleting}
          >
            {error ? "Close" : "Cancel"}
          </button>
          <button
            type="button"
            className="btn btn-danger"
            onClick={() => onConfirm(doc)}
            disabled={deleting}
          >
            {deleting ? "Removing..." : "Remove Document"}
          </button>
        </div>
      </div>
    </div>
  );
}

