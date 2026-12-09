"""Giovanni Venegas · Verification notes.

I verify both maps from the same presentation data without contacting Confluence. Valid local links appear only when configured.
"""

# I use the rendered route and its actual graph data so a copy or ordering change cannot quietly
# turn the ferry story into step one. I also check that the live links are optional and that the
# five account outcomes remain easy to reach on either map.

import json
import re
from unittest import TestCase

from app import app
import constellation


class ConstellationTests(TestCase):
    def test_stage_loads_local_assets_and_six_story_steps(self):
        # I check that the assets work locally and that the graph follows the six steps I use to tell the ferry story.
        with app.test_client() as client:
            page = client.get("/constellation?view=ferry")
            self.assertEqual(page.status_code, 200)
            self.assertIn("Cascadia Belle Constellation", page.text)
            self.assertIn("North Pier Shipyard", page.text)
            for asset in ("constellation.js", "constellation.css"):
                with client.get("/static/" + asset) as asset_response:
                    self.assertEqual(asset_response.status_code, 200)
        # I inspect the same serialized graph model the browser uses to render the route map.
        graph = json.loads(re.search(r'<script id="model" type="application/json">(.*?)</script>', page.text).group(1))
        self.assertEqual(graph["guide"], ["inspection","desk","evidence","review","acceptance","proof"])
        self.assertIn("/accounts", [a["url"] for a in graph["nodes"]["proof"]["actions"]])
        self.assertIn("the QA inspector read the register", graph["nodes"]["acceptance"]["evidence"])

    def test_live_links_are_configured_and_proof_reuses_the_review_url(self):
        # I provide only three confirmed destinations here. The story and the proof stop must use the same review URL, and an unconfigured stop has no external link.
        demo = "https://test-demo.atlassian.net/wiki/"
        urls = {"review": demo+"review", "shift": demo+"shift", "qa": demo+"qa"}
        graph = constellation.model({"story": urls}, {}, "ferry")
        for node in ("review", "proof"):
            self.assertIn(urls["review"], [a["url"] for a in graph["nodes"][node]["actions"] if a["external"]])
        self.assertIn(urls["qa"], [a["url"] for a in graph["nodes"]["inspection"]["actions"] if a["external"]])
        self.assertFalse(any(a["external"] for a in graph["nodes"]["acceptance"]["actions"]))
        self.assertFalse(any(a["external"] for n in constellation.model({}, {})["nodes"].values() for a in n["actions"]))

    def test_access_view_branches_by_space_and_distinguishes_proof(self):
        # I make the permission boundaries visible in the map: two spaces, their own content, and separate reported and pending evidence.
        with app.test_client() as client, client.get("/constellation?view=access") as page:
            self.assertEqual(page.status_code, 200)
            # I keep the active navigation state and the selected graph in agreement.
            self.assertIn('view=access" aria-current="page"', page.text)
            self.assertIn('Confluence Access Constellation', page.text)
            graph = json.loads(re.search(r'<script id="model" type="application/json">(.*?)</script>', page.text).group(1))
        self.assertEqual(graph["view"], "access")
        self.assertEqual({(a, b) for a, b, *_ in graph["edges"]}, {
            ("site", "roster"), ("site", "collaborative"), ("site", "restricted"), ("collaborative", "shared"),
            ("collaborative", "private"), ("restricted", "register"),
        })
        self.assertIn("Reported live", graph["nodes"]["private"]["evidence"])
        self.assertIn("Dec 9 signed-in page check", graph["nodes"]["register"]["evidence"])

    def test_access_links_use_local_configuration(self):
        # I supply just the review path so the test catches any fabricated register link or accidental fallback to the wrong graph.
        url = "https://test-demo.atlassian.net/wiki/review"
        graph = constellation.model({"story": {"review": url}}, {}, "access")
        self.assertEqual([a["url"] for a in graph["nodes"]["private"]["actions"] if a["external"]], [url])
        self.assertFalse(any(a["external"] for a in graph["nodes"]["register"]["actions"]))
        self.assertEqual(constellation.model({}, {}, "unknown")["view"], "access")

    def test_each_stop_has_presenter_cues_and_an_annotated_code_link(self):
        # I open both maps and make sure every stop has a narrative, a practical detail, and a code link I can open during the presentation.
        with app.test_client() as client:
            for view in ("ferry", "access"):
                html = client.get("/constellation", query_string={"view": view}).text
                self.assertNotIn("What I say", html)
                self.assertIn('id="narrative"', html)
                self.assertNotIn("What I show", html)
                self.assertIn('id="detail"' if view == "access" else 'id="decision-show"', html)
                self.assertIn("Next stop", html)
                graph = constellation.model({}, {}, view)
                for node in graph["nodes"].values():
                    self.assertTrue(all(node[k] for k in ("short", "actor", "artifact", "narrative", "detail")))
                    code = next(link["url"] for link in node["actions"] if link["label"] == "Integration code")
                    self.assertEqual(client.get(code).status_code, 200)

    def test_requirement_map_is_first_and_both_maps_show_five_accounts(self):
        with app.test_client() as client:
            for path in ("/constellation", "/constellation?view=ferry"):
                page = client.get(path)
                self.assertEqual(page.status_code, 200)
                self.assertLess(page.text.index("01 · Confluence requirements"),
                                page.text.index("02 · Ferry workflow"))
                graph = json.loads(re.search(r'<script id="model" type="application/json">(.*?)</script>', page.text).group(1))
                if path == "/constellation":
                    self.assertEqual(graph["view"], "access")
                    self.assertEqual(graph["guide"][:2], ["site", "roster"])
                    self.assertIn("The site administrator (Giovanni) is excluded.", graph["nodes"]["roster"]["explanation"])
                for role, outcome in (("giovanni", "Can edit"), ("morgan", "Read only"),
                                      ("riley", "Access denied"), ("avery", "Access denied"),
                                      ("casey", "Access denied")):
                    check = page.text.split(f'<li data-role="{role}">', 1)[1].split("</li>", 1)[0]
                    self.assertIn(f'href="/proof#{role}"', check)
                    self.assertIn(f"<strong>{outcome}</strong>", check)

    def test_ferry_decision_trail_maps_all_work_and_keeps_pending_checks_honest(self):
        with app.test_client() as client:
            page = client.get("/constellation?view=ferry").text
            requirements = client.get("/constellation").text
        self.assertNotIn('id="ferry-decisions"', requirements)
        self.assertIn('id="ferry-decisions"', page)
        self.assertIn('id="decision-owner"', page)
        graph = json.loads(re.search(r'<script id="model" type="application/json">(.*?)</script>', page).group(1))
        for key in graph["guide"]:
            decision = graph["nodes"][key]["decision"]
            self.assertEqual(set(decision), {"question", "owner", "decision", "show"})
            self.assertTrue(all(decision.values()))
            self.assertIn(f'data-jump-stop="{key}"', page)
        for role, responsibility in constellation.FERRY_RESPONSIBILITIES.items():
            card = page.split(f'<li data-role="{role}">', 1)[1].split("</li>", 1)[0]
            self.assertIn(responsibility, card)
        self.assertIn("The full workspace matrix remains pending", graph["nodes"]["acceptance"]["decision"]["show"])

    def test_case_study_precedes_the_ferry_walkthrough_and_stays_off_requirements(self):
        # I show the same brief before the map and the presenter handoff without changing the required first view.
        with app.test_client() as client:
            for path, next_section in (("/constellation?view=ferry", "stops"), ("/presentation", "handoff")):
                page = client.get(path).text
                start, end = page.index('id="ferry-case-study"'), page.index(f'id="{next_section}"')
                self.assertLess(start, end)
                for title in ("What happened", "Why I chose it", "What improves"):
                    self.assertIn(f"<h3>{title}</h3>", page[start:end])
                self.assertIn("live Confluence sandbox", page[start:end])
            self.assertNotIn('id="ferry-case-study"', client.get("/constellation").text)

    def test_confluence_case_study_links_requirements_to_proof_and_open_checks(self):
        with app.test_client() as client:
            page = client.get("/constellation").text
            ferry = client.get("/constellation?view=ferry").text
        start, end = page.index('id="confluence-case-study"'), page.index('id="stops"')
        case = page[start:end]
        self.assertLess(start, end)
        self.assertNotIn('id="confluence-case-study"', ferry)
        intro, expandable = case.split('<details class="requirements-disclosure" id="requirement-details">', 1)
        self.assertIn("What I built and how I proved it", intro)
        self.assertIn("I started with the assignment", intro)
        self.assertIn("More: requirements and proof", expandable)
        self.assertIn("Less: hide the details", expandable)
        self.assertNotIn('id="req-environment"', intro)
        self.assertIn('id="req-environment"', expandable.split("</details>", 1)[0])
        for key in ("environment", "users", "group", "spaces", "page"):
            self.assertIn(f'id="req-{key}"', case)
        for label in ("Requirement", "What I built", "How I proved it"):
            self.assertEqual(case.count(f"<dt>{label}</dt>"), 5)
        for href in ("/code/verify", "/technical#api-users", "/code/group", "/code/roles", "/code/page", "/proof"):
            self.assertIn(f'href="{href}"', case)
        for boundary in ("returned 401", "full workspace role matrix is still open", "Ask to edit this content?", "not one account total"):
            self.assertIn(boundary, case)
