"""Giovanni Venegas · Verification notes.

I test invitation safeguards before any change to the test roster. All identities and HTTP responses in these fixtures are synthetic.
"""

"""Tests use synthetic identities and never call Atlassian. Initial scaffold generated with ChatGPT."""
import unittest
from unittest.mock import Mock, patch

from app import app
from confluence import CHECK, CURRENT, INVITE, Config, Confluence, SetupError


class UserManagementTests(unittest.TestCase):
    def setUp(self):
        self.c = Config("dedicated-test.atlassian.net", "12345678-0000-0000-0000-000000000001",
                        "test-id", "admin@example.test", tuple(f"user-{i}@example.test" for i in range(1, 5)))
        self.client = Confluence(self.c, "fake", opener=Mock())

    def test_wrong_cloud_stops_before_authenticated_call(self):
        with patch.object(self.client, "_json", return_value={"cloudId": "other"}) as fn:
            with self.assertRaises(SetupError):
                self.client.invite(1)
            fn.assert_called_once_with(f"https://{self.c.site}/_edge/tenant_info", authenticated=False)

    def test_wrong_admin_identity_blocks_invites(self):
        with patch.object(self.client, "_json", return_value={"cloudId": self.c.cloud_id}):
            with patch.object(self.client, "_api", return_value={"accountId": "other"}) as fn:
                with self.assertRaises(SetupError):
                    self.client.invite(1)
                fn.assert_called_once_with(CURRENT)

    def test_existing_access_skips_invite(self):
        with patch.object(self.client, "verify"), patch.object(self.client, "_api", return_value={
            "emailsWithoutAccess": [], "invalidEmails": []
        }) as fn:
            self.assertIn("No new invitation", self.client.invite(1))
            fn.assert_called_once_with(CHECK, {"emails": [self.c.standard_emails[0]]})

    def test_live_write_is_only_one_standard_user_and_not_proof_of_activation(self):
        email = self.c.standard_emails[1]
        with patch.object(self.client, "verify"), patch.object(self.client, "_api", side_effect=[
            {"emailsWithoutAccess": [email], "invalidEmails": []},
            {"emailsWithoutAccess": [email], "invalidEmails": []}
        ]) as fn:
            self.assertIn("not yet verified", self.client.invite(2))
            fn.assert_called_with(INVITE, {"emails": [email]})

    def test_preview_and_home_work_without_credentials(self):
        result = app.test_cli_runner().invoke(args=["invite-user", "1"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("No request sent.", result.output)
        page = app.test_client().get("/technical")
        self.assertEqual(page.status_code, 200)
        for label in ("admin-user", "user-1", "user-2", "user-3", "user-4"):
            self.assertIn(label.encode(), page.data)

    def test_invalid_access_shape_stops_write(self):
        with patch.object(self.client, "verify"), patch.object(self.client, "_api", return_value={}) as fn:
            with self.assertRaises(SetupError):
                self.client.invite(1)
            self.assertEqual(fn.call_count, 1)


if __name__ == "__main__":
    unittest.main()
