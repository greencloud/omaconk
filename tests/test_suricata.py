import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from metrics import latest_suricata_alert


class SuricataAlertTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.logs = Path(directory.name)

    def event(self, timestamp, signature, sid=42):
        return json.dumps({
            "event_type": "alert",
            "timestamp": timestamp,
            "alert": {"signature": signature, "signature_id": sid},
        })

    def test_uses_latest_timestamp_and_preserves_plain_text_signature(self):
        log = self.logs / "eve.json"
        log.write_text("\n".join([
            self.event("2026-12-07T01:01:00+0000", "<img src=example>"),
            self.event("2026-12-07T01:00:00+0000", "Older alert"),
            '{"event_type":"alert","alert":',
        ]))
        self.assertEqual(latest_suricata_alert(self.logs), {
            "signature": "<img src=example>",
            "timestamp": "2026-12-07T01:01:00+00:00",
        })

    def test_checks_older_rotated_file_after_stats_and_setup_test(self):
        (self.logs / "eve-2026-12-08.json").write_text("\n".join([
            '{"event_type":"stats"}',
            self.event("2026-12-08T01:00:00+0000", "Local Suricata live verification", 1000002),
        ]))
        (self.logs / "eve-2026-12-07.json").write_text(
            self.event("2026-12-07T01:00:00+0000", "Custom alert", 1000002)
        )
        self.assertEqual(latest_suricata_alert(self.logs)["signature"], "Custom alert")

    def test_distinguishes_no_alerts_from_unavailable_logs(self):
        self.assertEqual(latest_suricata_alert(self.logs), {})
        self.assertIsNone(latest_suricata_alert(self.logs / "missing"))
