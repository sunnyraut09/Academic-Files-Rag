# DocuMind

**AI-Powered Document Intelligence | Retrieval-Augmented Generation (RAG)**

DocuMind is an AI-powered document question-answering application that lets users upload PDF files and ask natural-language questions about their contents.

Built using **FastAPI, React, Google Gemini and Pinecone**, DocuMind combines document processing, OCR, semantic vector search and Large Language Models to generate context-grounded answers with source references.

Instead of manually searching through lengthy PDFs, users can interact with their documents through a conversational interface.

---

## Key Features

- **PDF Upload & Processing:** Upload PDF documents through a modern web interface.
- **Document Ingestion Pipeline:** Extract, clean, chunk and index document content.
- **OCR Support:** Extract text from scanned and image-based PDF pages using Tesseract.
- **OCR Caching:** Reuse previously extracted OCR results to reduce repeated processing.
- **Semantic Search:** Generate embeddings and retrieve relevant passages using Pinecone.
- **RAG-Based Question Answering:** Use retrieved document context to generate answers with Google Gemini.
- **Source Attribution:** Return relevant source passages with document and page metadata.
- **Grounded Responses:** Encourage the model to acknowledge insufficient context rather than fabricate answers.
- **Duplicate Detection:** Identify previously indexed documents using SHA-256 hashing.
- **Document Management:** View, retrieve and delete uploaded documents.
- **Performance Profiling:** Measure processing and query latency across important pipeline stages.

---

## Application Architecture

```mermaid
flowchart TD
    A[User] --> B[React Frontend]
    B --> C[FastAPI Backend]

    C --> D[PDF Upload]
    D --> E[Document Validation]
    E --> F[SHA-256 Duplicate Detection]
    F --> G[Text Extraction / OCR]
    G --> H[Text Chunking]
    H --> I[Gemini Embeddings]
    I --> J[(Pinecone Vector Database)]

    B --> K[Ask a Question]
    K --> C
    C --> L[Query Embedding]
    L --> M[Semantic Retrieval]
    J --> M
    M --> N[Retrieved Context]
    N --> O[Gemini LLM]
    O --> P[Grounded Answer + Sources]
    P --> B
```

---

## How DocuMind Works

### 1. Document Ingestion

1. The user uploads a PDF through the frontend.
2. FastAPI validates the uploaded file.
3. A SHA-256 hash identifies the document and helps detect duplicates.
4. Text is extracted from the PDF.
5. OCR is used when regular text extraction is insufficient.
6. OCR results can be cached to avoid unnecessary repeated processing.
7. Extracted text is divided into smaller overlapping chunks.
8. Gemini generates embeddings for the chunks.
9. Embeddings and associated metadata are stored in Pinecone.

### 2. Question Answering

1. The user submits a natural-language question.
2. The question is converted into an embedding.
3. Pinecone retrieves semantically relevant document chunks.
4. Retrieved passages are supplied as context to the Gemini model.
5. Gemini generates an answer grounded in the retrieved context.
6. The backend returns the answer along with available source and page information.

### 3. Document Management

DocuMind also supports document listing, retrieval and deletion.

The deletion workflow is designed to remove the corresponding document data, including its indexed vectors and associated local metadata, rather than simply removing the PDF from the interface.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React 19 |
| Frontend tooling | Vite |
| Backend | Python, FastAPI |
| Large Language Model | Google Gemini 3.5 Flash Lite |
| Embedding Model | Gemini Embedding 001 |
| Vector Database | Pinecone |
| RAG Framework | LangChain |
| PDF Processing | PyMuPDF, PyPDF |
| OCR | Tesseract OCR |
| Environment Management | uv |
| Testing | Python unittest |
| Observability | Custom latency profiling, optional LangSmith tracing |

---

## Project Structure

```text
Academic-Files-Rag/
│
├── backend/
│   ├── api.py
│   ├── main.py
│   ├── config.py
│   ├── rag.py
│   ├── ingestion_pipeline.py
│   ├── vectorstore.py
│   ├── embeddings.py
│   ├── document_loader.py
│   ├── document_manifest.py
│   ├── pdf_ingestion.py
│   ├── timing.py
│   └── ...
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   └── package.json
│
├── tests/
├── docs/
├── data/
├── pyproject.toml
├── uv.lock
├── .gitignore
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js and npm
- uv package manager
- Google Gemini API key
- Pinecone API key
- Tesseract OCR for scanned-document processing

### 1. Clone the repository

```bash
git clone https://github.com/sunnyraut09/Academic-Files-Rag.git
cd Academic-Files-Rag
```

### 2. Set up the backend environment

```bash
uv sync
```

### 3. Configure environment variables

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_google_api_key
PINECONE_API_KEY=your_pinecone_api_key

# Optional: LangSmith tracing
LANGSMITH_API_KEY=
```

Never commit your actual API keys or `.env` file.

### 4. Start the backend

```bash
uv run uvicorn backend.main:app --reload
```

Backend:

`http://127.0.0.1:8000`

Interactive API documentation:

`http://127.0.0.1:8000/docs`

### 5. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL provided by Vite, usually:

`http://localhost:5173`

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Backend health check |
| POST | `/upload` | Upload and index a PDF |
| POST | `/ask` | Ask a question about indexed documents |
| GET | `/files` | List uploaded documents |
| GET | `/files/{filename}` | Retrieve a document |
| DELETE | `/files/{filename}` | Delete a document and its associated data |

### Example: Upload a PDF

```bash
curl -X POST "http://127.0.0.1:8000/upload" \
  -F "file=@sample.pdf"
```

### Example: Ask a Question

```bash
curl -X POST "http://127.0.0.1:8000/ask" \
  -H "Content-Type: application/json" \
  -d "{\"question\":\"Explain the classification of sensors\"}"
```

---

## Performance & Optimization

DocuMind includes custom latency instrumentation to measure different stages of document ingestion and question answering.

Engineering optimizations include:

- Reusing Pinecone and Gemini embedding clients.
- SHA-256-based document identification.
- Duplicate upload detection to avoid unnecessary ingestion.
- OCR caching to reduce repeated processing.
- Timing individual ingestion and retrieval stages.
- Document reindexing support.
- Structured handling of processing and external-service errors.

Performance measurements depend on the document, query, network and external API response times. Local benchmark results should not be interpreted as production guarantees.

---

## Testing

The project uses Python's built-in `unittest` framework.

Run the test suite:

```bash
uv run python -m unittest discover -s tests -v
```

Test coverage includes:

- Document hashing and duplicate detection.
- Ingestion and retrieval profiling.
- OCR quality handling.
- Document manifest persistence.
- API validation and error handling.
- Document deletion workflows.

---

## Current Limitations

- OCR may not perfectly preserve complex tables, layouts or multi-column content.
- Retrieval quality depends on document extraction, chunking and embedding relevance.
- Response latency depends on external Gemini and Pinecone services.
- The application currently focuses on PDF documents.
- Additional deployment and security configuration is required before production use.

---

## Future Improvements

- Improved OCR layout and table extraction.
- More comprehensive retrieval evaluation.
- Advanced hybrid search and reranking.
- Enhanced document filtering and management.
- Production deployment and scalable infrastructure.
- Expanded document format support.

---

## About

DocuMind is a collaborative AI engineering project exploring Retrieval-Augmented Generation, document intelligence, semantic search, OCR pipelines and LLM-powered applications.

**Repository:** [Academic-Files-Rag](https://github.com/sunnyraut09/Academic-Files-Rag)