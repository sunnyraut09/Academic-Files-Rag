
# Day 1 Baseline Report — Academic Files RAG

Branch: `feature/latency-file-manager` (from `sanchita/ocr-cache`).

Scope: audit, debug, instrument, baseline. No Day 2 features.

**Evidence labels:**
- ✅ Verified by running code
- 📖 Read from code only
- ❓ Not yet verified

---

## 1. Architecture

```text
React (Vite, :5173)
       |
       | fetch
       v
FastAPI (backend/main.py, :8000)
       |
       +--- POST /upload
       |       |
       |       v
       |   api.upload_file
       |       |
       |       v
       |   ingestion_pipeline.ingest_document
       |       |
       |       +--- load_document
       |       +--- PDF text extraction / OCR fallback
       |       +--- OCR JSON cache
       |       +--- add_metadata
       |       +--- split_documents
       |       +--- Gemini embeddings (768 dimensions)
       |       +--- Pinecone upsert (batches of 50)
       |
       +--- POST /ask
               |
               v
           api.ask
               |
               v
           rag.ask_rag
               |
               +--- Gemini query embedding
               +--- Pinecone retrieval (top_k=3)
               +--- Context construction (15,000 chars max)
               +--- Gemini answer generation
               +--- Answer and source response
```

### Main configuration

| Component | Configuration |
|---|---|
| Embedding model | `gemini-embedding-001` |
| Embedding dimension | 768 |
| Vector database | Pinecone |
| Active index | `academic-files-rag-768` |
| Similarity metric | Cosine |
| Chunk size | 1000 characters |
| Chunk overlap | 200 characters |
| Default retrieval | Top 3 chunks |
| LLM timeout | 30 seconds |
| LLM retries | 1 |

---

## 2. Important findings

| # | Finding | Evidence |
|---|---|---|
| 1 | One click sends one `POST /ask` under normal interaction. | ✅ |
| 2 | The additional `OPTIONS /ask` request is a CORS preflight, not another actual question request. | ✅ |
| 3 | React StrictMode can cause duplicate development-only `GET /files` requests. | ✅ |
| 4 | Repeated clicking while a request is pending could send multiple POST requests. An `asking` state and disabled button were added to prevent this. | ✅ |
| 5 | `hybrid_search` performs dense vector retrieval; it does not currently implement BM25 keyword search or reranking. | 📖 |
| 6 | Three byte-identical Experiment 5 PDFs were found in the uploads folder. Whether all copies have been indexed is not yet confirmed. | ✅ / ❓ |
| 7 | Cold OCR is approximately 1.07 seconds per page in the sandbox test. Warm cache hits take approximately zero OCR time. | ✅ |
| 8 | Local PDF extraction and chunking are relatively fast when OCR cache is warm. | ✅ |
| 9 | The chat model has timeout and retry settings. The embeddings client has no explicit timeout/retry configuration. | 📖 |
| 10 | Gemini generation failures can return a friendly response with HTTP 200. Profiling status logs distinguish successful generation from failure. | ✅ |
| 11 | Pinecone client initialization is now measured separately and cached. | ✅ |
| 12 | `backend/retrieval.py` is unused dead code with broken imports. | 📖 |

---

## 3. Changes made

| File | Change | Purpose |
|---|---|---|
| `frontend/src/App.jsx` | Added `asking` state, early return, `try/finally`, and disabled Ask button. | Prevent duplicate requests |
| `backend/timing.py` | New timing context manager and summary logger. | Consistent profiling |
| `backend/ingestion_pipeline.py` | Added timings for loading, metadata, chunking, embeddings, Pinecone upsert, and total ingestion. | Measure upload bottlenecks |
| `backend/pdf_ingestion.py` | Added extraction, OCR, cache, and page counters. | Measure PDF processing |
| `backend/embeddings.py` | Cached embedding client and measured initialization. | Avoid repeated initialization |
| `backend/vectorstore.py` | Cached Pinecone index and measured initialization. | Avoid repeated initialization |
| `backend/hybrid_search.py` | Added query embedding and Pinecone retrieval timings, plus retrieval score logging. | Measure retrieval |
| `backend/rag.py` | Added LLM generation timing, retrieval timing propagation, and status summaries. | Measure answer generation |
| `backend/inspect_retrieval.py` | New helper to collect retrieval scores and analyse labelled results. | Evaluate retrieval quality |
| `tests/test_day1_profiling.py` | New offline tests using mocks/fakes. | Verify profiling behaviour |
| `docs/DAY1_BASELINE_REPORT.md` | New baseline report. | Document findings |

**Test count:** The previously reviewed test file contained 7 test methods, not 8. Confirm the final count when running the test suite.

Unchanged:
- Pinecone index data
- 768-dimensional embedding configuration
- Existing API routes
- OCR fallback logic

