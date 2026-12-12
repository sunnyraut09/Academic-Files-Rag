
"""
Offline tests for profiling and file hashing changes.
No API keys or network needed:
Gemini and Pinecone are replaced by fakes.

Run from the repo root:

    python -m unittest discover -s tests -v
"""

import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

# Dummy values only so modules that read keys at import time can load.
os.environ.setdefault("GOOGLE_API_KEY", "test-not-a-real-key")
os.environ.setdefault("PINECONE_API_KEY", "test-not-a-real-key")
os.environ.setdefault("PINECONE_INDEX_NAME", "test-index")

import pymupdf

from backend.timing import timed, log_summary


def capture(func, *args, **kwargs):
    buffer = io.StringIO()

    with redirect_stdout(buffer):
        result = func(*args, **kwargs)

    return result, buffer.getvalue()


class FakeEmbeddings:
    def embed_documents(self, texts):
        return [[0.1] * 768 for _ in texts]

    def embed_query(self, text):
        return [0.1] * 768


class FakeIndex:
    def __init__(self, matches=None, error=None):
        self.upserts = []
        self.matches = matches or []
        self.error = error

    def upsert(self, vectors):
        self.upserts.append(len(vectors))

    def query(self, **kwargs):
        if self.error:
            raise self.error

        return {"matches": self.matches}


class TimedHelperTests(unittest.TestCase):

    def test_logs_time_and_extra_info_and_stores_timing(self):
        timings = {}

        def run():
            with timed("demo", "stage_a", timings) as info:
                info["items"] = 3

        _, output = capture(run)

        self.assertIn("[PROFILE][demo] stage_a:", output)
        self.assertIn("items=3", output)
        self.assertIn("stage_a", timings)

    def test_failure_is_marked_and_exception_is_reraised(self):
        def run():
            with timed("demo", "stage_b"):
                raise RuntimeError("boom")

        with self.assertRaises(RuntimeError):
            capture(run)

        buffer = io.StringIO()

        with redirect_stdout(buffer):
            with self.assertRaises(RuntimeError):
                with timed("demo", "stage_b"):
                    raise RuntimeError("boom")

        self.assertIn("FAILED(RuntimeError)", buffer.getvalue())


class IngestionProfilingTests(unittest.TestCase):

    def make_pdf(self, folder):
        path = os.path.join(folder, "sample.pdf")

        doc = pymupdf.open()

        for page_number in range(2):
            page = doc.new_page()
            page.insert_text(
                (72, 72),
                ("Normal PDF text about experiment %d. " % page_number) * 40
            )

        doc.save(path)
        doc.close()

        return path

    def test_every_ingestion_stage_is_logged(self):
        from backend import ingestion_pipeline

        index = FakeIndex()

        with tempfile.TemporaryDirectory() as folder:
            pdf_path = self.make_pdf(folder)

            with patch.object(
                ingestion_pipeline,
                "get_embeddings",
                return_value=FakeEmbeddings()
            ), patch.object(
                ingestion_pipeline,
                "get_pinecone_index",
                return_value=index
            ), patch(
                "backend.vectorstore.get_pinecone_index",
                return_value=index
            ):

                result, output = capture(
                    ingestion_pipeline.ingest_document,
                    pdf_path
                )

        for label in (
            "pdf_text_extraction:",
            "pdf_hash_and_cache_load:",
            "[PROFILE][ingest] ocr:",
            "document_loading:",
            "metadata:",
            "chunking:",
            "embedding_generation:",
            "pinecone_upsert:",
            "total_ingestion:",
            "SUMMARY status=ok",
        ):
            self.assertIn(label, output, f"missing log label {label!r}")

        self.assertEqual(
            result["message"],
            "Document ingested successfully"
        )

        self.assertEqual(result["total_pages"], 2)

        self.assertEqual(
            sum(index.upserts),
            result["total_chunks"]
        )


class FileHashTests(unittest.TestCase):

    def test_identical_files_have_same_hash(self):
        from backend.ingestion_pipeline import calculate_file_hash

        with tempfile.TemporaryDirectory() as folder:
            path1 = os.path.join(folder, "first.pdf")
            path2 = os.path.join(folder, "second.pdf")

            with open(path1, "wb") as file:
                file.write(b"same PDF content")

            with open(path2, "wb") as file:
                file.write(b"same PDF content")

            self.assertEqual(
                calculate_file_hash(path1),
                calculate_file_hash(path2)
            )

    def test_different_files_have_different_hashes(self):
        from backend.ingestion_pipeline import calculate_file_hash

        with tempfile.TemporaryDirectory() as folder:
            path1 = os.path.join(folder, "first.pdf")
            path2 = os.path.join(folder, "second.pdf")

            with open(path1, "wb") as file:
                file.write(b"PDF content A")

            with open(path2, "wb") as file:
                file.write(b"PDF content B")

            self.assertNotEqual(
                calculate_file_hash(path1),
                calculate_file_hash(path2)
            )

    def test_hash_is_a_sha256_hex_digest(self):
        from backend.ingestion_pipeline import calculate_file_hash

        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "sample.pdf")

            with open(path, "wb") as file:
                file.write(b"test content")

            result = calculate_file_hash(path)

            self.assertEqual(len(result), 64)

            self.assertTrue(
                all(c in "0123456789abcdef" for c in result)
            )


