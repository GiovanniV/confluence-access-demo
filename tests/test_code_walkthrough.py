"""Giovanni Venegas · Verification notes.

I verify that every note highlights real source, and that caller identity is never presented as proof of administrator authority.
"""

# These tests protect the part I use on screen: clicking a note should point me to code that
# really implements it. A correct paragraph beside the wrong line would make it hard for a
# reviewer to verify my explanation.

from unittest import TestCase

from app import app
from demo_console import source

class WalkthroughTests(TestCase):
    def test_every_note_links_to_real_highlighted_source(self):
        # I walk each step through Flask and check that every talk-track cue lands on the actual numbered source it describes.
        c = app.test_client()
        for step in ('verify','rest','group','spaces','page'):
            with self.subTest(step=step):
                sample = source(step)
                self.assertEqual(len(sample['cues']),3)
                page = c.get('/code/'+step)
                self.assertEqual(page.status_code,200)
                self.assertIn('GIOVANNI’S TALK TRACK',page.text)
                # I check the link target and the rendered highlight so a valid anchor cannot point at the wrong explanation.
                for cue in sample['cues']:
                    first,last = cue['first'],cue['last']
                    self.assertIn(f'href="#L{first}"',page.text)
                    self.assertIn(f'id="L{first}"',page.text)
                    self.assertTrue(all(line['cue']==cue['key'] for line in sample['code'] if first<=line['number']<=last))
                    if not (step=='verify' and cue['key']=='03'):
                        self.assertGreater(last,first)
    def test_verify_keeps_authorization_separate(self):
        # I keep authenticated identity separate from permission to administer, and I make sure the REST walkthrough does not offer arbitrary file paths.
        self.assertIn('does not prove what they can administer',app.test_client().get('/code/verify').text)
        self.assertNotIn('/code/../../',app.test_client().get('/code/rest').text)