---

## 4. Actual laptop measurements

These measurements were captured from the user's local application.

### Upload measurement

Uploaded file: `Experiment_5 (2).pdf`

| Stage | Time |
|---|---:|
| PDF text extraction | 0.74 s |
| Document loading | 0.75 s |
| Metadata | Approximately 0 s |
| Chunking | Approximately 0 s |
| Embedding generation | 1.77 s |
| Pinecone client initialization | 1.41 s |
| Pinecone upsert | 2.16 s |
| Total upload | **6.25 s** |

Additional information:
- PDF pages: 4
- Chunks generated: 7
- Vectors upserted: 7
- OCR required: 0 pages

### Query measurement

Question: `what is rag`

| Stage | Time |
|---|---:|
| Query embedding | 0.50 s |
| Pinecone retrieval | 0.32 s |
| Gemini generation | 29.38 s |
| Total query | **30.21 s** |

<badge color="danger">Generation failed</badge>

Gemini returned:

```text
504 DEADLINE_EXCEEDED
Deadline expired before operation could complete.
```

The retrieval stages succeeded. The 29.38-second generation attempt is a time-to-failure, not a successful answer-generation latency.

### Retrieval results

Three matches were returned:

| Rank | Score | Source | Page |
|---|---:|---|---:|
| 1 | 0.5924 | Module 3.1.pdf | 2 |
| 2 | 0.5911 | Module 3.pdf | 14 |
| 3 | 0.5902 | Module 3.pdf | 10 |

These scores show that Pinecone returned matches. They do not independently prove that the chunks answer the question.

---

## 5. Known issues and limitations

1. Gemini generation has experienced 503 and 504 errors. These are external API/service failures.
2. Upload currently uses the client-supplied filename in a filesystem path. Filename sanitization and extension validation should be addressed.
3. `TESSDATA_PREFIX` is hardcoded to a Windows path in multiple files, which can cause OCR portability issues.
4. OCR cache writes the full JSON file after every processed page.
5. Duplicate PDFs can create redundant vectors and reduce retrieval diversity.
6. `.env` was included in the ZIP shared during development. If it was shared outside a trusted environment, rotate the Google, Pinecone, and LangSmith API keys.
7. Working-tree CRLF versus Git-index LF differences may cause unnecessary modified-file indicators.
8. The environment used for the original sandbox tests had newer library versions than some versions pinned in `uv.lock`.

These issues are recorded for future work and are not all part of Day 1.

---

## 6. Remaining verification

The following checks should be completed locally:

1. Confirm one click produces one actual `POST /ask`.
2. Upload a small text PDF and record the profiling summary.
3. Upload a scanned PDF with a cold OCR cache.
4. Upload the same scanned PDF again to measure warm-cache performance.
5. Run approximately 10 questions and record query profiling summaries.
6. Confirm the active Pinecone index has 768 dimensions and cosine similarity.
7. Confirm how many vectors belong to each duplicate Experiment 5 PDF.
8. Run the offline test suite.
9. Collect and label retrieval scores using `inspect_retrieval.py`.

---

## 7. Retrieval quality evaluation

### What does a similarity score mean?

Pinecone returns cosine similarity between the query embedding and stored chunk embeddings.

A similarity score:
- Measures closeness in embedding space.
- Is not a probability.
- Does not guarantee that a chunk answers the question.
- Can vary depending on the embedding model, dimensions, and corpus.

### Current retrieval limitations

- Retrieval is dense-only.
- Default retrieval uses 3 chunks.
- Chunks contain up to 1000 characters with 200-character overlap.
- Duplicate documents can occupy multiple retrieval positions.
- No similarity threshold has been selected yet.

### Recommended evaluation process

1. Prepare at least 20 answerable questions.
2. Prepare at least 10 unanswerable questions.
3. Run the retrieval inspection script with top-k set to 8.
4. Label each retrieved chunk:
   - `1` = relevant
   - `0` = not relevant
5. Analyse hit@k and score distributions.
6. Compare answerable and unanswerable question scores.
7. Choose a threshold only if the collected evidence supports one.

If the correct chunks regularly appear at ranks 4–8, consider increasing top-k before introducing a threshold.

If answerable and unanswerable score distributions overlap, avoid relying on one global threshold.

---

## 8. Day 1 conclusion

Day 1 added instrumentation across the ingestion and query pipelines, improved client reuse, prevented duplicate Ask requests, and introduced a retrieval evaluation helper.

The local upload pipeline completed successfully in approximately 6.25 seconds for the tested four-page PDF.

Query embedding and Pinecone retrieval completed in approximately 0.82 seconds. Gemini answer generation failed with a 504 timeout during the recorded test.

The next step is to run the offline tests and finish machine-side verification before moving to Day 2.
