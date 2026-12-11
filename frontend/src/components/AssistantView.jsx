import { useEffect, useMemo, useRef, useState } from "react";
import { MAX_QUESTION_LENGTH, askQuestion } from "../api/client";
import { classifyAskResponse, normalizeAnswer } from "../utils/formatters";
import {
  AlertTriangleIcon,
  BookOpenIcon,
  CheckIcon,
  CopyIcon,
  FilesIcon,
  RefreshIcon,
  SendIcon,
  SparklesIcon,
} from "./Icons";
import { MarkdownRenderer } from "./MarkdownRenderer";
import { SourceCard } from "./SourceCard";

const STARTER_PROMPTS = [
  "Summarize the main topics and key takeaways across my notes.",
  "List the core definitions and important terms mentioned in the PDFs.",
  "Explain the key concepts step-by-step based on the uploaded material.",
];

let nextTurnCounter = 1;
function createTurnId() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  const id = `turn-${nextTurnCounter}`;
  nextTurnCounter += 1;
  return id;
}

export function AssistantView({
  files,
  turns,
  onAddTurn,
  onClearTurns,
  onGoToDocuments,
}) {
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [validationError, setValidationError] = useState("");
  const [copiedTurnId, setCopiedTurnId] = useState(null);
  const threadEndRef = useRef(null);
  const textareaRef = useRef(null);

  const uploadedFilenames = useMemo(
    () => new Set(files.map((f) => f.name)),
    [files]
  );

  useEffect(() => {
    if (turns.length > 0 || asking) {
      threadEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [turns.length, asking]);

  function autoResizeTextarea(el) {
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 180)}px`;
  }

  async function submitQuestion(rawText) {
    const trimmed = (rawText ?? question).trim();

    if (!trimmed) {
      setValidationError("Please enter a question before asking.");
      return;
    }

    if (trimmed.length > MAX_QUESTION_LENGTH) {
      setValidationError(
        `Question exceeds the ${MAX_QUESTION_LENGTH}-character limit.`
      );
      return;
    }

    if (asking) return;

    setValidationError("");
    setAsking(true);
    setQuestion("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }

    try {
      const data = await askQuestion(trimmed);
      const answerText = normalizeAnswer(data?.answer);
      const sources = Array.isArray(data?.sources) ? data.sources : [];
      const status = classifyAskResponse(answerText, sources);

      onAddTurn({
        id: createTurnId(),
        question: trimmed,
        answer: answerText,
        sources,
        status,
      });
    } catch (err) {
      onAddTurn({
        id: createTurnId(),
        question: trimmed,
        answer: "",
        sources: [],
        status: "request_error",
        errorMessage:
          err?.message ||
          "Something went wrong while contacting the RAG backend.",
      });
    } finally {
      setAsking(false);
    }
  }

  async function handleCopyAnswer(turn) {
    if (!turn.answer) return;
    try {
      await navigator.clipboard.writeText(turn.answer);
      setCopiedTurnId(turn.id);
      setTimeout(() => setCopiedTurnId(null), 1800);
    } catch {
      // Ignore clipboard failure.
    }
  }

  function renderTurnStatusBadge(turn) {
    switch (turn.status) {
      case "success":
        return (
          <span className="answer-badge is-grounded">
            <BookOpenIcon size={13} />
            <span>
              Grounded in {turn.sources.length} supporting{" "}
              {turn.sources.length === 1 ? "resource" : "resources"}
            </span>
          </span>
        );
      case "insufficient_info":
        return (
          <span className="answer-badge is-warning">
            <AlertTriangleIcon size={13} />
            <span>Unavailable in uploaded documents</span>
          </span>
        );
      case "quota_exhausted":
        return (
          <span className="answer-badge is-danger">
            <AlertTriangleIcon size={13} />
            <span>Gemini API quota exhausted</span>
          </span>
        );
      case "service_unavailable":
        return (
          <span className="answer-badge is-danger">
            <AlertTriangleIcon size={13} />
            <span>AI service unavailable</span>
          </span>
        );
      case "retrieval_failed":
        return (
          <span className="answer-badge is-danger">
            <AlertTriangleIcon size={13} />
            <span>Vector retrieval failed</span>
          </span>
        );
      default:
        return (
          <span className="answer-badge is-danger">
            <AlertTriangleIcon size={13} />
            <span>Request error</span>
          </span>
        );
    }
  }

  return (
    <div className="assistant-shell">
      <header className="view-header assistant-header">
        <div>
          <h1>DocuMind Assistant</h1>
          <p className="view-subtitle">
            AI-Powered Document Intelligence — ask questions answered strictly
            from your uploaded PDFs.
          </p>
        </div>

        <div className="view-header-actions">
          {files.length > 0 ? (
            <button
              type="button"
              className="context-pill is-ready"
              onClick={onGoToDocuments}
            >
              <FilesIcon size={14} />
              <span>
                {files.length} {files.length === 1 ? "PDF" : "PDFs"} indexed
              </span>
            </button>
          ) : (
            <button
              type="button"
              className="context-pill is-empty"
              onClick={onGoToDocuments}
            >
              <AlertTriangleIcon size={14} />
              <span>No PDFs uploaded</span>
            </button>
          )}

          {turns.length > 0 && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={onClearTurns}
              disabled={asking}
            >
              New session
            </button>
          )}
        </div>
      </header>

      <div className="assistant-thread">
        {turns.length === 0 && !asking ? (
          files.length === 0 ? (
            <div className="assistant-empty-state">
              <div className="empty-hero-icon">
                <FilesIcon size={26} />
              </div>
              <h2>Upload your documents to get started</h2>
              <p>
                DocuMind uses Retrieval-Augmented Generation (RAG) to retrieve
                relevant excerpts from your PDFs and generate grounded answers
                with page citations. Upload at least one PDF first.
              </p>
              <div className="empty-steps">
                <div className="empty-step">
                  <span className="step-num">1</span>
                  <span>Upload PDF documents, notes, or research papers</span>
                </div>
                <div className="empty-step">
                  <span className="step-num">2</span>
                  <span>Ask targeted questions and verify page sources</span>
                </div>
              </div>
              <button
                type="button"
                className="btn btn-primary"
                onClick={onGoToDocuments}
              >
                Go to Document Library
              </button>
            </div>
          ) : (
            <div className="assistant-empty-state">
              <div className="empty-hero-icon is-indigo">
                <SparklesIcon size={26} />
              </div>
              <h2>Ask anything about your {files.length} uploaded PDFs</h2>
              <p>
                Every answer is grounded in retrieved excerpts from Pinecone and
                includes source filenames, page numbers, and similarity scores.
              </p>

              <div className="starter-grid">
                {STARTER_PROMPTS.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    className="starter-card"
                    onClick={() => submitQuestion(prompt)}
                  >
                    <SparklesIcon size={15} />
                    <span>{prompt}</span>
                  </button>
                ))}
              </div>
            </div>
          )
        ) : (
          <div className="turns-list">
            {turns.map((turn) => {
              const isServiceFailure =
                turn.status === "quota_exhausted" ||
                turn.status === "service_unavailable" ||
                turn.status === "retrieval_failed" ||
                turn.status === "request_error";

              return (
                <section key={turn.id} className="qa-turn">
                  <div className="question-bubble">
                    <span className="question-label">You asked</span>
                    <p>{turn.question}</p>
                  </div>

                  <div
                    className={`answer-card ${isServiceFailure ? "is-error-card" : ""}`}
                  >
                    <div className="answer-card-top">
                      <div className="answer-heading-group">
                        <span className="answer-section-title">Answer</span>
                        {renderTurnStatusBadge(turn)}
                      </div>

                      {turn.answer && !isServiceFailure && (
                        <button
                          type="button"
                          className="btn-inline-copy"
                          onClick={() => handleCopyAnswer(turn)}
                        >
                          {copiedTurnId === turn.id ? (
                            <CheckIcon size={13} />
                          ) : (
                            <CopyIcon size={13} />
                          )}
                          <span>
                            {copiedTurnId === turn.id ? "Copied" : "Copy answer"}
                          </span>
                        </button>
                      )}
                    </div>

                    {turn.status === "request_error" ? (
                      <div className="error-state-box">
                        <p>{turn.errorMessage}</p>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => submitQuestion(turn.question)}
                          disabled={asking}
                        >
                          <RefreshIcon size={14} />
                          <span>Retry question</span>
                        </button>
                      </div>
                    ) : isServiceFailure ? (
                      <div className="error-state-box">
                        <p>{turn.answer}</p>
                        <p className="error-state-note">
                          {turn.status === "retrieval_failed"
                            ? "Pinecone vector search could not be completed. Check your connection or backend configuration."
                            : "This is an AI service / API error rather than missing notes. Retrieved sources (if any) are still shown below."}
                        </p>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => submitQuestion(turn.question)}
                          disabled={asking}
                        >
                          <RefreshIcon size={14} />
                          <span>Retry</span>
                        </button>
                      </div>
                    ) : turn.status === "insufficient_info" ? (
                      <div className="insufficient-box">
                        <MarkdownRenderer
                          content={
                            turn.answer ||
                            "I don't have enough information in the provided notes."
                          }
                        />
                        <p className="insufficient-hint">
                          Tip: Try rephrasing with keywords from your PDF or
                          upload the relevant document in Resources / Documents.
                        </p>
                      </div>
                    ) : (
                      <div className="answer-prose">
                        <MarkdownRenderer content={turn.answer} />
                      </div>
                    )}

                    <div className="sources-section">
                      <div className="sources-header">
                        <h3>Resources ({turn.sources.length})</h3>
                        <span>
                          {turn.sources.length > 0
                            ? "Supporting PDF excerpts retrieved to ground this answer"
                            : "No matching resources retrieved from your documents"}
                        </span>
                      </div>

                      {turn.sources.length === 0 ? (
                        <div className="sources-empty">
                          No supporting resources were retrieved from your
                          uploaded documents for this question.
                        </div>
                      ) : (
                        <div className="sources-grid">
                          {turn.sources.map((source, index) => (
                            <SourceCard
                              key={index}
                              source={source}
                              index={index}
                              uploadedFilenames={uploadedFilenames}
                            />
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                </section>
              );
            })}

            {asking && (
              <div className="qa-turn" aria-busy="true">
                <div className="answer-card loading-answer-card">
                  <div className="loading-status-row">
                    <span className="spinner" aria-hidden="true" />
                    <span>
                      Retrieving relevant PDF passages &amp; generating
                      grounded answer...
                    </span>
                  </div>
                  <div className="skeleton-lines">
                    <div className="skeleton-line w-85" />
                    <div className="skeleton-line w-70" />
                    <div className="skeleton-line w-55" />
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
        <div ref={threadEndRef} />
      </div>

      <div className="composer-dock">
        {validationError && (
          <div className="composer-error" role="alert">
            {validationError}
          </div>
        )}

        <form
          className="composer-box"
          onSubmit={(e) => {
            e.preventDefault();
            submitQuestion();
          }}
        >
          <textarea
            ref={textareaRef}
            rows={1}
            value={question}
            onChange={(e) => {
              setQuestion(e.target.value);
              if (validationError) setValidationError("");
              autoResizeTextarea(e.target);
            }}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                submitQuestion();
              }
            }}
            placeholder={
              files.length === 0
                ? "Ask a question (upload PDFs in Document Library for grounded answers)..."
                : "Ask a question about your uploaded PDFs..."
            }
            maxLength={MAX_QUESTION_LENGTH + 50}
            aria-label="Ask a question about your documents"
          />

          <div className="composer-footer">
            <span className="composer-hint">
              Enter to ask · Shift + Enter for new line ·{" "}
              <span
                className={
                  question.length > MAX_QUESTION_LENGTH ? "is-over-limit" : ""
                }
              >
                {question.length}/{MAX_QUESTION_LENGTH}
              </span>
            </span>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={asking || !question.trim()}
            >
              {asking ? (
                <>
                  <span className="spinner spinner-light" aria-hidden="true" />
                  <span>Thinking...</span>
                </>
              ) : (
                <>
                  <span>Ask</span>
                  <SendIcon size={15} />
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
