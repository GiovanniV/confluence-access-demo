"""Giovanni Venegas · Verification notes.

I exercise the real Flask response to verify home navigation, terminal anchors, and published source links without exposing local configuration.
"""

# During a live demo I need to reach the same explanation from the home page, presentation, and
# technical setup. I check real Flask responses and links so an updated layout cannot hide the
# source or lead to a private file.

from unittest import TestCase
from unittest.mock import patch
from app import app
import demo_console

class InlineCodeTests(TestCase):
    def test_story_links_to_live_source_without_exposing_settings(self):
        # I check inline evidence on the real home route and probe the allowlist with a private
        # path.
        with app.test_client() as client:
            for key, phrase in (("flask","presenter_evidence.snapshot"),("read","body-format=storage"),
                                ("write","observed_version"),("roles","role-assignments"),("page","Staging reader list")):
                with self.subTest(key=key):
                    page=client.get(f"/?code={key}")
                    self.assertEqual(page.status_code,200)
                    self.assertIn('id="implementation"',page.text)
                    self.assertIn(phrase,page.text)
                    self.assertIn("Source file and line",page.text)
                    self.assertEqual(len(demo_console.source(key)["cues"]),3)
            self.assertEqual(client.get("/?code=../../config.local.json").status_code,200)
            self.assertEqual(client.get("/code/config.local.json").status_code,404)

    def test_home_mast_connects_the_code_and_setup_views(self):
        # I begin from the homepage header and make sure every code tab keeps setup and
        # highlighted lines navigable.
        with app.test_client() as client:
            home = client.get("/").text.split('<header class="stage-hero">', 1)[0]
            self.assertIn('href="/code/read">Integration code</a>', home)
            self.assertIn('href="/technical#run">03 · Engineering</a>', home)
            tabs = ("flask", "verify", "rest", "read", "errors", "write", "group", "roles", "page")
            for step in tabs:
                with self.subTest(step=step):
                    page = client.get(f"/code/{step}")
                    self.assertEqual(page.status_code, 200)
                    self.assertIn(f'href="/code/{step}" aria-current="page"', page.text)
                    self.assertIn("Current local source", page.text)
                    sample = demo_console.source(step)
                    self.assertIn(f'value="{sample["file"]}:{sample["start"]}"', page.text)
                    self.assertNotIn("vscode://", page.text)
                    self.assertEqual(page.text.count(" data-jump="), 3)
                    self.assertIn('href="/technical#run">03 · Engineering</a>', page.text)
                    for tab in tabs:
                        self.assertIn(f'href="/code/{tab}"', page.text)
            setup = client.get("/technical").text
            self.assertIn('href="#source">Application source code', setup)
            source = setup.split('id="source"', 1)[1].split('id="start-heading"', 1)[0]
            for tab in tabs:
                self.assertIn(f'href="/code/{tab}"', source)
            self.assertIn('id="run"', setup)

    def test_presenter_controls_and_error_demo_link_to_real_source(self):
        # I keep the same jumps available throughout the presenter walkthrough.
        with app.test_client() as client:
            for path in ("/", "/presentation", "/technical", "/code/read", "/code/errors"):
                with self.subTest(path=path):
                    page = client.get(path)
                    self.assertEqual(page.status_code, 200)
                    for href in ("/code/read", "/technical#run", "/proof"):
                        self.assertIn(f'href="{href}"', page.text)
            for path in ("/", "/presentation", "/technical"):
                page = client.get(path).text
                self.assertIn('id="api-error-handling"', page)
                self.assertNotIn("What happens when Confluence says no?", page)
            errors = client.get("/code/errors").text
            self.assertIn("test_redacted_trace.py", errors)
            self.assertIn("No Confluence calls", errors)
            read = client.get("/code/read").text
            self.assertIn("GET /wiki/api/v2/pages/{pageId}", read)
            errors = client.get("/code/errors").text
            self.assertIn("except HTTPError as exc", errors)
            self.assertIn("Check state before any retry", errors)

    def test_requirements_precede_the_shipyard_extension(self):
        # I keep the required exercise before the ferry extension and flag what still needs live
        # verification.
        with app.test_client() as client:
            page = client.get("/").text
        self.assertLess(page.index('id="requirements"'), page.index('id="run"'))
        self.assertLess(page.index('id="run"'), page.index('id="implementation"'))
        baseline = page.split('id="requirements"', 1)[1].split('id="run"', 1)[0]
        for label in ("ENVIRONMENT SETUP", "USER MANAGEMENT", "GROUP MANAGEMENT", "SPACE CONFIGURATION", "RESTRICTED CONTENT"):
            self.assertIn(label, baseline)
        self.assertIn("not one account total", baseline)
        self.assertIn("The full workspace role matrix still needs verification", baseline)

    def test_source_locations_match_annotated_source(self):
        # I follow links from every presentation entry point without exposing presenter controls
        # on standard-user desks.
        with app.test_client() as client:
            for path, steps in {
                "/": ("verify", "group", "roles", "page", "read"),
                "/technical": ("flask", "verify", "rest", "read", "group", "roles", "page", "write"),
                "/proof": ("page",),
                "/presentation": ("read",),
                "/accounts/giovanni": ("verify",),
                "/constellation?view=ferry": ("read", "write", "roles", "page"),
                "/constellation?view=access": ("verify", "roles", "spaces", "read", "page"),
            }.items():
                for step in steps:
                    self.assertIn(demo_console.source_ref(step)["url"], client.get(path).text)
                    self.assertIn(demo_console.source_ref(step)["label"], client.get(path).text)
            for role in ("avery", "morgan", "casey", "riley"):
                self.assertNotIn("#source-location", client.get("/accounts/" + role).text)
            self.assertIsNone(demo_console.source_ref("../config.local.json"))

    def test_requirements_link_to_the_corresponding_copyable_commands(self):
        # I check the copyable command at the exact anchor from each requirement, not just
        # elsewhere on the page.
        with app.test_client() as client:
            home = client.get("/").text
            setup = client.get("/technical").text
        for anchor, command in {
            "api-environment": "presenter-refresh",
            "api-users": "user-status",
            "api-group": "group-management --live-check",
            "api-spaces": "workspace-management --live-check",
            "api-content": "workspace-management --confirm-site YOUR-SANDBOX.atlassian.net --create-page",
        }.items():
            with self.subTest(anchor=anchor):
                self.assertIn(f'href="/technical#{anchor}"', home)
                body = setup.split(f'id="{anchor}"', 1)[1].split('</details>' if anchor != "api-environment" else '</article>', 1)[0]
                self.assertIn(".venv/bin/python -m flask --app app " + command, body)
                self.assertIn("Copy command", body)
        self.assertIn("revealCommandTarget", setup)

    def test_source_locations_open_pinned_github_when_configured(self):
        # I provide a synthetic commit to exercise GitHub line links, then remove it to prove the
        # local fallback still works.
        with patch.object(demo_console, "repository", return_value={"url": "https://github.com/example/source", "sha": "a" * 40}):
            with app.test_client() as client:
                ref = demo_console.source_ref("page")
                self.assertTrue(ref["external"])
                self.assertEqual(ref["url"], demo_console.source("page")["github"])
                self.assertTrue(ref["url"].startswith("https://github.com/example/source/blob/" + "a" * 40 + "/workspace_management.py#L"))
                self.assertIn(ref["url"], client.get("/").text)
                self.assertIn(ref["url"], client.get("/proof").text)
                sample = demo_console.source("page")
                start = sample["start"]
                for page in (client.get("/code/page").text, client.get("/?code=page").text):
                    self.assertIn(f"workspace_management.py#L{start + 1}", page)
                    self.assertIn(f'aria-label="Line {start + 1} on GitHub"', page)

                self.assertIn(ref["url"], client.get("/constellation?view=access").text)
        with patch.object(demo_console, "repository", return_value={}):
            ref = demo_console.source_ref("page")
            self.assertFalse(ref["external"])
            self.assertEqual(ref["url"], "/code/page#source-location")

    def test_source_file_and_line_has_an_exact_github_link_and_copy_fallback(self):
        # I check the action inside the source card, not the separate GitHub nav link.
        repo = {"url": "https://github.com/example/source", "sha": "b" * 40}
        with patch.object(demo_console, "repository", return_value=repo), app.test_client() as client:
            for path in ("/code/read", "/?code=read"):
                page = client.get(path).text
                card = page.split('id="source-location"', 1)[1].split('role="status"', 1)[0]
                sample = demo_console.source("read")
                self.assertIn(f'href="{sample["github"]}" target="_blank" rel="noopener noreferrer"', card)
                self.assertIn(f'Open {sample["quick_open"]} in GitHub', card)
                self.assertIn('Open in GitHub', card)
                self.assertIn('hidden', card)
                self.assertIn('Copy file and line', card)
        with patch.object(demo_console, "repository", return_value={}), app.test_client() as client:
            card = client.get("/code/read").text.split('id="source-location"', 1)[1].split('role="status"', 1)[0]
            self.assertIn('Copy file and line', card)
            self.assertNotIn('Open in GitHub', card)
            self.assertNotIn('hidden', card)

    def test_every_code_view_closes_with_its_own_engineering_evidence(self):
        from app import CODE_TABS
        names = set()
        with app.test_client() as client:
            for step in (*CODE_TABS, "spaces"):
                with self.subTest(step=step):
                    page = client.get("/code/" + step).text
                    self.assertNotIn("GIOVANNI’S TALK TRACK", page)
                    self.assertIn("Key point:", page)
                    if step == "errors":
                        panel = page.split('id="api-error-handling"', 1)[1]
                        self.assertIn("API FAILURE HANDLING", panel)
                    else:
                        self.assertLess(page.index('class="split"'), page.index('id="engineering-evidence"'))
                        panel = page.split('id="engineering-evidence"', 1)[1]
                        self.assertIn("What I verified", panel)
                        self.assertNotIn("What this does not prove", panel)
                        if step == "verify":
                            self.assertIn("The live tenant and caller checks both returned 200.", panel)
                        with patch.object(demo_console, "repository", return_value={"url": "https://github.com/example/source", "sha": "f" * 40}):
                            pinned = client.get("/code/" + step).text
                            self.assertIn("/blob/" + "f" * 40 + "/tests/", pinned)
                        names.add(panel.split('<h2 id="engineering-evidence-title">', 1)[1].split("</h2>", 1)[0])
        self.assertEqual(len(names), len(CODE_TABS))

    def test_home_has_three_stops_and_legacy_detail_starts_collapsed(self):
        with app.test_client() as client:
            home = client.get("/").text
            main_nav = home.split('aria-label="Three-stop demo"', 1)[1].split("</nav>", 1)[0]
            for label in ("01 · Walkthrough", "02 · Live Proof", "03 · Engineering"):
                self.assertIn(label, main_nav)
            self.assertNotIn("Technical setup", main_nav)
            self.assertIn('href="/constellation">3D Constellation</a>', main_nav)
            self.assertIn('<section id="visual-walkthrough"', home)
            self.assertIn('href="/constellation?view=ferry">Open the ferry workflow map</a>', home)
            self.assertIn('<details id="reference-walkthrough" class="demo-disclosure">', home)
            self.assertNotIn('class="source-demo"', home)
            self.assertIn('class="source-demo"', client.get("/?code=read").text)
