import unittest

from app.utils.text_util import clamp_confidence, content_type_from_key, split_sections


class SplitSectionsTest(unittest.TestCase):
    def test_splits_on_separator_lines(self):
        text = "Pension rules\nApply at Social Welfare.\n---\nWater\nCall 1916.\n---\n"
        self.assertEqual(split_sections(text), ["Pension rules\nApply at Social Welfare.", "Water\nCall 1916."])

    def test_ignores_dashes_inside_a_line(self):
        self.assertEqual(split_sections("Open 9 --- 5\nDaily"), ["Open 9 --- 5\nDaily"])

    def test_empty_text_gives_no_sections(self):
        self.assertEqual(split_sections("  \n---\n  "), [])


class ContentTypeTest(unittest.TestCase):
    def test_known_and_unknown(self):
        self.assertEqual(content_type_from_key("petitions/a.png"), "image/png")
        self.assertEqual(content_type_from_key("petitions/a.webp"), "image/webp")
        self.assertEqual(content_type_from_key("petitions/a"), "image/jpeg")


class ClampTest(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual(clamp_confidence(-1), 0.0)
        self.assertEqual(clamp_confidence(3), 1.0)
        self.assertAlmostEqual(clamp_confidence(0.42), 0.42)
