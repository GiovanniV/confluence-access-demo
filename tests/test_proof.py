"""Giovanni Venegas · Verification notes.

I verify that the comparison page only uses the configured review URL and never manufactures a successful live access result.
"""

# I treat each person as a distinct check even though three people get the same denial. The test
# asserts five visible cards and one canonical review URL. It intentionally does not try to grant
# access or invent a live verification when the sandbox isn't configured.

from unittest import TestCase
from unittest.mock import patch

from app import app
import demo_console as dc

class ProofTests(TestCase):
    def test_proof_deep_links_without_faking_publication(self):
        # I remove the sandbox configuration to prove the walkthrough stays useful without
        # manufacturing a publication or access result.
        with patch.object(dc,"read_json",return_value={}), patch.object(dc,"tenant",return_value=("", "")):
            response = app.test_client().get("/proof")
        self.assertEqual(response.status_code,200)
        for name, badge in (("giovanni", "EDIT"), ("morgan", "READ ONLY"),
                            ("riley", "LOCKED"), ("avery", "LOCKED"), ("casey", "LOCKED")):
            with self.subTest(name=name):
                card = response.text.split(f'<article id="{name}"', 1)[1].split("</article>", 1)[0]
                self.assertIn(f' / {badge}</p>', card)
                self.assertIn(f'href="/accounts/{name}#restricted-review"', card)
        self.assertIn('<details id="presenter-controls" class="demo-disclosure">', response.text)
        self.assertLess(response.text.index('<article id="morgan"'), response.text.index('<article id="giovanni"'))
        self.assertIn("No live page link is available yet",response.text)
        self.assertIn("Not an automated test",response.text)
        self.assertNotIn('type="checkbox"',response.text)
        self.assertEqual(response.headers["Cache-Control"],"no-store")

    def test_one_canonical_url_when_recorded(self):
        # I keep one canonical Confluence URL when changing between five roles so the comparison
        # tests identity, not different content.
        url="https://test-demo.atlassian.net/wiki/spaces/OXCOLLAB/pages/123"
        with patch.object(dc,"read_json",return_value={"pilot_review_path":"/wiki/spaces/OXCOLLAB/pages/123"}), patch.object(dc,"tenant",return_value=("test-demo.atlassian.net", "")):
            html=app.test_client().get("/proof").text
        self.assertIn(f'data-copy-url="{url}"',html)
        for role in ("giovanni","morgan","riley","avery","casey"):
            self.assertIn(f'href="/accounts/{role}#restricted-review"',html)
        self.assertIn(f'href="{url}"',html)
        self.assertIn(f'id="page-url">{url}',html)
        self.assertEqual(html.count(f'href="{url}"'),1)

    def test_github_source_is_pinned_and_input_is_validated(self):
        # I require a repository slug and immutable commit, rejecting both an external URL and a
        # moving branch.
        with patch.object(dc,"read_json",return_value={"github_repo":"demo-owner/oxalis-source","github_commit":"a"*40}):
            sample = dc.source("page")
            uri = sample["github"]
            self.assertTrue(uri.startswith("https://github.com/demo-owner/oxalis-source/blob/"+"a"*40+"/workspace_management.py#L"))
        with patch.object(dc,"read_json",return_value={"github_repo":"https://example.org/path","github_commit":"a"*40}):
            self.assertEqual(dc.repository(),{})
        with patch.object(dc,"read_json",return_value={"github_repo":"demo-owner/oxalis-source","github_commit":"main"}):
            self.assertEqual(dc.source("page")["github"],"")


    def test_login_hints_are_only_in_collapsed_presenter_controls(self):
        fixture = {"presenter_login_emails": {"morgan": "reviewer@example.test"}}
        with patch.object(dc, "read_json", return_value=fixture):
            html = app.test_client().get("/proof").text
        display, controls = html.split('<details id="presenter-controls" class="demo-disclosure">', 1)
        self.assertNotIn("reviewer@example.test", display)
        self.assertIn("reviewer@example.test", controls.split("</details>", 1)[0])

    def test_proof_groups_account_outcomes_and_live_actions_separately(self):
        fixture = {"pilot_acceptance_path": "/wiki/spaces/OXRESTRICT/pages/20",
                   "pilot_shift_path": "/wiki/spaces/OXCOLLAB/pages/21"}
        with patch.object(dc, "read_json", return_value=fixture), patch.object(dc, "tenant", return_value=("test-demo.atlassian.net", "")):
            page = app.test_client().get("/proof").text
        outcomes, actions = page.split('<aside class="proof-actions"', 1)
        self.assertIn('class="proof-layout"', outcomes)
        self.assertIn('id="proof-accounts"', outcomes)
        self.assertIn('id="casey"', outcomes)
        self.assertIn("CR-017 · Commercial review", actions)
        self.assertIn("Acceptance register · Read only", actions)
        self.assertIn("Ask to edit this content?", actions)
        self.assertNotIn("Optional follow-up", page)
