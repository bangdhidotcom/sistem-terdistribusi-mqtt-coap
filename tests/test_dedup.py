"""Unit test deduplikasi pada implementasi ConversionServer yang dipakai runtime."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from conversion_server import ConversionServer  # noqa: E402
from common.schema import make_message  # noqa: E402


class TestDedup(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="dedup-unit-")
        self.server = ConversionServer("127.0.0.1", 1883, "127.0.0.1", 5683,
                                       "iot/m2c", "iot/c2m", self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_first_time_processed(self):
        msg = make_message("coap_client", 1, b"data", "c2m")
        self.assertTrue(self.server._claim_id(msg["id"]))

    def test_duplicate_skipped(self):
        msg = make_message("coap_client", 1, b"data", "c2m")
        self.assertTrue(self.server._claim_id(msg["id"]))
        self.assertFalse(self.server._claim_id(msg["id"]))

    def test_different_id_processed(self):
        self.assertTrue(self.server._claim_id(
            make_message("coap_client", 1, b"data", "c2m")["id"]))
        self.assertTrue(self.server._claim_id(
            make_message("coap_client", 2, b"data", "c2m")["id"]))

    def test_duplicate_logged_as_skip_dup(self):
        mid = make_message("mqtt_publisher", 1, b"data", "m2c")["id"]
        self.server._claim_id(mid)
        self.server._claim_id(mid)
        log = Path(self.tmp.name) / "conversion_server.jsonl"
        records = [line for line in log.read_text(encoding="utf-8").splitlines()
                   if line.strip()]
        self.assertEqual(sum('"SKIP_DUP"' in line for line in records), 1)


if __name__ == "__main__":
    unittest.main()
