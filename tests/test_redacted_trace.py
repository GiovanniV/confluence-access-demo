"""Giovanni Venegas · Verification notes.

I test the exact boundary between a useful HTTP trace and leaked credentials or request values.
"""

# I can run these on screen without signing in or causing an incident in the tenant. A fake
# upstream failure lets me show the same handling used by the real client and confirm that
# secrets, raw upstream text, and automatic retries stay out.

import unittest
from unittest.mock import MagicMock, Mock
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


class TransportFailureTests(unittest.TestCase):
    """I use fake responses to test transport errors without making live calls."""

    def setUp(self):
        config = Config("sandbox.atlassian.net", "fixture-cloud", "fixture-caller",
                        "reviewer@example.test", ())
        self.opener = Mock()
        self.client = Confluence(config, "fixture-token", self.opener)

    def test_http_errors_are_actionable_redacted_and_not_retried(self):
        # I classify common errors without reflecting the upstream body or message.
        for status, hint in {
            401: "check token",
            402: "verify plan entitlement",
            403: "verify scopes and account permissions",
            404: "verify the Cloud ID and endpoint availability",
            429: "wait before checking current state again",
        }.items():
            with self.subTest(status=status):
                self.opener.reset_mock()
                self.opener.open.side_effect = HTTPError(
                    "https://api.atlassian.com", status, "upstream detail", {}, None
                )
                with self.assertRaisesRegex(SetupError, hint) as error:
                    self.client._api("/wiki/rest/api/group")
                self.assertIn("No automatic retry.", str(error.exception))
                self.assertNotIn("upstream detail", str(error.exception))
                self.assertNotIn("fixture-token", str(error.exception))
                self.opener.open.assert_called_once()

    def test_malformed_wrong_shape_and_oversized_bodies_are_rejected(self):
        # A 200 with unusable data is not a confirmation of a successful check.
        for raw, hint in (
            (b"{", "Could not verify Atlassian"),
            (b"[]", "Unexpected JSON shape"),
            (b"x" * 1_048_577, "Unexpectedly large"),
        ):
            with self.subTest(hint=hint):
                self.opener.reset_mock()
                result = MagicMock()
                result.__enter__.return_value = Mock(status=200, **{"read.return_value": raw})
                self.opener.open.return_value = result
                with self.assertRaisesRegex(SetupError, hint):
                    self.client._api("/wiki/rest/api/group")
                self.opener.open.assert_called_once()
                self.assertEqual(self.opener.open.call_args.kwargs["timeout"], 15)
                result.__enter__.return_value.read.assert_called_once_with(1_048_577)

    def test_timeout_after_write_requires_inspection_instead_of_retry(self):
        # The server could have accepted the write before the connection timed out.
        self.opener.open.side_effect = TimeoutError("upstream detail")
        with self.assertRaisesRegex(SetupError, "Check state before any retry") as error:
            self.client._request("/wiki/api/v2/pages/123", {"id": "123"}, method="PUT")
        self.assertNotIn("upstream detail", str(error.exception))
        self.opener.open.assert_called_once()
        self.assertEqual(self.opener.open.call_args.args[0].get_method(), "PUT")

class TerminalRehearsalTests(unittest.TestCase):
    def test_cli_shows_real_error_messages_without_live_transport(self):
        # I make real transport construction fail if the rehearsal accidentally tries to use it.
        from unittest.mock import patch
        with patch("confluence.build_opener", side_effect=AssertionError("Network opener must not run")):
            result = app.test_cli_runner().invoke(args=["error-demo"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("OFFLINE REHEARSAL", result.output)
        self.assertIn("/wiki/rest/api/user/current -> 200", result.output)
        self.assertIn("/wiki/rest/api/group -> 401", result.output)
        self.assertIn("Handled: Atlassian HTTP 401", result.output)
        self.assertIn("Check state before any retry", result.output)
        self.assertIn("Read back the page version and event ID", result.output)
        for secret in ("fixture-cloud", "offline-fixture", "synthetic transport detail", "synthetic upstream detail"):
            self.assertNotIn(secret, result.output)

    def test_technical_page_contains_copyable_error_rehearsal_in_main_terminal_sequence(self):
        html = app.test_client().get("/technical").text
        start = html.index('id="terminal-errors"')
        end = html.index("More: provision, troubleshoot, or revisit live access")
        self.assertLess(html.index('id="run"'), start)
        self.assertLess(start, end)
        self.assertIn('.venv/bin/python -m flask --app app error-demo', html[start:end])
        self.assertIn('data-copy="error-rehearsal"', html[start:end])
        self.assertNotIn("<b>Say:</b>", html)
        self.assertIn('group-management --live-check --trace', html[start:end])

class WorkspaceTraceTests(unittest.TestCase):
    def test_workspace_trace_locates_the_failed_read_without_recording_a_pass(self):
        from unittest.mock import patch
        from error_rehearsal import FixtureOpener

        config = Config("sandbox.atlassian.net", "example-cloud", "example-admin", "example-admin@example.test", ())
        opener = FixtureOpener(b'{"cloudId":"example-cloud"}', b'{"accountId":"example-admin"}',
                               HTTPError("https://api.atlassian.com", 401, "not for output", {}, None))

        def fixture_client(config, token, *, trace=None):
            return Confluence(config, token, opener=opener, trace=trace)

        roster = {f"user-{i}": f"example-{i}" for i in range(1, 5)}
        with patch("app.Config.load", return_value=config), patch("app.roster", return_value=roster), patch("app.Confluence", side_effect=fixture_client), patch("app.demo_console.save") as save:
            result = app.test_cli_runner().invoke(args=["workspace-management", "--live-check", "--trace"],
                                                  env={"ATLASSIAN_API_TOKEN":"example-token"})
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("/wiki/rest/api/user/current -> 200", result.output)
        self.assertIn("/ex/confluence/{cloudId}/wiki/api/v2/space-role-mode -> 401", result.output)
        self.assertNotIn("example-token", result.output)
        self.assertNotIn("example-cloud", result.output)
        self.assertEqual(opener.calls, 3)
        save.assert_not_called()

    def test_workspace_trace_disallows_provisioning_and_redacts_space_ids(self):
        result = app.test_cli_runner().invoke(args=["workspace-management", "--trace", "--confirm-site", "sandbox.atlassian.net", "--create-page"])
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("only with --live-check", result.output)
        from error_rehearsal import FixtureOpener
        events = []
        client = Confluence(Config("sandbox.atlassian.net", "example-cloud", "example-admin", "example-admin@example.test", ()),
                            "example-token", opener=FixtureOpener(b'{"results":[]}'), trace=events.append)
        client._api("/wiki/api/v2/spaces/987654321/role-assignments?cursor=sample")
        self.assertIn("/spaces/{spaceId}/role-assignments -> 200", events[0])
        self.assertNotIn("987654321", events[0])
        self.assertNotIn("sample", events[0])
