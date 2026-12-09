"""Giovanni Venegas · Verification notes.

I make sure the five workspaces keep their distinct roles while using one identical review link for the comparison.
"""

# I open the five role views as Flask pages and compare their presentation. They should have
# different work and the same review destination; these assertions do not stand in for five
# authenticated Confluence sessions.

from unittest import TestCase
from unittest.mock import patch
from app import app
import demo_console

class FerryRoleWorkspacesTests(TestCase):
    def test_live_role_views_are_distinct_and_share_one_review_url(self):
        # I render all five desks from one fixture. The persona, work queue, and expected access
        # change, but the direct and copied review URLs must stay identical.
        ids={"morgan":"morgan","riley":"riley","casey":"casey","avery":"avery","giovanni":"giovanni"}
        cfg={"presenter_login_emails":{r:f"{r}@example.test" for r in ids},
             "pilot_review_path":"/wiki/spaces/OXCOLLAB/pages/80",
             "pilot_shift_path":"/wiki/spaces/OXCOLLAB/pages/81"}
        expect={"morgan":"Commercial review desk","riley":"Next-shift dispatch desk","casey":"Inspection and evidence desk",
                "avery":"Workspace lead desk","giovanni":"Site steward desk"}
        with patch.object(demo_console,"tenant",return_value=("sandbox.atlassian.net","")),patch.object(demo_console,"read_json",return_value=cfg):
            with app.test_client() as c:
                for role,name in expect.items():
                    with self.subTest(role=role):
                        r=c.get(f"/accounts/{role}")
                        self.assertEqual(r.status_code,200)
                        self.assertIn(name,r.text)
                        self.assertIn(role+"@example.test",r.text)
                        self.assertNotIn("Demo view, not a sign-in",r.text)
                        self.assertNotIn("match the email above",r.text)
                        self.assertIn('href="#role-work"',r.text)
                        self.assertGreaterEqual(r.text.count('class="work-purpose"'),2)
                        self.assertGreaterEqual(r.text.count('class="work-access"'),2)
                        self.assertIn("Welcome, "+role.title(),r.text)
                        review = "https://sandbox.atlassian.net/wiki/spaces/OXCOLLAB/pages/80"
                        verdict = {"morgan": "Read only", "giovanni": "Can edit"}.get(role, "Access denied")
                        self.assertIn(f'href="{review}"',r.text)
                        self.assertIn(f'data-copy-url="{review}"',r.text)
                        self.assertIn(f'Expected for {role.title()}: {verdict}',r.text)
                        self.assertNotIn("$18,400",r.text)
                        # I expose presenter controls only on the site steward's desk.
                        if role == "giovanni":
                            for href in ("/", "/accounts", "/code/read", "/constellation", "/technical"):
                                self.assertIn(f'href="{href}"',r.text)
                        else:
                            for href in ("/accounts", "/code/", "/constellation", "/technical"):
                                self.assertNotIn(f'href="{href}',r.text.replace('href="/static/', 'href="asset:'))
                            self.assertNotIn('href="/"',r.text)
                            self.assertNotIn("WHAT TO SHOW THE PANEL",r.text)
                        self.assertEqual(r.headers["Cache-Control"],"no-store")
                self.assertEqual(c.get("/accounts/unknown").status_code,404)
                roster=c.get("/accounts").text
                for role in ids:
                    with self.subTest(email_link=role):
                        self.assertRegex(roster, rf'<a class="login-link" href="/accounts/{role}"[^>]*>{role}@example\.test</a>')
                self.assertNotIn("@example.test",c.get("/").text)
