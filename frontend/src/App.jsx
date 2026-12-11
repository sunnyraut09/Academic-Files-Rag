import { useCallback, useEffect, useState } from "react";
import { checkBackendHealth, fetchFiles } from "./api/client";
import { AssistantView } from "./components/AssistantView";
import { DocumentsView } from "./components/DocumentsView";
import { HomeView } from "./components/HomeView";
import { BrandLogo, MenuIcon } from "./components/Icons";
import { Sidebar } from "./components/Sidebar";
import "./App.css";

function getInitialTheme() {
  try {
    const saved = localStorage.getItem("academic-rag-theme");
    if (saved === "light" || saved === "dark") {
      return saved;
    }
  } catch {
    // Ignore storage access errors.
  }
  if (
    typeof window !== "undefined" &&
    window.matchMedia?.("(prefers-color-scheme: dark)").matches
  ) {
    return "dark";
  }
  return "light";
}

function App() {
  const [activeView, setActiveView] = useState("home");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [theme, setTheme] = useState(getInitialTheme);

  const [files, setFiles] = useState([]);
  const [loadingFiles, setLoadingFiles] = useState(true);
  const [filesError, setFilesError] = useState("");
  const [backendStatus, setBackendStatus] = useState("checking");
  const [sessionFileMeta, setSessionFileMeta] = useState({});
  const [turns, setTurns] = useState([]);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem("academic-rag-theme", theme);
    } catch {
      // Ignore storage access errors.
    }
  }, [theme]);

  const loadWorkspaceData = useCallback(async (signal) => {
    try {
      const [healthResult, filesResult] = await Promise.allSettled([
        checkBackendHealth(signal),
        fetchFiles(signal),
      ]);

      if (signal?.aborted) return;

      if (healthResult.status === "fulfilled") {
        setBackendStatus("online");
      } else {
        setBackendStatus("offline");
      }

      if (filesResult.status === "fulfilled") {
        setFiles(filesResult.value);
        setFilesError("");
        if (healthResult.status === "rejected") {
          setBackendStatus("online");
        }
      } else {
        setFilesError(
          filesResult.reason?.message ||
            "Could not reach the backend API at http://127.0.0.1:8000."
        );
      }
    } finally {
      if (!signal?.aborted) {
        setLoadingFiles(false);
      }
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    loadWorkspaceData(controller.signal);
    return () => controller.abort();
  }, [loadWorkspaceData]);

  const handleManualRefresh = useCallback(async () => {
    setLoadingFiles(true);
    setBackendStatus("checking");
    await loadWorkspaceData();
  }, [loadWorkspaceData]);

  const handleUploadComplete = useCallback(
    async ({ filename, result }) => {
      if (
        filename &&
        result &&
        !result.duplicate &&
        typeof result.total_pages === "number"
      ) {
        setSessionFileMeta((prev) => ({
          ...prev,
          [filename]: {
            total_pages: result.total_pages,
            total_chunks: result.total_chunks,
          },
        }));
      }
      setLoadingFiles(true);
      await loadWorkspaceData();
    },
    [loadWorkspaceData]
  );

  return (
    <div className="app-layout">
      <Sidebar
        activeView={activeView}
        onSelectView={setActiveView}
        files={files}
        backendStatus={backendStatus}
        onRefreshStatus={handleManualRefresh}
        theme={theme}
        onToggleTheme={() =>
          setTheme((prev) => (prev === "dark" ? "light" : "dark"))
        }
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="app-main-column">
        <header className="mobile-topbar">
          <button
            type="button"
            className="icon-btn"
            onClick={() => setSidebarOpen(true)}
            aria-label="Open navigation menu"
          >
            <MenuIcon size={20} />
          </button>

          <button
            type="button"
            className="mobile-brand brand-home-btn"
            onClick={() => setActiveView("home")}
          >
            <BrandLogo className="brand-logo-sm" />
            <span>DocuMind</span>
          </button>

          <div className="mobile-nav-pills">
            <button
              type="button"
              className={`mobile-switch-btn ${activeView === "assistant" ? "is-active" : ""}`}
              onClick={() => setActiveView("assistant")}
            >
              Ask
            </button>
            <button
              type="button"
              className={`mobile-switch-btn ${activeView === "documents" ? "is-active" : ""}`}
              onClick={() => setActiveView("documents")}
            >
              Docs ({files.length})
            </button>
          </div>
        </header>

        <main className="app-main-content">
          {activeView === "home" ? (
            <HomeView
              files={files}
              loadingFiles={loadingFiles}
              backendStatus={backendStatus}
              onStartAsking={() => setActiveView("assistant")}
              onExploreDocuments={() => setActiveView("documents")}
            />
          ) : activeView === "assistant" ? (
            <AssistantView
              files={files}
              turns={turns}
              onAddTurn={(turn) => setTurns((prev) => [...prev, turn])}
              onClearTurns={() => setTurns([])}
              onGoToDocuments={() => setActiveView("documents")}
            />
          ) : (
            <DocumentsView
              files={files}
              loadingFiles={loadingFiles}
              filesError={filesError}
              sessionFileMeta={sessionFileMeta}
              onRefreshFiles={handleManualRefresh}
              onUploadComplete={handleUploadComplete}
              onGoToAssistant={() => setActiveView("assistant")}
            />
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
