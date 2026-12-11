# DocuMind

**AI-Powered Document Intelligence — built with Retrieval-Augmented Generation (RAG).**

DocuMind allows users to upload PDF documents, index their contents, and ask natural-language questions about them. It retrieves relevant document passages using semantic vector search and uses Google's Gemini models to generate context-grounded answers with source references.

## Overview

Finding specific information across lengthy PDFs, technical notes, and reference documents can be time-consuming.

DocuMind addresses this problem by combining document ingestion, vector search, and Large Language Models to provide a grounded question-answering interface over uploaded PDF documents.

The application also includes document management, safe document deletion, duplicate upload detection, OCR caching, and latency profiling.

## Key Features

- **PDF Upload:** Upload PDF documents through a modern drag-and-drop web interface.
- **Document Ingestion:** Extract, process, chunk, and index document content.
- **OCR Support:** Extract text from scanned or image-based PDF pages.
- **OCR Caching:** Cache OCR results to avoid unnecessary repeated processing.
- **Semantic Retrieval:** Retrieve relevant document passages using Pinecone.
- **AI-Powered Question Answering:** Generate answers using Google's Gemini models.
- **Source Attribution:** Return retrieved passages with document and page metadata.
- **Grounded Responses:** Instruct the LLM to rely on retrieved context and acknowledge insufficient information rather than inventing answers.
- **Duplicate Detection:** Identify previously indexed documents using SHA-256 content hashing.
- **Document Management:** List and retrieve uploaded documents.
- **Performance Monitoring:** Measure ingestion and query-processing latency.

## Architecture

```mermaid
flowchart TD
    A[User] --> B[React Frontend]
    B --> C[FastAPI Backend]

    C --> D[PDF Upload]
    D --> E[Document Processing]
    E --> F[Text Extraction and OCR]
    F --> G[Chunking]
    G --> H[Gemini Embeddings]
    H --> I[Pinecone Vector Database]

    B --> J[Ask a Question]
    J --> C
    C --> K[Query Embedding and Retrieval]
    I --> K
    K --> L[Relevant Context]
    L --> M[Gemini LLM]
    M --> N[Answer and Source References]
    N --> B
```

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React 19 |
| Frontend tooling | Vite |
| Backend | Python, FastAPI |
| LLM | Google Gemini 3.5 Flash Lite |
| Embedding model | Gemini Embedding 001 |
| Vector database | Pinecone |
| Document processing | PyMuPDF, PyPDF |
| OCR | Tesseract OCR |
| RAG framework | LangChain |
| Environment management | uv |
| Testing | Python unittest |
| Observability | Custom latency profiling, optional LangSmith tracing |

## How It Works

### 1. Document Ingestion

1. The user uploads a PDF document.
2. The backend validates the file type and size.
3. A SHA-256 hash is calculated to identify the document.
4. Previously indexed documents are detected to prevent duplicate processing.
5. Text is extracted from the PDF, with OCR used when required.
6. Extracted content is divided into smaller chunks.
7. Gemini generates embeddings for the chunks.
8. The resulting vectors and metadata are stored in Pinecone.

### 2. Question Answering

1. The user submits a natural-language question.
2. The question is converted into an embedding.
3. Relevant document passages are retrieved from Pinecone.
4. Retrieved context is passed to the Gemini language model.
5. The model generates a context-grounded response.
6. The backend returns the answer and retrieved source information, including available page metadata.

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

## Getting Started

### Prerequisites

- Python 3.12 or later
- Node.js and npm
- uv package manager
- Google Gemini API key
- Pinecone API key
- Tesseract OCR installed and configured for OCR functionality

### 1. Clone the repository

```bash
git clone https://github.com/sunnyraut09/Academic-Files-Rag.git
cd Academic-Files-Rag
```

### 2. Set up the Python environment

```bash
uv sync
```

### 3. Configure environment variables

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_google_api_key
PINECONE_API_KEY=your_pinecone_api_key

# Optional: Enable LangSmith tracing
LANGSMITH_API_KEY=
```

Never commit your actual `.env` file or API keys.

### 4. Start the backend

```bash
uv run uvicorn backend.main:app --reload
```

Backend runs at:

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

Open the local URL printed by Vite, usually:

`http://localhost:5173`

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Backend health check |
| POST | `/upload` | Upload and index a PDF |
| POST | `/ask` | Ask a question about indexed documents |
| GET | `/files` | List uploaded documents |
| GET | `/files/{filename}` | Retrieve an uploaded document |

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

## Performance and Optimization

The project includes custom performance instrumentation to measure document ingestion and question-answering stages.

Optimizations implemented include:

- Reusing Pinecone and Gemini embedding clients.
- SHA-256-based document identification.
- Duplicate upload detection.
- OCR result caching.
- Timed ingestion and retrieval stages.
- Safe document reindexing.

### Observed Query Latency

The following measurements were observed during local testing:

| Test query | Total latency |
|---|---:|
| Sensor list query | 4.60 seconds |
| Exact TCS3200 voltage query | 2.84 seconds |
| Repeated TCS3200 voltage query | 1.98 seconds |
| Sensor classification query | 3.54 seconds |

These are observed local measurements, not guaranteed production response times.

## Testing

The project uses Python's built-in `unittest` framework.

Run the test suite:

```bash
python -m unittest discover -s tests -v
```

**Latest verified test result: 29 tests passed.**

Coverage includes:

- File hashing and duplicate detection.
- Ingestion profiling.
- Retrieval profiling.
- OCR quality handling.
- Document manifest persistence.
- Error handling and latency measurement.

## Current Limitations

- OCR may not perfectly preserve complex PDF layouts, tables, or multi-column content.
- Retrieval quality depends on document extraction, chunking, and relevance.
- Response latency depends on external model and vector database services.
- The application currently focuses on PDF documents.
- Local development configuration requires adjustment before production deployment.

## Future Improvements

- Improved OCR layout and table extraction.
- More comprehensive retrieval evaluation.
- Enhanced document filtering and management.
- Production deployment and scalable infrastructure.
- Improved user experience and document interaction.

## Author

Developed as an AI/GenAI engineering project to explore Retrieval-Augmented Generation, document processing, semantic search, and LLM-powered applications.