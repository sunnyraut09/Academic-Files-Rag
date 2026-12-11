
import unittest

from backend.pdf_ingestion import (
    MIN_TEXT_CHARS,
    is_text_quality_sufficient,
    should_skip_ocr,
)


class OCRQualityTests(unittest.TestCase):

    def test_minimum_text_threshold_is_configured(self):
        self.assertEqual(MIN_TEXT_CHARS, 50)

    def test_normal_paragraph_is_accepted(self):
        text = (
            "Real-Time Operating Systems coordinate tasks, "
            "scheduling, and resource management."
        )

        self.assertTrue(is_text_quality_sufficient(text))

    def test_garbled_text_is_rejected(self):
        text = (
            "RobocrazeModule / Example ee Se "
            "Cee eee en ee ae"
        )

        self.assertFalse(is_text_quality_sufficient(text))

    def test_short_text_is_rejected(self):
        self.assertFalse(
            is_text_quality_sufficient("Robocraze Module Example")
        )

    def test_empty_text_is_rejected(self):
        self.assertFalse(is_text_quality_sufficient(""))

    def test_whitespace_is_rejected(self):
        self.assertFalse(is_text_quality_sufficient(" " * 200))

    def test_code_like_text_is_not_rejected_just_for_few_vowels(self):
        text = (
            "void setup() { pinMode(LED_BUILTIN, OUTPUT); } "
            "void loop() { digitalWrite(LED_BUILTIN, HIGH); }"
        )

        self.assertTrue(is_text_quality_sufficient(text))

    def test_short_readable_heading_skips_ocr(self):
        self.assertTrue(
            should_skip_ocr("Module 3 Interfacing Devices")
        )

    def test_empty_page_requires_ocr(self):
        self.assertFalse(should_skip_ocr(""))

    def test_garbled_text_requires_ocr(self):
        self.assertFalse(
            should_skip_ocr(
                "RobocrazeModule / Example ee Se "
                "Cee eee en ee ae"
            )
        )

    def test_normal_paragraph_skips_ocr(self):
        self.assertTrue(
            should_skip_ocr(
                "Real-Time Operating Systems coordinate tasks, "
                "scheduling, and resource management."
            )
        )


if __name__ == "__main__":
    unittest.main()
