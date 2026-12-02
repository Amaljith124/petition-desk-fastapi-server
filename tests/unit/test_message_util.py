import unittest

from app.utils.message_util import message_text


class MessageTextTest(unittest.TestCase):
    def test_string(self):
        self.assertEqual(message_text("hello"), "hello")

    def test_parts(self):
        self.assertEqual(
            message_text([{"type": "text", "text": "Hi "}, {"type": "tool_use", "id": "x"}, "there"]), "Hi there"
        )
