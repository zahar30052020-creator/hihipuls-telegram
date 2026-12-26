import unittest
from unittest.mock import patch
from pathlib import Path

import publish_batch


class EditorialQueueTests(unittest.TestCase):
    def test_queue_has_twelve_posts(self):
        posts = publish_batch.load_posts()
        self.assertEqual(len(posts), 12)
        self.assertTrue(all(post.strip() for post in posts))
        self.assertTrue(all(len(post) <= 4000 for post in posts))

    def test_cover_is_generated_as_png(self):
        cover = publish_batch.make_cover("ПРОВЕРКА РАБОТЫ ОБЛОЖКИ", 1)
        self.assertEqual(cover.name, "hihipuls-01.png")
        self.assertEqual(cover.read(8), b"\\x89PNG\\r\\n\\x1a\\n")
        cover.close()


if __name__ == "__main__":
    unittest.main()
