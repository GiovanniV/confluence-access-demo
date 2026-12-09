"""Giovanni Venegas · Verification notes.

I test what the technical console publishes, especially that unverified resources and arbitrary source paths stay hidden.
"""

# I test the difference between a missing result, a confirmed link, and a live command error. A
# dashboard that guesses a URL or promotes an unverified resource could send the panel to the
# wrong place and make the exercise look more complete than it is.

"""Control panel links, publication receipts, and source-route constraints."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace

from app import app
from confluence import SetupError
import demo_console as dc

SITE = "test-demo.atlassian.net"
ORG = "bd43c124-3012-4631-afba-f0f8492014f3"

class DemoConsoleTests(TestCase):
    def setUp(self):
        # I isolate receipt storage and tenant configuration so the console never sees the real
        # sandbox state.
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.patch = patch.object(dc,"STATE",Path(self.tmp.name)/"state")
        self.patch.start()
        self.addCleanup(self.patch.stop)
        p = patch.object(dc,"tenant",return_value=(SITE,ORG))
        p.start()
        self.addCleanup(p.stop)

    def test_admin_links_and_unverified_resources(self):
        # I allow tenant-level links without claiming a workspace was verified or exposing
        # credentials.
        with app.test_client() as client:
            html = client.get("/technical").get_data(as_text=True)
            self.assertIn(f"https://admin.atlassian.com/o/{ORG}/users",html)
            self.assertIn(f"https://{SITE}/wiki/admin/space-manager",html)
            self.assertNotIn(f"https://{SITE}/wiki/spaces/OXCOLLAB/overview",html)
            self.assertNotIn("ATLASSIAN_API_TOKEN",html)
            resp = client.get("/demo-status")
            self.assertEqual(resp.headers["Cache-Control"],"no-store")
            self.assertEqual(resp.get_json()["page"]["status"],"Not verified yet")

    def test_confirmation_exposes_only_valid_direct_urls(self):
        # I mix verified and missing resources, then reject both a malformed page ID and a receipt
        # from another tenant.
        dc.save(SITE,group={"state":"verified","id":ORG},OXCOLLAB={"state":"verified"},
                OXRESTRICT={"state":"missing"},page={"state":"verified","id":"42"})
        data = app.test_client().get("/demo-status").get_json()
        self.assertIn("/groups/"+ORG,data["group"]["url"])
        self.assertIn("/OXCOLLAB/overview",data["OXCOLLAB"]["url"])
        self.assertNotIn("url",data["OXRESTRICT"])
        self.assertTrue(data["page"]["url"].endswith("/pages/42"))
        self.assertIn("when published",data["page"]["status"])
        # I replace a valid page ID with an external URL to make sure bad receipts cannot publish
        # arbitrary links.
        dc.save(SITE,page={"state":"verified","id":"https://example.org"})
        self.assertNotIn("url",dc.view()["items"]["page"])
        with patch.object(dc,"tenant",return_value=("other.atlassian.net",ORG)):
            self.assertNotIn("url",dc.view()["items"]["OXCOLLAB"])

    def test_source_allowlist(self):
        # I open each curated excerpt and request a private configuration filename to prove this
        # is not a general file viewer.
        client = app.test_client()
        for part in ("verify","group","spaces","page"):
            resp = client.get("/code/"+part)
            self.assertEqual(resp.status_code,200)
            self.assertIn(b"Source file and line",resp.data)
            self.assertNotIn(b"config.local.json",resp.data)
        self.assertEqual(client.get("/code/config.local.json").status_code,404)

    def test_refresh_refuses_wrong_tenant(self):
        # I force tenant verification to fail and check that it leaves no receipt behind.
        class Client:
            config = SimpleNamespace(site=SITE)
            def verify(self):
                # I stop at verification rather than returning results for the wrong tenant.
                raise SetupError("Wrong tenant")
        with self.assertRaises(SetupError):
            dc.refresh(Client(),{})
        self.assertFalse(dc.STATE.exists())
