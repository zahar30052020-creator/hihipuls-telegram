import unittest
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
        self.assertEqual(cover.read(8), bytes.fromhex("89504e470d0a1a0a"))
        cover.close()

    def test_only_scheduled_events_publish(self):
        self.assertTrue(publish_batch.should_publish("schedule"))
        self.assertFalse(publish_batch.should_publish("workflow_dispatch"))
        self.assertFalse(publish_batch.should_publish("push"))


if __name__ == "__main__":
    unittest.main()
