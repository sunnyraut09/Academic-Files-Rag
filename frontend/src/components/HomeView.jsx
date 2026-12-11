import { formatFileSize } from "../utils/formatters";
import {
  ArrowRightIcon,
  BookOpenIcon,
  BrandLogo,
  FilesIcon,
  SparklesIcon,
  UploadCloudIcon,
} from "./Icons";

export function HomeView({
  files,
  loadingFiles,
  backendStatus,
  onStartAsking,
  onExploreDocuments,
}) {
  const totalBytes = files.reduce(
    (sum, doc) => sum + (Number(doc.size_bytes) || 0),
    0
  );

  return (
    <div className="home-container">
      <section className="home-hero">
        <div className="home-brand-pill">
          <BrandLogo className="brand-logo-sm" />
          <span>DocuMind · AI-Powered Document Intelligence</span>
        </div>

        <h1>Ask smarter questions across your PDFs</h1>

        <p className="home-lead">
          DocuMind turns your uploaded PDF documents into a searchable,
          grounded knowledge workspace. Ask questions in plain language and
          inspect source-backed answers with exact page references.
        </p>

        <div className="home-actions">
          <button
            type="button"
            className="btn btn-primary btn-lg"
            onClick={onStartAsking}
          >
            <SparklesIcon size={17} />
            <span>Start Asking</span>
            <ArrowRightIcon size={16} />
          </button>

          <button
            type="button"
            className="btn btn-secondary btn-lg"
            onClick={onExploreDocuments}
          >
            <FilesIcon size={17} />
            <span>Explore Documents</span>
          </button>
        </div>

        <div className="home-overview-bar" aria-label="Library overview">
          <div className="home-overview-item">
            <span className="home-overview-label">Uploaded Documents</span>
            <strong className="home-overview-value">
              {loadingFiles
                ? "Checking..."
                : `${files.length} ${files.length === 1 ? "PDF" : "PDFs"}`}
            </strong>
          </div>

          <div className="home-overview-divider" aria-hidden="true" />

          <div className="home-overview-item">
            <span className="home-overview-label">Library Size</span>
            <strong className="home-overview-value">
              {loadingFiles ? "—" : formatFileSize(totalBytes)}
            </strong>
          </div>

          <div className="home-overview-divider" aria-hidden="true" />

          <div className="home-overview-item">
            <span className="home-overview-label">Backend Status</span>
            <strong
              className={`home-overview-value status-text-${backendStatus}`}
            >
              {backendStatus === "online"
                ? "Connected"
                : backendStatus === "checking"
                  ? "Checking..."
                  : "Offline"}
            </strong>
          </div>
        </div>
      </section>

      <section className="home-workflow" aria-label="How DocuMind works">
        <div className="home-workflow-header">
          <h2>How it works</h2>
          <p>Three focused steps from raw PDFs to verified answers.</p>
        </div>

        <div className="workflow-grid">
          <article className="workflow-card">
            <div className="workflow-step-top">
              <span className="workflow-icon">
                <UploadCloudIcon size={19} />
              </span>
              <span className="workflow-step-num">Step 1</span>
            </div>
            <h3>Upload documents</h3>
            <p>
              Add PDF files with automatic text extraction, OCR support for
              scanned pages, and duplicate detection.
            </p>
          </article>

          <article className="workflow-card">
            <div className="workflow-step-top">
              <span className="workflow-icon">
                <SparklesIcon size={19} />
              </span>
              <span className="workflow-step-num">Step 2</span>
            </div>
            <h3>Ask questions</h3>
            <p>
              Query your indexed document collection in natural language using
              semantic retrieval.
            </p>
          </article>

          <article className="workflow-card">
            <div className="workflow-step-top">
              <span className="workflow-icon">
                <BookOpenIcon size={19} />
              </span>
              <span className="workflow-step-num">Step 3</span>
            </div>
            <h3>Get source-backed answers</h3>
            <p>
              Review structured AI responses paired with supporting PDF
              resources, page numbers, and relevance scores.
            </p>
          </article>
        </div>
      </section>
    </div>
  );
}

