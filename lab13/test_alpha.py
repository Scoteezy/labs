"""Regressions for fallback identity and the API's actual image resources."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from lab11.inspect import ApiError
from lab12.verify import CONTEXT
from lab13.service import AlphaService
from lab13.record import local_server
from http.client import HTTPConnection


class AlphaTests(unittest.TestCase):
    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.db = Path(self.temporary.name) / "alpha.sqlite"

    def test_outage_and_normal_inspection_have_distinct_saved_results(self):
        payload = {"record_id": "PAIR001_08", "context": CONTEXT}
        normal = AlphaService(self.db).inspect(payload)
        degraded = AlphaService(self.db, simulate_failure=True)
        fallback = degraded.inspect(payload)
        self.assertNotEqual(normal["inspection_id"], fallback["inspection_id"])
        self.assertEqual(normal["assessment"], "suspected_distortion")
        self.assertEqual(fallback["status"], "fallback")
        self.assertEqual(fallback["assessment"], "manual_review")
        self.assertIsNone(fallback["machine_result"])
        self.assertFalse(fallback["release_allowed"])
        response = degraded.feedback({
            "event_id": "E_test_fallback", "inspection_id": fallback["inspection_id"],
            "actor": "designer_demo", "action": "escalate", "note": "Нужна ручная проверка",
        })
        self.assertEqual(response["status"], "pending_review")
        self.assertEqual(AlphaService(self.db).inspect(payload)["inspection_id"], normal["inspection_id"])

    def test_invalid_input_and_unknown_pair_do_not_become_fallback(self):
        degraded = AlphaService(self.db, simulate_failure=True)
        for payload, expected in (
            ({"record_id": "PAIR999_99", "context": CONTEXT}, 404),
            ({"record_id": "PAIR001_01", "context": {}}, 400),
        ):
            with self.subTest(payload=payload), self.assertRaises(ApiError) as error:
                degraded.inspect(payload)
            self.assertEqual(error.exception.status, expected)
        self.assertEqual(degraded.store.events(), [])

    def test_user_rules_and_model_outage_have_distinct_reasons(self):
        degraded = AlphaService(self.db, simulate_failure=True)
        output = degraded.inspect({
            "record_id": "PAIR001_01",
            "context": {**CONTEXT, "label_visible": False},
        })
        self.assertEqual(output["status"], "manual_review")
        self.assertEqual(output["reasons"], ["label_visibility_not_confirmed"])

    def test_returned_images_match_the_frozen_catalog(self):
        service = AlphaService(self.db)
        with local_server(service) as port:
            for kind in ("original", "candidate"):
                connection = HTTPConnection("127.0.0.1", port, timeout=5)
                try:
                    connection.request("GET", f"/pairs/PAIR001_01/{kind}")
                    response = connection.getresponse()
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.getheader("Content-Type"), "image/png")
                    self.assertEqual(response.read(), service.image("PAIR001_01", kind))
                finally:
                    connection.close()


if __name__ == "__main__":
    unittest.main()
