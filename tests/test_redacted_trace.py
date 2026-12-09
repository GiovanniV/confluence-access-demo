"""Giovanni Venegas · Verification notes.

I test the exact boundary between a useful HTTP trace and leaked credentials or request values.
"""

import unittest
from unittest.mock import Mock
from urllib.error import HTTPError

from app import app
from confluence import Config, Confluence, SetupError
from group_management import reconcile


class TraceTests(unittest.TestCase):
    def test_successful_verify_then_first_401_without_private_values(self):
        # I model the real troubleshooting sequence: the tenant and identity checks pass, then
        # group read returns 401.
        config = Config("sandbox.atlassian.net", "private-cloud-id", "private-caller",
                        "private-email@example.test", ())
        opener = Mock()
        def result(raw):
            # I return a context manager shaped like a successful urllib response so the real
            # client handles it normally.
            context = Mock()
            context.__enter__ = Mock(return_value=Mock(status=200, **{"read.return_value": raw}))
            context.__exit__ = Mock(return_value=False)
            return context
        opener.open.side_effect = [
            result(b'{"cloudId":"private-cloud-id"}'),
            result(b'{"accountId":"private-caller"}'),
            HTTPError("https://api.atlassian.com", 401, "not shown", {}, None)
        ]
        events = []
        client = Confluence(config, "private-token", opener, trace=events.append)
        with self.assertRaisesRegex(SetupError, "HTTP 401"):
            reconcile(client, {f"user-{i}": f"example-{i}" for i in range(1, 5)})
        # I compare every line to prove credentials and private IDs do not appear in the trace.
        self.assertEqual(events, [
            "GET sandbox.atlassian.net /_edge/tenant_info -> 200 (auth: none)",
            "GET api.atlassian.com /ex/confluence/{cloudId}/wiki/rest/api/user/current -> 200 (auth: Basic)",
            "GET api.atlassian.com /ex/confluence/{cloudId}/wiki/rest/api/group -> 401 (auth: Basic)",
        ])
        self.assertEqual(opener.open.call_count, 3)

    def test_trace_cannot_apply_writes(self):
        # I make tracing read-only by asserting the CLI rejects it when combined with a confirmed
        # apply.
        result = app.test_cli_runner().invoke(args=["group-management", "--trace", "--confirm-site", "sandbox.atlassian.net"])
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("only with --live-check", result.output)
