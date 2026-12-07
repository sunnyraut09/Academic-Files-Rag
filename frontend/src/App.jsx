
import { useEffect, useState } from "react";

function App() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState([]);
  const [file, setFile] = useState(null);
  const [files, setFiles] = useState([]);
  const [asking, setAsking] = useState(false);

  async function refreshFiles() {
    try {
      const response = await fetch("http://127.0.0.1:8000/files");
      const data = await response.json();
      setFiles(data.files || []);
    } catch (err) {
      console.error("Failed to load files:", err);
    }
  }

  useEffect(() => {
    refreshFiles();
  }, []);

  async function uploadFile() {
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    const response = await fetch("http://127.0.0.1:8000/upload", {
      method: "POST",
      body: formData,
    });

    if (response.ok) {
      alert("File uploaded successfully!");
      setFile(null);
      refreshFiles();
    } else {
      alert("Upload failed. Please try again.");
    }
  }

  async function askQuestion() {
    if (asking || !question.trim()) return;

    setAsking(true);

    try {
      const response = await fetch("http://127.0.0.1:8000/ask", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: question,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to get an answer");
      }

      console.log("Data from backend:", data);

      setAnswer(data.answer);
      setSources(data.sources || []);
    } catch (err) {
      console.error("Question failed:", err);
      setAnswer("Something went wrong while processing your question.");
      setSources([]);
    } finally {
      setAsking(false);
    }
  }

  const displayedAnswer =
    Array.isArray(answer)
      ? answer.map((item) => item.text || "").join("\n")
      : typeof answer === "object" && answer !== null
        ? answer.text || ""
        : answer;

  return (
    <div style={{ maxWidth: "900px", margin: "40px auto", padding: "20px" }}>
      <h1>Academic RAG</h1>

      <div>
        <input
          type="file"
          accept=".pdf"
          onChange={(e) => setFile(e.target.files[0] || null)}
        />
        <button onClick={uploadFile} disabled={!file}>
          Upload File
        </button>
      </div>

      <br />

      <h3>Uploaded Files</h3>

      {files.length === 0 ? (
        <p>No files uploaded yet.</p>
      ) : (
        <ul>
          {files.map((f) => (
            <li key={f.name}>
              <a
                href={`http://127.0.0.1:8000/files/${encodeURIComponent(f.name)}`}
                target="_blank"
                rel="noreferrer"
              >
                {f.name}
              </a>{" "}
              ({f.size_mb} MB)
            </li>
          ))}
        </ul>
      )}

      <hr />

      <h3>Ask a Question</h3>

      <input
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter") askQuestion();
        }}
        placeholder="Ask something..."
        style={{ width: "70%", padding: "10px" }}
      />

      <button
        onClick={askQuestion}
        disabled={asking || !question.trim()}
        style={{ marginLeft: "8px", padding: "10px 18px" }}
      >
        {asking ? "Thinking..." : "Ask"}
      </button>

      <h3>Answer</h3>

      <div
        style={{
          padding: "15px",
          background: "#f5f5f5",
          borderRadius: "8px",
          whiteSpace: "pre-wrap",
          lineHeight: "1.6",
        }}
      >
        {displayedAnswer || "Your answer will appear here."}
      </div>

      <h3>Retrieved Sources ({sources.length})</h3>

      {sources.length === 0 ? (
        <p>No sources retrieved yet.</p>
      ) : (
        <div style={{ display: "grid", gap: "15px" }}>
          {sources.map((source, index) => {
            const metadata = source.metadata || {};
            const filename = metadata.source || "Unknown document";
            const page = metadata.page;

            return (
              <div
                key={index}
                style={{
                  border: "1px solid #ddd",
                  borderRadius: "8px",
                  padding: "16px",
                  background: "#fff",
                }}
              >
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    flexWrap: "wrap",
                    gap: "8px",
                    marginBottom: "10px",
                  }}
                >
                  <strong>📄 {filename}</strong>

                  <span
                    style={{
                      background: "#eee",
                      padding: "5px 10px",
                      borderRadius: "20px",
                      fontSize: "13px",
                    }}
                  >
                    {page !== undefined && page !== null
                      ? `Page ${page}`
                      : "Page unavailable"}
                  </span>
                </div>

                <p
                  style={{
                    margin: 0,
                    color: "#444",
                    lineHeight: "1.6",
                    whiteSpace: "pre-wrap",
                    maxHeight: "180px",
                    overflowY: "auto",
                  }}
                >
                  {source.text || "No source text available."}
                </p>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default App;
