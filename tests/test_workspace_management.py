"""Giovanni Venegas · Verification notes.

I use controlled responses in these local tests to check both permission models and the
publication sequence. For example, I introduce an unexpected reader and verify that the code
stops before publishing the restricted content. These tests make no Atlassian calls.
I verify actual access separately in the live Confluence sandbox using signed-in accounts.
"""

# I test the operations in the order that matters to a customer: confirm the sandbox, check
# grants, stage the page with a verified audience, then publish. Local success means the
# implementation followed the expected sequence; it isn't a signed-in permission result.

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlsplit

from app import app
from confluence import SetupError
from workspace_management import (
    ADMIN, IMAGE, MARKER, PAGE, READ, ROLE, SPACES, V1, V2, WRITE,
    configure_spaces, create_page, read_only_role, role_assignments,
)

ROSTER = {f"user-{i}": f"standard-{i}" for i in range(1,5)}
OWNER = "site-steward"

def page_read(*users):
    # I build a restriction readback with explicit account IDs and an empty group grant.
    return {"results":[{"operation":"read","restrictions":{
        "user":{"results":[{"accountId":u} for u in users]},
        "group":{"results":[]},
    }}]}


class WorkspaceTests(unittest.TestCase):
    def test_dashboard_and_offline_preview(self):
        # I compare the visible roles with the offline CLI and check that page creation requires
        # more than setting the create flag.
        page = app.test_client().get("/technical").get_data(as_text=True)
        for s in ("Workspace Lead","Design Reviewer","Content Author","QA Reviewer",PAGE,"not a live result"):
            self.assertIn(s,page)
        runner = app.test_cli_runner()
        self.assertIn("Preview only", runner.invoke(args=["workspace-management"]).output)
        self.assertNotEqual(runner.invoke(args=["workspace-management","--create-page"]).exit_code,0)

    def test_wrong_tenant_before_rest_requests(self):
        # I fail sandbox verification to prove space changes cannot reach the API on the wrong
        # site.
        class Bad:
            config = SimpleNamespace(admin_account_id=OWNER)
            def verify(self):
                # I reject the site up front rather than relying on a subsequent permission check.
                raise SetupError("Wrong site")
            def _api(self, *args):
                # I treat reaching this method as a failure of the earlier tenant guard.
                self.fail()
        with self.assertRaisesRegex(SetupError,"Wrong site"):
            configure_spaces(Bad(),ROSTER,apply=True)

    def test_legacy_create_and_verify_exact_matrix(self):
        # I exercise both spaces in legacy mode, then rerun the policy and test a conflicting
        # write grant.
        class Tenant:
            config = SimpleNamespace(admin_account_id=OWNER)
            spaces, grants, writes = {}, {}, []
            def verify(self):
                # I stub caller verification so this test isolates the permission assignment logic.
                return True
            def _api(self, path, data=None):
                # I model only the legacy endpoints needed to create private spaces and read or
                # add direct permissions.
                uri = urlsplit(path)
                route = uri.path
                if route.endswith("space-role-mode"):
                    return {"mode":"PRE_ROLES"}
                if route == f"{V2}/spaces":
                    key = uri.query.split("keys=")[1].split("&")[0]
                    return {"results":[self.spaces[key]] if key in self.spaces else []}
                if route == f"{V1}/space/_private":
                    key = data["key"]
                    sid = len(self.spaces)+1
                    record = {"id":sid, "key":key, "name":SPACES[key], "description":{"plain":{"value":MARKER}}}
                    self.spaces[key] = record
                    self.grants[str(sid)] = [(OWNER,*READ),(OWNER,*ADMIN)]
                    return record
                if route.endswith("/permissions"):
                    sid = route.split("/")[-2]
                    return {"results":[{"principal":{"type":"user","id":user},"operation":{"key":op,"targetType":target}} for user,op,target in self.grants[sid]]}
                if route.endswith("/permission"):
                    key = route.split("/")[-2]
                    sid = str(self.spaces[key]["id"])
                    self.grants[sid].append((data["subject"]["identifier"],data["operation"]["key"],data["operation"]["target"]))
                    self.writes.append(data)
                    return {}
                raise AssertionError(path)
        t = Tenant()
        self.assertEqual(configure_spaces(t,ROSTER,apply=True),{"OXCOLLAB":("1",True),"OXRESTRICT":("2",True)})
        self.assertIn((ROSTER["user-1"],*ADMIN),t.grants["1"])
        self.assertIn((ROSTER["user-2"],*WRITE),t.grants["1"])
        self.assertEqual({(u,k,target) for u,k,target in t.grants["2"] if u != OWNER},
                         {(u,*READ) for u in ROSTER.values()})
        # I compare write counts across runs instead of assuming that a successful result is a no-
        # op.
        count = len(t.writes)
        configure_spaces(t,ROSTER,apply=True)
        self.assertEqual(len(t.writes),count)
        t.grants["2"].append((ROSTER["user-2"],*WRITE))
        with self.assertRaisesRegex(SetupError,"extra permission"):
            configure_spaces(t,ROSTER,apply=True)

    def test_role_mode_will_not_inherit_public_or_group_access(self):
        # I seed an everyone/writer role and require a refusal rather than counting only the
        # desired assignments.
        class Tenant:
            def _api(self, path):
                # I return a broad inherited role to prove it cannot be treated as a harmless
                # extra.
                return {"results":[{"principal":{"principalType":"GROUP","principalId":"everyone"},"roleId":"writer"}]}
        with self.assertRaisesRegex(SetupError,"broad role"):
            role_assignments(Tenant(),"21",{OWNER:"admin"},OWNER,True)

    def test_rbac_read_only_role_excludes_comment(self):
        # I separate View from Add comments so a read-only assignment does not accidentally let
        # users change discussion.
        class Tenant:
            def _api(self, path, data=None):
                # I expose both capabilities but inspect the role creation payload for View alone.
                if data is None:
                    return {"results":[{"id":"v","displayName":"View","requiredPermissionIds":[]},
                                       {"id":"c","displayName":"Add comments","requiredPermissionIds":["v"]}]}
                assert data["spacePermissions"] == ["v"], data
                return {"id":"readonly","name":ROLE,"spacePermissions":["v"]}
        self.assertEqual(read_only_role(Tenant(),{"spacePermissions":["v","c"]},[],True),"readonly")

    def test_page_verifies_staged_restriction_before_content_then_leaves_morgan_only(self):
        # I use a disposable ledger and captured API calls to verify staged restrictions, content
        # order, and the final reader list.
        class Tenant:
            config = SimpleNamespace(admin_account_id=OWNER)
            def __init__(self,bad=False):
                # I record requests in order and toggle the unexpected-reader response
                # independently.
                self.bad = bad
                self.calls = []
            def _api(self,path,data=None):
                # I read back the staged permissions separately from the new page response before
                # permitting any write with content.
                if "/restriction?" in path:
                    return page_read(OWNER,"standard-2","standard-3") if self.bad else page_read(OWNER,"standard-2")
                if data is None:
                    return {"results":[]}
                assert data["title"] == PAGE
                return {"id":"77","spaceId":"21","title":PAGE,"version":{"number":1}}
            def _request(self,path,body=None,**kw):
                # I verify the two restriction payloads and the writes between them, including the
                # PNG and incremented page version.
                self.calls.append((path,body,kw))
                if "attachment" in path:
                    assert b"\x89PNG\r\n\x1a\n" in kw["raw"]
                    return {"results":[{"title":IMAGE}]}
                if path.endswith("/pages/77"):
                    assert IMAGE in body["body"]["value"]
                    assert body["version"]["number"] == 2
                    return {"id":"77","version":{"number":2}}
                accounts = body["results"][0]["restrictions"]["user"]["results"]
                if len(self.calls) == 1:
                    assert accounts == [{"accountId":OWNER},{"accountId":"standard-2"}]
                    return page_read(OWNER,"standard-2")
                assert accounts == [{"accountId":"standard-2"}]
                return page_read("standard-2")
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp)/"page"
            t = Tenant()
            self.assertEqual(create_page(t,"21","standard-2",ledger=ledger),"77")
            self.assertEqual([c[0].split("/")[-1] for c in t.calls],["restriction","attachment","77","restriction"])
            self.assertEqual(ledger.read_text().strip(),"77")
            with self.assertRaisesRegex(SetupError,"already started"):
                create_page(t,"21","standard-2",ledger=ledger)
            # I verify the extra reader stops publication before uploading the image or body.
            unexpected = Tenant(bad=True)
            with self.assertRaisesRegex(SetupError,"No review content was written"):
                create_page(unexpected,"21","standard-2",ledger=Path(tmp)/"another")
            self.assertEqual([c[0].split("/")[-1] for c in unexpected.calls],["restriction"])
