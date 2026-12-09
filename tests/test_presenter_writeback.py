"""Giovanni Venegas · Verification notes.

I test the inspector's versioned write and readback from a fake client. These tests do not represent a live sandbox write.
"""

# I don't rely on a mock saying PUT succeeded. The tests model a returned version and a separate
# readback, plus cases that must stop before writing. That is the distinction I want a reviewer
# to see in the command implementation.

import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from confluence import SetupError
from presenter_evidence import TITLE, write_inspector_event

BODY = "<p>FICTIONAL CLIENT EXERCISE</p><p>Decision gate: Hold.</p><p>What changed: New discrepancy.</p><p>RELEASE RULE: Confirm disposition.</p>"
CONFIG = {"pilot_playbook_path":"/wiki/spaces/OXCOLLAB/pages/77"}

def page(version, body=BODY):
    # I build only the version and storage-format content that the write path reads from a page.
    return {"id":"77","title":TITLE,"status":"current","version":{"number":version},"body":{"storage":{"value":body}}}

class InspectorWritebackTests(unittest.TestCase):
    def client(self):
        # I stub the sandbox client so I can inspect writes without changing a live page.
        return Mock(config=SimpleNamespace(site="sandbox.atlassian.net"))

    def test_versions_and_reads_back_escaped_event(self):
        # I start at version three and read back version four. Angle brackets prove that operator
        # notes remain text, not markup.
        client = self.client()
        client._api.side_effect = [page(3), page(4, BODY+"<p>Inspection event QA-029-01: &lt;hold&gt;</p>")]
        client._request.return_value = {"id":"77","version":{"number":4}}
        self.assertEqual(write_inspector_event(client,CONFIG,"QA-029-01","<hold>"),4)
        path, payload = client._request.call_args.args
        self.assertEqual(path,"/wiki/api/v2/pages/77")
        self.assertEqual(client._request.call_args.kwargs,{"method":"PUT"})
        self.assertEqual(payload["version"]["number"],4)
        self.assertIn("&lt;hold&gt;",payload["body"]["value"])
        self.assertEqual(client.verify.call_count,2)

    def test_duplicate_and_restricted_target_do_not_write(self):
        # I try a duplicate event ID and a restricted destination independently; neither should
        # send a PUT.
        client = self.client()
        client._api.return_value = page(3,BODY+"<p>Inspection event QA-029-01:</p>")
        with self.assertRaisesRegex(SetupError,"already present"):
            write_inspector_event(client,CONFIG,"QA-029-01","Hold.")
        with self.assertRaisesRegex(SetupError,"No approved"):
            write_inspector_event(client,{"pilot_playbook_path":"/wiki/spaces/OXRESTRICT/pages/77"},"QA-029-01","Hold.")
        client._request.assert_not_called()
