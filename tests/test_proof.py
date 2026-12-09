from unittest import TestCase
from unittest.mock import patch

from app import app
import demo_console as dc

class ProofTests(TestCase):
    def test_proof_deep_links_without_faking_publication(self):
        response = app.test_client().get("/proof")
        self.assertEqual(response.status_code,200)
        for name in ("morgan","riley","avery"):
            self.assertIn(f'id="{name}"',response.text)
        self.assertIn("No live page link is available yet",response.text)
        self.assertIn("Not an automated test",response.text)

    def test_one_canonical_url_when_recorded(self):
        url="https://test-demo.atlassian.net/wiki/spaces/OXCOLLAB/pages/123"
        with patch.object(dc,"view",return_value={"items":{"page":{"url":url,"status":"Confirmed"}}}):
            html=app.test_client().get("/proof").text
        self.assertIn(f'href="{url}"',html)
        self.assertIn(f'id="page-url">{url}',html)
        self.assertEqual(html.count(f'href="{url}"'),1)

    def test_github_source_is_pinned_and_input_is_validated(self):
        with patch.object(dc,"read_json",return_value={"github_repo":"demo-owner/oxalis-source","github_commit":"a"*40}):
            sample = dc.source("page")
            uri = sample["github"]
            self.assertTrue(uri.startswith("https://github.com/demo-owner/oxalis-source/blob/"+"a"*40+"/workspace_management.py#L"))
        with patch.object(dc,"read_json",return_value={"github_repo":"https://example.org/path","github_commit":"a"*40}):
            self.assertEqual(dc.repository(),{})
        with patch.object(dc,"read_json",return_value={"github_repo":"demo-owner/oxalis-source","github_commit":"main"}):
            self.assertEqual(dc.source("page")["github"],"")
