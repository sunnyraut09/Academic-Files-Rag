/**
 * Normalize backend answer payloads (string, array of text blocks, or object).
 */
export function normalizeAnswer(rawAnswer) {
  if (Array.isArray(rawAnswer)) {
    return rawAnswer
      .map((item) => (typeof item === "string" ? item : item?.text || ""))
      .filter(Boolean)
      .join("\n")
      .trim();
  }
  if (typeof rawAnswer === "object" && rawAnswer !== null) {
    return String(rawAnswer.text || "").trim();
  }
  if (typeof rawAnswer === "string") {
    return rawAnswer.trim();
  }
  return "";
}

/**
 * Classify the backend /ask response so the UI renders distinct, honest states:
 * - 'retrieval_failed'
 * - 'quota_exhausted'
 * - 'service_unavailable'
 * - 'insufficient_info'
 * - 'success'
 */
export function classifyAskResponse(answerText, sources) {
  const normalized = (answerText || "").trim();
  const lower = normalized.toLowerCase();

  if (lower.includes("document retrieval failed")) {
    return "retrieval_failed";
  }

  if (
    lower.includes("quota has been exhausted") ||
    lower.includes("429") ||
    lower.includes("quota resets")
  ) {
    return "quota_exhausted";
  }

  if (lower.includes("ai service is temporarily unavailable")) {
    return "service_unavailable";
  }

  if (
    !normalized ||
    lower.includes("don't have enough information in the provided notes") ||
    lower.includes("do not have enough information in the provided notes")
  ) {
    return "insufficient_info";
  }

  if (Array.isArray(sources) && sources.length === 0) {
    return "insufficient_info";
  }

  return "success";
}

/**
 * Format file sizes cleanly using bytes when available, or size_mb fallback.
 */
export function formatFileSize(sizeBytes, sizeMb) {
  if (typeof sizeBytes === "number" && Number.isFinite(sizeBytes)) {
    if (sizeBytes < 1024) return `${sizeBytes} B`;
    const kb = sizeBytes / 1024;
    if (kb < 1024) return `${kb.toFixed(kb >= 100 ? 0 : 1)} KB`;
    const mb = kb / 1024;
    return `${mb.toFixed(2)} MB`;
  }
  if (typeof sizeMb === "number" && Number.isFinite(sizeMb)) {
    return `${sizeMb.toFixed(2)} MB`;
  }
  return "Unknown size";
}

/**
 * Format ISO timestamp into a concise readable date and time.
 */
export function formatModifiedDate(isoString) {
  if (!isoString) return "Unknown date";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "Unknown date";

  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(date);
}

/**
 * Format Pinecone similarity score safely (usually 0..1).
 */
export function formatRelevanceScore(score) {
  if (typeof score !== "number" || !Number.isFinite(score)) {
    return null;
  }
  const clamped = Math.max(0, Math.min(1, score));
  return {
    raw: score.toFixed(3),
    percent: Math.round(clamped * 100),
  };
}

