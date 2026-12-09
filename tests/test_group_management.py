"""Giovanni Venegas · Verification notes.

I test group reconciliation against a fake API so membership, no-op retries, and refusal to touch unauthorized accounts can be checked safely.
"""

import unittest
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

from app import app
from confluence import SetupError
from group_management import GROUP, GROUPS, SLOTS, reconcile

ROSTER = {slot: f"standard-{i}" for i, slot in enumerate(SLOTS, 1)}


class FakeConfluence:
    config = SimpleNamespace(admin_account_id="admin-test")

    def __init__(self, *, exists=False, members=(), persist=True, verified=True):
        self.exists = exists
        self.members = set(members)
        self.persist = persist
        self.verified = verified
        self.writes = []

    def verify(self):
        if not self.verified:
            raise SetupError("Wrong tenant")

    def _api(self, url, body=None, **kwargs):
        uri = urlsplit(url)
        qs = parse_qs(uri.query)
        if body is not None:
            self.writes.append((uri.path, body))
        if uri.path == GROUPS:
            group = {"name": GROUP, "id": "group-id"}
            if body is not None:
                self.exists = True
                return group
            return {"results": [group] if self.exists else []}
        if uri.path.endswith("/membersByGroupId"):
            ids = sorted(self.members)
            start = int(qs["start"][0])
            return {"results": [{"accountId": a} for a in ids[start:start+2]], "totalSize": len(ids)}
        if uri.path.endswith("/userByGroupId"):
            if qs["groupId"] != ["group-id"] or not kwargs.get("allow_empty"):
                raise AssertionError("Unexpected membership write")
            if self.persist:
                self.members.add(body["accountId"])
            return {}
        if uri.path.endswith("/user"):
            return {"accountId": qs["accountId"][0]}
        raise AssertionError("Unexpected endpoint")


class GroupTests(unittest.TestCase):
    def test_dry_run_and_dashboard(self):
        cli = app.test_cli_runner().invoke(args=["group-management"])
        self.assertEqual(cli.exit_code, 0)
        self.assertIn("No API calls", cli.output)
        page = app.test_client().get("/technical").get_data(as_text=True)
        self.assertIn(GROUP, page)
        self.assertIn("not a live result", page)

    def test_creates_group_adds_four_and_reads_all_pages(self):
        api = FakeConfluence()
        self.assertIn("Verified: 4/4", reconcile(api, ROSTER, apply=True))
        self.assertEqual(api.writes[0], (GROUPS, {"name": GROUP}))
        self.assertEqual([data["accountId"] for _, data in api.writes[1:]], list(ROSTER.values()))

    def test_rerun_is_noop(self):
        api = FakeConfluence(exists=True, members=ROSTER.values())
        self.assertIn("Verified: 4/4", reconcile(api, ROSTER, apply=True))
        self.assertEqual(api.writes, [])

    def test_existing_partial_group_gets_only_missing_user(self):
        api = FakeConfluence(exists=True, members=list(ROSTER.values())[:3])
        self.assertIn("Verified: 4/4", reconcile(api, ROSTER, apply=True))
        self.assertEqual(api.writes, [(GROUPS + "/userByGroupId", {"accountId": ROSTER["user-4"]})])

    def test_rejects_admin_in_config_or_existing_group(self):
        api = FakeConfluence(exists=True, members=["admin-test"])
        with self.assertRaisesRegex(SetupError, "administrator"):
            reconcile(api, {**ROSTER, "user-1": "admin-test"}, apply=True)
        with self.assertRaisesRegex(SetupError, "Unexpected membership"):
            reconcile(api, ROSTER, apply=True)
        self.assertEqual(api.writes, [])

    def test_unverified_tenant_never_writes(self):
        api = FakeConfluence(verified=False)
        with self.assertRaisesRegex(SetupError, "Wrong tenant"):
            reconcile(api, ROSTER, apply=True)
        self.assertEqual(api.writes, [])

    def test_live_read_only_and_no_unconfirmed_success(self):
        api = FakeConfluence(exists=True, persist=False)
        self.assertIn("0/4", reconcile(api, ROSTER))
        self.assertEqual(api.writes, [])
        with self.assertRaisesRegex(SetupError, "not confirmed"):
            reconcile(api, ROSTER, apply=True)
