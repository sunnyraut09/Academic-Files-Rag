import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import backend.api as api_module
import backend.document_deletion as deletion_module
import backend.vectorstore as vectorstore_module
from backend.document_manifest import (
    get_document_record,
    is_document_indexed,
    mark_document_indexed,
)
from backend.main import app


class FakePineconeIndex:
    """In-memory fake Pinecone index supporting filtered delete checks."""

    def __init__(self, initial_vectors):
        self.vectors = [dict(v) for v in initial_vectors]
        self.delete_calls = []

    def delete(self, **kwargs):
        self.delete_calls.append(kwargs)
        if kwargs.get("delete_all"):
            raise AssertionError("Broad delete_all=True is forbidden.")

        filt = kwargs.get("filter")
        if not isinstance(filt, dict) or "document_id" not in filt:
            raise AssertionError(
                "Pinecone delete must use a precise document_id metadata filter."
            )

        eq_clause = filt["document_id"]
        target_id = eq_clause.get("$eq") if isinstance(eq_clause, dict) else None
        if not target_id:
            raise AssertionError("document_id filter must specify non-empty $eq.")

        self.vectors = [
            v
            for v in self.vectors
            if v.get("metadata", {}).get("document_id") != target_id
        ]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class DocumentDeletionTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.upload_dir = self.root / "uploads"
        self.ocr_cache_dir = self.root / "ocr_cache"
        self.manifest_path = self.root / "document_manifest.json"
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.ocr_cache_dir.mkdir(parents=True, exist_ok=True)

        self.pdf_one_bytes = b"%PDF-1.4\n%Document one content\n%%EOF"
        self.pdf_two_bytes = b"%PDF-1.4\n%Document two unrelated content\n%%EOF"

        self.hash_one = sha256_bytes(self.pdf_one_bytes)
        self.hash_two = sha256_bytes(self.pdf_two_bytes)

        self.pdf_one_path = self.upload_dir / "lecture_one.pdf"
        self.pdf_two_path = self.upload_dir / "lecture_two.pdf"
        self.pdf_one_path.write_bytes(self.pdf_one_bytes)
        self.pdf_two_path.write_bytes(self.pdf_two_bytes)

        self.ocr_one_path = self.ocr_cache_dir / f"{self.hash_one}.json"
        self.ocr_two_path = self.ocr_cache_dir / f"{self.hash_two}.json"
        self.ocr_one_path.write_text('{"v2:0": "page one"}', encoding="utf-8")
        self.ocr_two_path.write_text('{"v2:0": "page two"}', encoding="utf-8")

        mark_document_indexed(
            file_hash=self.hash_one,
            source="lecture_one.pdf",
            document_id=self.hash_one,
            manifest_path=self.manifest_path,
        )
        mark_document_indexed(
            file_hash=self.hash_two,
            source="lecture_two.pdf",
            document_id=self.hash_two,
            manifest_path=self.manifest_path,
        )

        self.fake_index = FakePineconeIndex(
            [
                {
                    "id": f"{self.hash_one}-chunk-0",
                    "metadata": {"document_id": self.hash_one, "source": "lecture_one.pdf"},
                },
                {
                    "id": f"{self.hash_one}-chunk-1",
                    "metadata": {"document_id": self.hash_one, "source": "lecture_one.pdf"},
                },
                {
                    "id": f"{self.hash_two}-chunk-0",
                    "metadata": {"document_id": self.hash_two, "source": "lecture_two.pdf"},
                },
            ]
        )

        self.client = TestClient(app)

    def tearDown(self):
        self.temp_dir.cleanup()

    def _run_with_patched_env(self, fn):
        with (
            patch.object(api_module, "UPLOAD_DIR", self.upload_dir),
            patch.object(deletion_module, "UPLOAD_DIR", self.upload_dir),
            patch.object(deletion_module, "OCR_CACHE_DIR", self.ocr_cache_dir),
            patch.object(deletion_module, "DOCUMENT_MANIFEST_PATH", self.manifest_path),
            patch.object(vectorstore_module, "get_pinecone_index", return_value=self.fake_index),
        ):
            return fn()

    def test_successful_pdf_deletion_and_preservation_of_unrelated_docs(self):
        def scenario():
            res = self.client.delete("/files/lecture_one.pdf")
            self.assertEqual(res.status_code, 200)
            body = res.json()
            self.assertTrue(body["vectors_deleted"])
            self.assertTrue(body["manifest_removed"])
            self.assertTrue(body["ocr_cache_removed"])
            self.assertEqual(body["document_id"], self.hash_one)

            # Deleted file and OCR cache removed
            self.assertFalse(self.pdf_one_path.exists())
            self.assertFalse(self.ocr_one_path.exists())

            # File is no longer listed or served
            list_res = self.client.get("/files")
            self.assertEqual(list_res.status_code, 200)
            names = [f["name"] for f in list_res.json()["files"]]
            self.assertEqual(names, ["lecture_two.pdf"])

            get_res = self.client.get("/files/lecture_one.pdf")
            self.assertEqual(get_res.status_code, 404)

            # Only target document's Pinecone vectors were deleted
            self.assertEqual(len(self.fake_index.delete_calls), 1)
            self.assertEqual(
                self.fake_index.delete_calls[0],
                {"filter": {"document_id": {"$eq": self.hash_one}}},
            )
            remaining_ids = [v["id"] for v in self.fake_index.vectors]
            self.assertEqual(remaining_ids, [f"{self.hash_two}-chunk-0"])

            # Manifest updated accurately without touching unrelated document
            self.assertFalse(
                is_document_indexed(self.hash_one, manifest_path=self.manifest_path)
            )
            self.assertTrue(
                is_document_indexed(self.hash_two, manifest_path=self.manifest_path)
            )

            # Unrelated file and OCR cache remain intact and accessible
            self.assertTrue(self.pdf_two_path.exists())
            self.assertTrue(self.ocr_two_path.exists())
            get_two = self.client.get("/files/lecture_two.pdf")
            self.assertEqual(get_two.status_code, 200)

        self._run_with_patched_env(scenario)

    def test_delete_nonexistent_pdf_returns_404(self):
        def scenario():
            res = self.client.delete("/files/does_not_exist.pdf")
            self.assertEqual(res.status_code, 404)
            self.assertEqual(res.json()["detail"], "File not found.")
            self.assertEqual(len(self.fake_index.delete_calls), 0)
            self.assertEqual(len(self.fake_index.vectors), 3)

        self._run_with_patched_env(scenario)

    def test_invalid_filenames_and_path_traversal_return_400(self):
        outside_file = self.root / "outside_secret.pdf"
        outside_file.write_bytes(b"%PDF-1.4\n%Secret\n%%EOF")

        invalid_inputs = [
            "..",
            ".",
            "..%2Foutside_secret.pdf",
            "..%5Coutside_secret.pdf",
            "sub%2Flecture_one.pdf",
            "%20%20",
        ]

        def scenario():
            for bad_name in invalid_inputs:
                res = self.client.delete(f"/files/{bad_name}")
                self.assertEqual(
                    res.status_code,
                    400,
                    msg=f"Expected 400 for {bad_name}, got {res.status_code}",
                )

            with self.assertRaises(deletion_module.InvalidFilenameError):
                deletion_module.resolve_upload_file_path(
                    "../outside_secret.pdf", self.upload_dir
                )

            self.assertTrue(outside_file.exists())
            self.assertEqual(len(self.fake_index.delete_calls), 0)

        self._run_with_patched_env(scenario)

    def test_repeated_deletion_returns_404_on_second_call(self):
        def scenario():
            first = self.client.delete("/files/lecture_one.pdf")
            self.assertEqual(first.status_code, 200)

            second = self.client.delete("/files/lecture_one.pdf")
            self.assertEqual(second.status_code, 404)
            self.assertEqual(len(self.fake_index.delete_calls), 1)

        self._run_with_patched_env(scenario)

    def test_duplicate_copy_deletion_preserves_shared_vectors_and_manifest(self):
        duplicate_path = self.upload_dir / "lecture_one (1).pdf"
        duplicate_path.write_bytes(self.pdf_one_bytes)

        def scenario():
            res = self.client.delete("/files/lecture_one.pdf")
            self.assertEqual(res.status_code, 200)
            body = res.json()
            self.assertFalse(body["vectors_deleted"])
            self.assertFalse(body["manifest_removed"])
            self.assertFalse(body["ocr_cache_removed"])
            self.assertTrue(body["shared_content_remaining"])

            self.assertFalse(self.pdf_one_path.exists())
            self.assertTrue(duplicate_path.exists())
            self.assertTrue(self.ocr_one_path.exists())
            self.assertEqual(len(self.fake_index.delete_calls), 0)
            self.assertEqual(len(self.fake_index.vectors), 3)

            record = get_document_record(self.hash_one, manifest_path=self.manifest_path)
            self.assertIsNotNone(record)
            self.assertEqual(record["source"], "lecture_one (1).pdf")

            # Deleting the final remaining copy deletes vectors, manifest, and OCR cache
            final_res = self.client.delete("/files/lecture_one%20(1).pdf")
            self.assertEqual(final_res.status_code, 200)
            self.assertTrue(final_res.json()["vectors_deleted"])
            self.assertTrue(final_res.json()["manifest_removed"])
            self.assertFalse(duplicate_path.exists())
            self.assertFalse(self.ocr_one_path.exists())
            self.assertFalse(
                is_document_indexed(self.hash_one, manifest_path=self.manifest_path)
            )
            self.assertEqual(len(self.fake_index.vectors), 1)

        self._run_with_patched_env(scenario)

    def test_vector_deletion_failure_aborts_cleanly_and_preserves_file(self):
        class FailingIndex:
            def delete(self, **kwargs):
                raise RuntimeError("Pinecone service unavailable")

        with (
            patch.object(deletion_module, "UPLOAD_DIR", self.upload_dir),
            patch.object(deletion_module, "OCR_CACHE_DIR", self.ocr_cache_dir),
            patch.object(deletion_module, "DOCUMENT_MANIFEST_PATH", self.manifest_path),
            patch.object(vectorstore_module, "get_pinecone_index", return_value=FailingIndex()),
        ):
            res = self.client.delete("/files/lecture_one.pdf")

        self.assertEqual(res.status_code, 500)
        self.assertIn("Pinecone", res.json()["detail"])
        self.assertTrue(self.pdf_one_path.exists())
        self.assertTrue(self.ocr_one_path.exists())
        self.assertTrue(
            is_document_indexed(self.hash_one, manifest_path=self.manifest_path)
        )

    def test_file_unlink_failure_returns_500_and_preserves_manifest(self):
        def scenario():
            original_unlink = Path.unlink

            def failing_unlink(path_self, *args, **kwargs):
                if path_self.name == "lecture_one.pdf":
                    raise PermissionError("File is locked by another process")
                return original_unlink(path_self, *args, **kwargs)

            with patch.object(Path, "unlink", autospec=True, side_effect=failing_unlink):
                res = self.client.delete("/files/lecture_one.pdf")

            self.assertEqual(res.status_code, 500)
            self.assertIn("PDF file", res.json()["detail"])
            self.assertTrue(self.pdf_one_path.exists())
            self.assertTrue(
                is_document_indexed(self.hash_one, manifest_path=self.manifest_path)
            )
            manifest_data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
            self.assertIn(self.hash_one, manifest_data["documents"])

        self._run_with_patched_env(scenario)

    def test_delete_document_vectors_rejects_empty_document_id(self):
        with self.assertRaises(ValueError):
            vectorstore_module.delete_document_vectors("")
        with self.assertRaises(ValueError):
            vectorstore_module.delete_document_vectors("   ")


if __name__ == "__main__":
    unittest.main()
