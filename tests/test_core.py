import hashlib
import hmac
import unittest

from app.matching import matches, normalize, parse_keywords
from app.security import valid_signature


class MatchingTests(unittest.TestCase):
    def test_keywords_split_like_hashtags(self):
        self.assertEqual(parse_keywords("price, #details تفصيل،سعر"), ["price", "details", "تفصيل", "سعر"])

    def test_keyword_inside_longer_sentence(self):
        self.assertTrue(matches("ممكن التفصيل لو سمحت", "تفصيل"))

    def test_case_and_arabic_variants(self):
        self.assertTrue(matches("I want ADIDAS please", "adidas"))
        self.assertEqual(normalize("أديداس"), normalize("اديداس"))
        self.assertTrue(matches("سعر الحذاء؟", "سَعر"))

    def test_no_match(self):
        self.assertFalse(matches("nice video", "price"))

    def test_empty_keywords_match_everything(self):
        self.assertTrue(matches("anything", ""))


class SignatureTests(unittest.TestCase):
    def test_valid_and_invalid(self):
        body = b'{"a":1}'
        good = "sha256=" + hmac.new(b"secret", body, hashlib.sha256).hexdigest()
        self.assertTrue(valid_signature("secret", body, good))
        self.assertFalse(valid_signature("secret", body, "sha256=00"))
        self.assertFalse(valid_signature("secret", body, None))
        self.assertFalse(valid_signature("", body, good))


if __name__ == "__main__":
    unittest.main()
