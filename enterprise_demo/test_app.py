import tempfile
import unittest
from pathlib import Path

from app import DemoStore


class EnterpriseDemoTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = DemoStore(str(Path(self.tmp.name) / "demo.db"))

    def tearDown(self):
        self.store.conn.close()
        self.tmp.cleanup()

    def test_synthetic_order_only(self):
        order = self.store.get_order("SYNTH-XM-001")
        self.assertEqual(order["product_model"], "Xiaomi 15")
        self.assertTrue(order["order_id"].startswith("SYNTH-"))

    def test_review_draft_is_idempotent(self):
        first, first_created = self.store.create_review_draft("T-001", "refund_review", "idem-001")
        second, second_created = self.store.create_review_draft("T-001", "refund_review", "idem-001")
        self.assertEqual(first["draft_id"], second["draft_id"])
        self.assertTrue(first_created)
        self.assertFalse(second_created)
        count = self.store.conn.execute("SELECT COUNT(*) FROM review_drafts").fetchone()[0]
        self.assertEqual(count, 1)
        self.assertEqual(first["status"], "pending_human_review")

    def test_lab_search_is_tenant_isolated(self):
        ccnu = self.store.search("ccnu_edu_college_demo", "安全准入")
        seu = self.store.search("seu_materials_lab_demo", "安全准入")
        self.assertTrue(ccnu)
        self.assertFalse(seu)
        self.assertTrue(all(item["tenant_id"] == "ccnu_edu_college_demo" for item in ccnu))

    def test_feedback_is_persisted(self):
        feedback = self.store.add_feedback("trace-1", "ccnu_edu_college_demo", "useful", "引用清晰")
        self.assertEqual(feedback["label"], "useful")
        count = self.store.conn.execute("SELECT COUNT(*) FROM feedback").fetchone()[0]
        self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main()
