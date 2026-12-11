import { useEffect, useRef, useState } from "react";
import { getFileUrl } from "../api/client";
import { formatFileSize, formatModifiedDate } from "../utils/formatters";
import {
  CheckIcon,
  CopyIcon,
  ExternalLinkIcon,
  FilesIcon,
  MoreVerticalIcon,
  TrashIcon,
} from "./Icons";

export function DocumentCard({ doc, sessionMeta, onRequestDelete }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  const menuRef = useRef(null);

  useEffect(() => {
    if (!menuOpen) return undefined;

    function handleOutsideClick(event) {
      if (menuRef.current && !menuRef.current.contains(event.target)) {
        setMenuOpen(false);
      }
    }

    function handleEscape(event) {
      if (event.key === "Escape") {
        setMenuOpen(false);
      }
    }

    document.addEventListener("mousedown", handleOutsideClick);
    document.addEventListener("keydown", handleEscape);
    return () => {
      document.removeEventListener("mousedown", handleOutsideClick);
      document.removeEventListener("keydown", handleEscape);
    };
  }, [menuOpen]);

  async function handleCopyFilename() {
    try {
      await navigator.clipboard.writeText(doc.name);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard may be unavailable in insecure contexts.
    }
    setMenuOpen(false);
  }

  const fileUrl = getFileUrl(doc.name);

  return (
    <article className="doc-card">
      <div className="doc-card-main">
        <div className="doc-type-badge" aria-hidden="true">
          <FilesIcon size={18} />
          <span>PDF</span>
        </div>

        <div className="doc-card-info">
          <div className="doc-title-row">
            <a
              href={fileUrl}
              target="_blank"
              rel="noreferrer"
              className="doc-title-link"
              title={doc.name}
            >
              {doc.name}
            </a>
            <span className="status-pill status-pill-ready">Uploaded</span>
          </div>

          <div className="doc-meta-row">
            <span>{formatFileSize(doc.size_bytes, doc.size_mb)}</span>
            <span className="meta-dot" aria-hidden="true">
              ·
            </span>
            <span>PDF Document</span>
            <span className="meta-dot" aria-hidden="true">
              ·
            </span>
            <span>Modified {formatModifiedDate(doc.modified)}</span>
            {sessionMeta && typeof sessionMeta.total_pages === "number" && (
              <>
                <span className="meta-dot" aria-hidden="true">
                  ·
                </span>
                <span>
                  {sessionMeta.total_pages} pages · {sessionMeta.total_chunks}{" "}
                  chunks
                </span>
              </>
            )}
          </div>
        </div>
      </div>

      <div className="doc-card-actions">
        <a
          href={fileUrl}
          target="_blank"
          rel="noreferrer"
          className="btn btn-ghost btn-sm"
        >
          <ExternalLinkIcon size={14} />
          <span>Open</span>
        </a>

        <div className="menu-wrapper" ref={menuRef}>
          <button
            type="button"
            className="icon-btn"
            aria-label={`More actions for ${doc.name}`}
            aria-haspopup="menu"
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((prev) => !prev)}
          >
            <MoreVerticalIcon size={16} />
          </button>

          {menuOpen && (
            <div className="dropdown-menu" role="menu">
              <a
                href={fileUrl}
                target="_blank"
                rel="noreferrer"
                className="dropdown-item"
                role="menuitem"
                onClick={() => setMenuOpen(false)}
              >
                <ExternalLinkIcon size={14} />
                <span>Open PDF in new tab</span>
              </a>

              <button
                type="button"
                className="dropdown-item"
                role="menuitem"
                onClick={handleCopyFilename}
              >
                {copied ? <CheckIcon size={14} /> : <CopyIcon size={14} />}
                <span>{copied ? "Copied filename" : "Copy filename"}</span>
              </button>

              <div className="dropdown-divider" role="separator" />

              <button
                type="button"
                className="dropdown-item is-danger"
                role="menuitem"
                onClick={() => {
                  setMenuOpen(false);
                  onRequestDelete(doc);
                }}
              >
                <TrashIcon size={14} />
                <span>Remove document</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </article>
  );
}

