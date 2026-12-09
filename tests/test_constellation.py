import json
import re
from unittest import TestCase
from unittest.mock import patch

from app import app
import demo_console as dc

class ConstellationTests(TestCase):
    def test_stage_loads_local_assets_and_all_eight_steps(self):
        c = app.test_client()
        page = c.get("/constellation")
        self.assertEqual(page.status_code,200)
        self.assertIn("Access Constellation",page.text)
        for asset in ("constellation.js","constellation.css"):
            with c.get("/static/"+asset) as response:
                self.assertEqual(response.status_code,200)
        self.assertIn("/constellation",c.get("/").text)
        data = json.loads(re.search(r'<script id="model" type="application/json">(.*?)</script>',page.text).group(1))
        graph = data["graph"]
        self.assertEqual(len(graph["guide"]),8)
        self.assertFalse(any(edge[0]=="group" and edge[1] in {"OXCOLLAB","OXRESTRICT"} for edge in graph["edges"]))
        self.assertIn("/proof#riley",[a["url"] for a in graph["nodes"]["proof"]["actions"]])

    def test_external_navigation_and_pending_status_remain_distinct(self):
        nav={"links":{"manager":"https://test-demo.atlassian.net/wiki/admin/space-manager"},
             "items":{"OXCOLLAB":{"status":"Not verified yet"}}}
        with patch.object(dc,"view",return_value=nav):
            page=app.test_client().get("/constellation")
        self.assertIn("Open Confluence Space Manager",page.text)
        self.assertIn("Not verified yet",page.text)
        self.assertNotIn("/wiki/spaces/OXCOLLAB/overview",page.text)
