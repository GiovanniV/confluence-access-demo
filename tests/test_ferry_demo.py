"""Giovanni Venegas · Verification notes.

I verify that the ferry links remain inside the configured sandbox and expected space, and that real login labels stay off the general homepage.
"""

# The work queues are useful only if they connect to the right space and keep local identities
# local. These tests show what happens to a mismatched destination and where the optional account
# labels can appear.

from unittest import TestCase
from unittest.mock import patch

from app import app
import demo_console
from ferry_demo import story_links

class FerryDemoTests(TestCase):
    def test_story_links_are_space_and_host_bound(self):
        # I include a valid collaborative path, an off-site URL, and an acceptance page in the
        # wrong space to exercise each rule.
        data={"pilot_review_path":"/wiki/spaces/OXCOLLAB/pages/10",
              "pilot_qa_path":"https://attacker.test/path",
              "pilot_acceptance_path":"/wiki/spaces/OXCOLLAB/pages/13"}
        self.assertEqual(story_links(data,"sandbox.atlassian.net"),
                         {"review":"https://sandbox.atlassian.net/wiki/spaces/OXCOLLAB/pages/10"})
        self.assertEqual(story_links(data,"attacker.test"),{})

    def test_five_visible_emails_only_in_test_deck(self):
        # I use synthetic addresses to confirm login hints appear only in the account deck rather
        # than on the homepage.
        addresses={r:r+"@example.test" for r in ("morgan","riley","casey","avery","giovanni")}
        cfg={"presenter_login_emails":addresses,"pilot_review_path":"/wiki/spaces/OXCOLLAB/pages/10"}
        with patch.object(demo_console,"tenant",return_value=("sandbox.atlassian.net","")),patch.object(demo_console,"read_json",return_value=cfg):
            with app.test_client() as client:
                home=client.get("/")
                deck=client.get("/accounts")
        self.assertIn("Confluence access for the Cascadia Belle refit",home.text)
        self.assertNotIn("morgan@example.test",home.text)
        for role,email in addresses.items():
            self.assertIn(f'id="{role}"',deck.text)
            self.assertIn(email,deck.text)
        self.assertEqual(deck.headers["Cache-Control"],"no-store")
        self.assertIn("Flask does not sign you in",deck.text)
