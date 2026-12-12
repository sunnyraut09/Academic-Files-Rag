const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

export const MAX_FILE_SIZE_MB = 50;
export const MAX_QUESTION_LENGTH = 2000;

/**
 * Build a direct URL to view/download an uploaded PDF from FastAPI.
 */
export function getFileUrl(filename) {
  return `${API_BASE_URL}/files/${encodeURIComponent(filename)}`;
}

async function parseErrorDetail(response, fallbackMessage) {
  try {
    const data = await response.json();
    if (typeof data?.detail === "string" && data.detail.trim()) {
      return data.detail;
    }
    if (Array.isArray(data?.detail) && data.detail.length > 0) {
      return data.detail
        .map((item) => item?.msg || JSON.stringify(item))
        .join("; ");
    }
    if (typeof data?.message === "string" && data.message.trim()) {
      return data.message;
    }
  } catch {
    // Ignore JSON parse failures on non-JSON error responses.
  }
  return fallbackMessage;
}

/**
 * Check FastAPI availability via GET /.
 */
export async function checkBackendHealth(signal) {
  const response = await fetch(`${API_BASE_URL}/`, { signal });
  if (!response.ok) {
    throw new Error(`Health check failed (HTTP ${response.status})`);
  }
  return response.json();
}

/**
 * Fetch list of uploaded PDFs from GET /files.
 */
export async function fetchFiles(signal) {
  const response = await fetch(`${API_BASE_URL}/files`, { signal });
  if (!response.ok) {
    const detail = await parseErrorDetail(
      response,
      `Failed to load documents (HTTP ${response.status}).`
    );
    throw new Error(detail);
  }
  const data = await response.json();
  return Array.isArray(data?.files) ? data.files : [];
}

/**
 * Upload and ingest a PDF via POST /upload with real upload progress.
 * Reports { phase: 'uploading' | 'processing', progress: number } via onProgress.
 */
export function uploadPdf(file, onProgress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE_URL}/upload`);

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && typeof onProgress === "function") {
        const percent = Math.min(
          100,
          Math.round((event.loaded / event.total) * 100)
        );
        onProgress({
          phase: percent >= 100 ? "processing" : "uploading",
          progress: percent,
        });
      }
    };

    xhr.upload.onload = () => {
      if (typeof onProgress === "function") {
        onProgress({ phase: "processing", progress: 100 });
      }
    };

    xhr.onload = () => {
      let parsed = null;
      try {
        parsed = xhr.responseText ? JSON.parse(xhr.responseText) : null;
      } catch {
        parsed = null;
      }

      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(parsed || { message: "Document uploaded." });
        return;
      }

      const detail =
        (typeof parsed?.detail === "string" && parsed.detail) ||
        `Upload failed (HTTP ${xhr.status}). Please try again.`;
      const error = new Error(detail);
      error.status = xhr.status;
      reject(error);
    };

    xhr.onerror = () => {
      reject(
        new Error(
          "Could not reach the backend server. Ensure FastAPI is running on " +
            API_BASE_URL +
            "."
        )
      );
    };

    xhr.onabort = () => {
      reject(new Error("Upload was cancelled."));
    };

    const formData = new FormData();
    formData.append("file", file);
    xhr.send(formData);
  });
}

/**
 * Submit a question to POST /ask.
 */
export async function askQuestion(question) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}/ask`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ question }),
    });
  } catch {
    const error = new Error(
      "Unable to connect to the backend service. Please verify the API server is running."
    );
    error.kind = "network";
    throw error;
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const detail =
      (typeof data?.detail === "string" && data.detail) ||
      (Array.isArray(data?.detail) &&
        data.detail.map((item) => item?.msg).filter(Boolean).join("; ")) ||
      `Request failed with status ${response.status}.`;
    const error = new Error(detail);
    error.status = response.status;
    error.kind = response.status >= 500 ? "server" : "validation";
    throw error;
  }

  return data;
}

/**
 * Attempt to delete an uploaded PDF via DELETE /files/{filename}.
 * Explicitly distinguishes missing backend support (404/405/501) so the UI
 * never fakes deletion when no backend endpoint exists.
 */
export async function deleteDocument(filename) {
  let response;
  try {
    response = await fetch(getFileUrl(filename), {
      method: "DELETE",
    });
  } catch {
    const error = new Error(
      "Unable to reach the backend server to perform document deletion."
    );
    error.code = "NETWORK_ERROR";
    throw error;
  }

  if (response.ok) {
    try {
      return await response.json();
    } catch {
      return { message: "Document deleted." };
    }
  }

  if (response.status === 405 || response.status === 501) {
    const error = new Error(
      `Backend deletion support is not implemented (DELETE /files/${filename} returned HTTP ${response.status}). The PDF file and its Pinecone vectors have not been removed.`
    );
    error.code = "NOT_SUPPORTED";
    error.status = response.status;
    throw error;
  }

  const detail = await parseErrorDetail(
    response,
    `Failed to delete "${filename}" (HTTP ${response.status}).`
  );
  const error = new Error(detail);
  error.status = response.status;
  throw error;
}