class QueryProfilingTests(unittest.TestCase):

    def documents(self):
        return [
            {
                "text": "chunk one",
                "score": 0.71,
                "metadata": {"source": "a.pdf", "page": "1"}
            },
            {
                "text": "chunk two",
                "score": 0.65,
                "metadata": {"source": "a.pdf", "page": "2"}
            },
        ]

    def test_hybrid_search_times_stages_logs_scores_and_keeps_format(self):
        from backend import hybrid_search

        index = FakeIndex(matches=[
            {
                "score": 0.7123,
                "metadata": {
                    "text": "hello",
                    "source": "a.pdf",
                    "page": "4"
                }
            },
        ])

        timings = {}

        with patch.object(
            hybrid_search,
            "get_pinecone_index",
            return_value=index
        ), patch.object(
            hybrid_search,
            "get_embeddings",
            return_value=FakeEmbeddings()
        ):

            documents, output = capture(
                hybrid_search.retrieve_documents,
                "question?",
                timings=timings
            )

        self.assertEqual(
            set(timings),
            {"query_embedding", "pinecone_retrieval"}
        )

        self.assertIn(
            "[PROFILE][query] query_embedding:",
            output
        )

        self.assertIn(
            "[PROFILE][query] pinecone_retrieval:",
            output
        )

        self.assertIn(
            "[RETRIEVAL] returned=1 :: #1 score=0.7123 a.pdf p.4",
            output
        )

        self.assertEqual(
            set(documents[0]),
            {"text", "score", "metadata"}
        )

    def test_hybrid_search_still_propagates_errors(self):
        from backend import hybrid_search

        index = FakeIndex(error=RuntimeError("pinecone down"))

        with patch.object(
            hybrid_search,
            "get_pinecone_index",
            return_value=index
        ), patch.object(
            hybrid_search,
            "get_embeddings",
            return_value=FakeEmbeddings()
        ):

            with self.assertRaises(RuntimeError):
                capture(
                    hybrid_search.retrieve_documents,
                    "question?"
                )

    def fake_search(self, **kwargs):
        kwargs["timings"]["query_embedding"] = 0.10
        kwargs["timings"]["pinecone_retrieval"] = 0.20

        return self.documents()

    def test_successful_generation_is_reported_as_a_latency(self):
        from backend import rag

        class OkLLM:
            def invoke(self, prompt):
                return type("R", (), {"content": "an answer"})()

        with patch.object(
            rag,
            "hybrid_search",
            self.fake_search
        ), patch.object(
            rag,
            "llm",
            OkLLM()
        ):

            result, output = capture(
                rag.ask_rag,
                "question?"
            )

        self.assertIn(
            "[PROFILE][query] llm_generation:",
            output
        )

        self.assertIn("SUMMARY status=ok", output)
        self.assertIn("query_embedding=0.10s", output)

        self.assertEqual(
            set(result),
            {"answer", "sources"}
        )

        self.assertEqual(result["answer"], "an answer")

    def test_gemini_503_is_never_reported_as_a_successful_latency(self):
        from backend import rag

        class FailingLLM:
            def invoke(self, prompt):
                raise RuntimeError(
                    "503 UNAVAILABLE. This model is currently "
                    "experiencing high demand."
                )

        with patch.object(
            rag,
            "hybrid_search",
            self.fake_search
        ), patch.object(
            rag,
            "llm",
            FailingLLM()
        ):

            result, output = capture(
                rag.ask_rag,
                "question?"
            )

        self.assertIn(
            "generation_failed:503_UNAVAILABLE",
            output
        )

        self.assertIn("FAILED(RuntimeError)", output)
        self.assertIn("llm_generation_FAILED=", output)

        self.assertNotIn(
            "llm_generation=",
            output
        )

        self.assertEqual(
            result["answer"],
            "The AI service is temporarily unavailable."
        )

        self.assertEqual(len(result["sources"]), 2)


class InspectRetrievalTests(unittest.TestCase):

    def test_analyze_runs_on_a_labelled_csv(self):
        from backend import inspect_retrieval

        csv_text = (
            "question,rank,score,source,page,text_preview,relevant\n"
            "q1,1,0.80,a.pdf,1,x,1\n"
            "q1,2,0.60,a.pdf,2,x,0\n"
            "q2,1,0.55,a.pdf,3,x,0\n"
            "q2,2,0.50,a.pdf,4,x,0\n"
        )

        with tempfile.NamedTemporaryFile(
            "w",
            suffix=".csv",
            delete=False,
            encoding="utf-8"
        ) as file:
            file.write(csv_text)
            path = file.name

        try:
            _, output = capture(
                inspect_retrieval.analyze,
                path
            )
        finally:
            os.unlink(path)

        self.assertIn("answerable questions", output)
        self.assertIn("hit@1: 100%", output)
        self.assertIn("do NOT overlap", output)


if __name__ == "__main__":
    unittest.main()
