"""Giovanni Venegas · Verification notes.

I test invitation safeguards before any change to the test roster. All identities and HTTP responses in these fixtures are synthetic.
"""

# I want a reviewer to distinguish an invitation from an activated account. I use fake identities
# to test the preflight and prove that a mismatched tenant or caller stops before an invitation
# goes out.

"""Tests use synthetic identities and never call Atlassian. Initial scaffold generated with ChatGPT."""
import unittest
from unittest.mock import Mock, patch

from app import app
from confluence import CHECK, CURRENT, INVITE, Config, Confluence, SetupError


class UserManagementTests(unittest.TestCase):
    def setUp(self):
        # I create one synthetic administrator and four synthetic standard slots with a mock
        # opener, so no request reaches Atlassian.
        self.c = Config("dedicated-test.atlassian.net", "12345678-0000-0000-0000-000000000001",
                        "test-id", "admin@example.test", tuple(f"user-{i}@example.test" for i in range(1, 5)))
        self.client = Confluence(self.c, "fake", opener=Mock())

    def test_wrong_cloud_stops_before_authenticated_call(self):
        # I return a wrong cloud ID and prove the public tenant check is the only request made.
        with patch.object(self.client, "_json", return_value={"cloudId": "other"}) as fn:
            with self.assertRaises(SetupError):
                self.client.invite(1)
            fn.assert_called_once_with(f"https://{self.c.site}/_edge/tenant_info", authenticated=False)

    def test_wrong_admin_identity_blocks_invites(self):
        # I let the site match but return the wrong caller to show that matching the tenant alone
        # is insufficient.
        with patch.object(self.client, "_json", return_value={"cloudId": self.c.cloud_id}):
            with patch.object(self.client, "_api", return_value={"accountId": "other"}) as fn:
                with self.assertRaises(SetupError):
                    self.client.invite(1)
                fn.assert_called_once_with(CURRENT)

    def test_existing_access_skips_invite(self):
        # I model an active user and require the access check to skip a redundant invitation.
        with patch.object(self.client, "verify"), patch.object(self.client, "_api", return_value={
            "emailsWithoutAccess": [], "invalidEmails": []
        }) as fn:
            self.assertIn("No new invitation", self.client.invite(1))
            fn.assert_called_once_with(CHECK, {"emails": [self.c.standard_emails[0]]})

    def test_live_write_is_only_one_standard_user_and_not_proof_of_activation(self):
        # I keep the selected slot without access on readback. Sending one invitation is not
        # evidence that it was accepted.
        email = self.c.standard_emails[1]
        with patch.object(self.client, "verify"), patch.object(self.client, "_api", side_effect=[
            {"emailsWithoutAccess": [email], "invalidEmails": []},
            {"emailsWithoutAccess": [email], "invalidEmails": []}
        ]) as fn:
            self.assertIn("not yet verified", self.client.invite(2))
            fn.assert_called_with(INVITE, {"emails": [email]})

    def test_preview_and_home_work_without_credentials(self):
        # I run without credentials so I can confirm preview stays offline and setup still lists
        # all five roles.
        result = app.test_cli_runner().invoke(args=["invite-user", "1"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("No request sent.", result.output)
        page = app.test_client().get("/technical")
        self.assertEqual(page.status_code, 200)
        for label in ("admin-user", "user-1", "user-2", "user-3", "user-4"):
            self.assertIn(label.encode(), page.data)

    def test_invalid_access_shape_stops_write(self):
        # I return a malformed access check and stop before the invitation endpoint.
        with patch.object(self.client, "verify"), patch.object(self.client, "_api", return_value={}) as fn:
            with self.assertRaises(SetupError):
                self.client.invite(1)
            self.assertEqual(fn.call_count, 1)


    def test_status_uses_a_hidden_token_prompt_without_printing_identities(self):
        # I exercise the actual CLI with a synthetic token. The mock client cannot contact Confluence.
        emails = (self.c.admin_email, *self.c.standard_emails)
        self.client.status = Mock(return_value=dict.fromkeys(emails, "site access reported"))
        with patch("app.Config.load", return_value=self.c), patch("app.Confluence", return_value=self.client) as make_client, patch.object(self.client, "verify"):
            result = app.test_cli_runner().invoke(args=["user-status"], input="synthetic-user-status-token\n",
                                                  env={"ATLASSIAN_API_TOKEN": None})
        self.assertEqual(result.exit_code, 0, result.output)
        make_client.assert_called_once_with(self.c, "synthetic-user-status-token")
        self.client.status.assert_called_once_with(emails)
        self.assertIn("Atlassian test-site API token", result.output)
        self.assertIn("user-4: site access reported", result.output)
        self.assertNotIn("synthetic-user-status-token", result.output)
        self.assertNotIn(self.c.admin_email, result.output)

    def test_status_uses_existing_environment_credential_without_prompting(self):
        emails = (self.c.admin_email, *self.c.standard_emails)
        self.client.status = Mock(return_value=dict.fromkeys(emails, "site access reported"))
        with patch("app.Config.load", return_value=self.c), patch("app.Confluence", return_value=self.client) as make_client, patch.object(self.client, "verify"):
            result = app.test_cli_runner().invoke(args=["user-status"], env={"ATLASSIAN_API_TOKEN": "synthetic-env-token"})
        self.assertEqual(result.exit_code, 0, result.output)
        make_client.assert_called_once_with(self.c, "synthetic-env-token")
        self.assertNotIn("Atlassian test-site API token", result.output)
        self.assertNotIn("synthetic-env-token", result.output)


if __name__ == "__main__":
    unittest.main()
