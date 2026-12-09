"""Giovanni Venegas · Verification notes.

I test the simulated policy views separately from real Confluence access. A denied persona should not receive the synthetic brief through the page.
"""

# The simulation should tell the same story even with no local tenant settings. I test the policy
# examples and fallback paths, especially that the denied view doesn't contain the restricted
# brief.

import unittest
from app import app
from release_scenario import ARTIFACTS, ROLES, playbook_link, present


class ReleaseScenarioTests(unittest.TestCase):
    def test_access_policy_matrix(self):
        # I test the expected local policy for every persona instead of treating one successful
        # outcome as coverage.
        for role in ROLES:
            with self.subTest(role=role):
                self.assertEqual(present("brief",role)["access"], "View" if role == "morgan" else "Denied")
                self.assertEqual(present("record",role)["access"], "Administer" if role == "giovanni" else "View")
                self.assertEqual(present("playbook",role)["access"], "Administer" if role in ("giovanni","avery") else "Edit")

    def test_role_views_render_and_denial_does_not_render_brief_content(self):
        # I inspect the HTML to verify a denied persona does not receive the actual finding or
        # attachment, even in a labeled simulation.
        with app.test_client() as client:
            for artifact in ARTIFACTS:
                for role in ROLES:
                    with self.subTest(artifact=artifact,role=role):
                        response=client.get(f"/release-scenario/{artifact}?as={role}")
                        self.assertEqual(response.status_code,200)
                        self.assertIn("Local simulation.",response.text)
                        self.assertIn("Simulated access: "+present(artifact,role)["access"],response.text)
                        if artifact == "brief":
                            self.assertEqual("Reviewer-only finding" in response.text,role == "morgan")
                            self.assertEqual("Reviewer attachment" in response.text,role == "morgan")

    def test_optional_live_link_is_limited_to_the_sandbox(self):
        # I allow the optional live handoff on the configured Atlassian host and reject a
        # protocol-relative destination.
        site="example.atlassian.net"
        self.assertEqual(playbook_link({"pilot_playbook_path":"/wiki/spaces/DEMO/pages/123"},site),
                         "https://example.atlassian.net/wiki/spaces/DEMO/pages/123")
        self.assertEqual(playbook_link({"pilot_playbook_path":"//example.net/page"},site),"")
        self.assertEqual(playbook_link({"pilot_playbook_path":"/wiki/spaces/DEMO/pages/123"},"example.net"),"")


    def test_unknown_inputs_do_not_fall_back_to_different_roles(self):
        # I expect unknown artifacts and roles to return a 404 rather than switching to some other
        # persona.
        with app.test_client() as client:
            self.assertEqual(client.get("/release-scenario/nope").status_code,404)
            self.assertEqual(client.get("/release-scenario/brief?as=nope").status_code,404)
