
import json
import tempfile
import unittest

from pathlib import Path

from backend.document_manifest import (
    is_document_indexed,
    get_document_record,
    mark_document_indexed
)


class DocumentManifestTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.manifest_path = Path(self.temp_dir.name) / "manifest.json"

        self.hash_one = "a" * 64
        self.hash_two = "b" * 64

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_missing_manifest_returns_false(self):
        result = is_document_indexed(
            self.hash_one,
            self.manifest_path
        )

        self.assertFalse(result)

    def test_mark_document_as_indexed(self):
        mark_document_indexed(
            self.hash_one,
            source="Module 3.pdf",
            document_id=self.hash_one,
            manifest_path=self.manifest_path
        )

        self.assertTrue(
            is_document_indexed(
                self.hash_one,
                self.manifest_path
            )
        )

    def test_different_hashes_are_not_duplicates(self):
        mark_document_indexed(
            self.hash_one,
            source="Module 3.pdf",
            manifest_path=self.manifest_path
        )

        self.assertTrue(
            is_document_indexed(
                self.hash_one,
                self.manifest_path
            )
        )

        self.assertFalse(
            is_document_indexed(
                self.hash_two,
                self.manifest_path
            )
        )

    def test_manifest_persists_after_reloading(self):
        mark_document_indexed(
            self.hash_one,
            source="Experiment.pdf",
            document_id="document-123",
            manifest_path=self.manifest_path
        )

        with open(self.manifest_path, "r", encoding="utf-8") as file:
            saved_data = json.load(file)

        self.assertIn(
            self.hash_one,
            saved_data["documents"]
        )

        self.assertEqual(
            saved_data["documents"][self.hash_one]["source"],
            "Experiment.pdf"
        )

    def test_get_document_record(self):
        mark_document_indexed(
            self.hash_one,
            source="Module 3.pdf",
            document_id="document-123",
            manifest_path=self.manifest_path
        )

        record = get_document_record(
            self.hash_one,
            self.manifest_path
        )

        self.assertIsNotNone(record)
        self.assertEqual(record["source"], "Module 3.pdf")
        self.assertEqual(record["document_id"], "document-123")
        self.assertIn("indexed_at", record)

    def test_invalid_hash_is_rejected(self):
        with self.assertRaises(ValueError):
            is_document_indexed(
                "not-a-valid-hash",
                self.manifest_path
            )

    def test_corrupted_manifest_is_not_silently_reset(self):
        self.manifest_path.write_text(
            "{invalid json",
            encoding="utf-8"
        )

        with self.assertRaises(RuntimeError):
            is_document_indexed(
                self.hash_one,
                self.manifest_path
            )


if __name__ == "__main__":
    unittest.main()
