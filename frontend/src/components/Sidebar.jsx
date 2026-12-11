import {
  BrandLogo,
  CloseIcon,
  FilesIcon,
  HomeIcon,
  MoonIcon,
  RefreshIcon,
  SparklesIcon,
  SunIcon,
} from "./Icons";
import { getFileUrl } from "../api/client";

export function Sidebar({
  activeView,
  onSelectView,
  files,
  backendStatus,
  onRefreshStatus,
  theme,
  onToggleTheme,
  isOpen,
  onClose,
}) {
  const recentFiles = files.slice(0, 5);

  return (
    <>
      {isOpen && (
        <div
          className="sidebar-backdrop"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={`sidebar ${isOpen ? "sidebar--open" : ""}`}
        aria-label="Primary navigation"
      >
        <div className="sidebar-header">
          <button
            type="button"
            className="brand-lockup brand-home-btn"
            onClick={() => {
              onSelectView("home");
              onClose();
            }}
          >
            <BrandLogo className="brand-logo" />
            <div>
              <div className="brand-name">DocuMind</div>
              <div className="brand-subtitle">
                AI-Powered Document Intelligence
              </div>
            </div>
          </button>
          <button
            type="button"
            className="icon-btn sidebar-close-btn"
            onClick={onClose}
            aria-label="Close navigation"
          >
            <CloseIcon size={18} />
          </button>
        </div>

        <nav className="sidebar-nav">
          <div className="nav-section-label">Navigation</div>
          <button
            type="button"
            className={`nav-item ${activeView === "home" ? "is-active" : ""}`}
            onClick={() => {
              onSelectView("home");
              onClose();
            }}
          >
            <span className="nav-item-icon">
              <HomeIcon size={17} />
            </span>
            <span className="nav-item-label">Home</span>
          </button>

          <button
            type="button"
            className={`nav-item ${activeView === "assistant" ? "is-active" : ""}`}
            onClick={() => {
              onSelectView("assistant");
              onClose();
            }}
          >
            <span className="nav-item-icon">
              <SparklesIcon size={17} />
            </span>
            <span className="nav-item-label">Ask Assistant</span>
          </button>

          <button
            type="button"
            className={`nav-item ${activeView === "documents" ? "is-active" : ""}`}
            onClick={() => {
              onSelectView("documents");
              onClose();
            }}
          >
            <span className="nav-item-icon">
              <FilesIcon size={17} />
            </span>
            <span className="nav-item-label">Resources / Documents</span>
            <span className="nav-badge">{files.length}</span>
          </button>
        </nav>

        <div className="sidebar-library">
          <div className="sidebar-library-header">
            <span className="nav-section-label">Loaded PDFs</span>
            {files.length > 0 && (
              <button
                type="button"
                className="text-link-btn"
                onClick={() => {
                  onSelectView("documents");
                  onClose();
                }}
              >
                Manage
              </button>
            )}
          </div>

          {recentFiles.length === 0 ? (
            <div className="sidebar-empty-docs">
              No PDFs uploaded yet. Upload documents to enable RAG-grounded
              answers.
            </div>
          ) : (
            <ul className="sidebar-doc-list">
              {recentFiles.map((doc) => (
                <li key={doc.name}>
                  <a
                    href={getFileUrl(doc.name)}
                    target="_blank"
                    rel="noreferrer"
                    className="sidebar-doc-link"
                    title={doc.name}
                  >
                    <span className="sidebar-doc-dot" aria-hidden="true" />
                    <span className="sidebar-doc-name">{doc.name}</span>
                  </a>
                </li>
              ))}
              {files.length > 5 && (
                <li>
                  <button
                    type="button"
                    className="sidebar-more-btn"
                    onClick={() => {
                      onSelectView("documents");
                      onClose();
                    }}
                  >
                    +{files.length - 5} more documents
                  </button>
                </li>
              )}
            </ul>
          )}
        </div>

        <div className="sidebar-footer">
          <div className="status-row">
            <div className={`backend-pill status-${backendStatus}`}>
              <span className="status-dot" aria-hidden="true" />
              <span>
                {backendStatus === "online"
                  ? "FastAPI Connected"
                  : backendStatus === "checking"
                    ? "Checking API..."
                    : "Backend Offline"}
              </span>
            </div>
            <button
              type="button"
              className="icon-btn"
              onClick={onRefreshStatus}
              title="Re-check backend connection and files"
              aria-label="Refresh backend connection"
            >
              <RefreshIcon size={14} />
            </button>
          </div>

          <button
            type="button"
            className="theme-toggle-btn"
            onClick={onToggleTheme}
          >
            {theme === "dark" ? <SunIcon size={15} /> : <MoonIcon size={15} />}
            <span>{theme === "dark" ? "Light mode" : "Dark mode"}</span>
          </button>
        </div>
      </aside>
    </>
  );
}

