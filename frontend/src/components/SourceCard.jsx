import { useState } from "react";
import { getFileUrl } from "../api/client";
import { formatRelevanceScore } from "../utils/formatters";
import { CheckIcon, CopyIcon, ExternalLinkIcon, FilesIcon } from "./Icons";

const PREVIEW_LIMIT = 280;

export function SourceCard({ source, index, uploadedFilenames }) {
  const [expanded, setExpanded] = useState(false);
  const [copied, setCopied] = useState(false);

  const metadata = source?.metadata || {};
  const filename = metadata.source || "Unknown document";
  const page = metadata.page;
  const hasPage =
    page !== undefined && page !== null && String(page).trim() !== "";
  const text = (source?.text || "No source text available.").trim();
  const isLong = text.length > PREVIEW_LIMIT;
  const displayedText =
    expanded || !isLong ? text : `${text.slice(0, PREVIEW_LIMIT).trimEnd()}...`;

  const scoreInfo = formatRelevanceScore(source?.score);
  const canOpenFile =
    filename !== "Unknown document" && uploadedFilenames.has(filename);

  async function handleCopyExcerpt() {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Ignore clipboard failure.
    }
  }

  return (
    <article className="source-card">
      <div className="source-card-header">
        <div className="source-title-wrap">
          <span className="source-rank">#{index + 1}</span>
          <FilesIcon size={15} />
          {canOpenFile ? (
            <a
              href={getFileUrl(filename)}
              target="_blank"
              rel="noreferrer"
              className="source-filename-link"
              title={`Open ${filename}`}
            >
              <span>{filename}</span>
              <ExternalLinkIcon size={12} />
            </a>
          ) : (
            <span className="source-filename">{filename}</span>
          )}
        </div>

        <div className="source-badges">
          <span className={`page-badge ${hasPage ? "" : "is-muted"}`}>
            {hasPage ? `Page ${page}` : "Page unavailable"}
          </span>

          {scoreInfo && (
            <span
              className="score-badge"
              title={`Similarity score: ${scoreInfo.raw}`}
            >
              <span className="score-meter" aria-hidden="true">
                <span
                  className="score-meter-fill"
                  style={{ width: `${scoreInfo.percent}%` }}
                />
              </span>
              <span>{scoreInfo.percent}% match</span>
            </span>
          )}
        </div>
      </div>

      <p className="source-excerpt">{displayedText}</p>

      <div className="source-card-footer">
        <div className="source-footer-left">
          {isLong && (
            <button
              type="button"
              className="text-link-btn"
              onClick={() => setExpanded((prev) => !prev)}
            >
              {expanded ? "Collapse excerpt" : "Expand excerpt"}
            </button>
          )}
          {canOpenFile && (
            <a
              href={getFileUrl(filename)}
              target="_blank"
              rel="noreferrer"
              className="source-open-pdf-link"
            >
              <ExternalLinkIcon size={12} />
              <span>Open PDF</span>
            </a>
          )}
        </div>

        <button
          type="button"
          className="btn-inline-copy"
          onClick={handleCopyExcerpt}
        >
          {copied ? <CheckIcon size={13} /> : <CopyIcon size={13} />}
          <span>{copied ? "Copied" : "Copy excerpt"}</span>
        </button>
      </div>
    </article>
  );
}

