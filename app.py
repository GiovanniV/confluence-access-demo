"""Local presentation and command surface for the Oxalis sandbox.

I use Flask for the walkthrough and command entry points. Confluence owns
authentication and permissions; changing the selected persona never changes a
user's Confluence session. The original scaffold was generated with ChatGPT."""

# I start at the Flask route or CLI command, then follow the work into the appropriate client
# module. A page load can show a plan or open a link. Only a deliberate command (with the
# safeguards shown next to it) can change Atlassian. That is why I can step through the web demo
# without altering the audience’s evidence.
import os
from dataclasses import replace

import click
from flask import Flask, abort, jsonify, render_template, request

import demo_console
import constellation
import release_scenario
import presenter_evidence
import ferry_demo

from group_management import GROUP, reconcile, roster
from workspace_management import PEOPLE, PAGE, SPACES, configure_spaces, create_page
from confluence import Config, Confluence, LABELS, SetupError

TITLE = "Oxalis Senior Technical Specialist take-home exercise"


# I give the screen-share routes a fixed source allowlist. A browser query selects a topic, never a filesystem path.
CODE_TABS = {
    "flask": "Flask route", "verify": "Verify caller", "rest": "REST client",
    "read": "Read Confluence", "errors": "Error handling", "write": "Write & verify", "group": "Groups",
    "roles": "Workspace roles", "page": "Restrict a page",
}


# I organize the technical page from the Flask entry point through the write-and-readback example.
# Each entry points at an annotated example rather than duplicating its implementation.
TECHNICAL_SOURCE = (
    ("flask", "Flask presentation", "Routes the walkthrough and serves the shared readback without exposing private content."),
    ("verify", "Sandbox and caller", "Confirms the dedicated Atlassian tenant and the expected identity before an authenticated operation."),
    ("rest", "Confluence REST client", "Builds requests, limits responses, and reports errors without printing secrets."),
    ("read", "Read the shared control desk", "Reads the approved Confluence page and extracts the shared fields into a dated local snapshot."),
    ("errors", "API error handling", "Explains rejected responses, redacted diagnostics, and verification before retrying a write."),
    ("group", "Group membership", "Checks the four-person roster and keeps the site administrator outside it."),
    ("roles", "Workspace roles", "Compares intended and actual space assignments before applying any missing grants."),
    ("page", "Restricted review and attachment", "Stages the reader list, attaches the diagram, publishes the page, and checks the result."),
    ("write", "Versioned inspector handoff", "Checks the event ID, writes the next version, and reads it back. The demo uses the offline preview unless live writeback is separately rehearsed."),
)
# I separate whole-file references from the annotated integration functions.
# These project-relative paths are public artifacts, not the local JSON, token, or sandbox receipts.
SUPPORTING_SOURCE = (
    ("Role work queues", "ferry_demo.py"),
    ("Work queue layout", "templates/ferry_role.html"),
    ("Constellation model", "constellation.py"),
    ("Constellation interaction", "static/constellation.js"),
    ("Live comparison view", "templates/proof.html"),
    ("Flask home template", "templates/ferry_stage.html"),
    ("Technical command template", "templates/index.html"),
    ("Control desk scenario", "docs/ferry-refit/01-control-desk.md"),
    ("Control desk presentation template", "templates/presentation.html"),
    ("Control desk REST integration", "presenter_evidence.py"),
    ("Presentation theme", "static/oxalis-theme.css"),
    ("Source evidence template", "templates/code.html"),
    ("Constellation template", "templates/constellation.html"),
    ("Constellation styling", "static/constellation.css"),
    ("Ferry-stage controls", "static/ferry-stage.js"),
    ("Walkthrough annotations", "code_walkthrough.py"),
    ("Configuration example", "config.example.json"),
    ("Configuration guide", "docs/configuration.md"),
    ("Python dependencies", "requirements.txt"),
    ("Offline terminal error rehearsal", "error_rehearsal.py"),
    ("API failure regression tests", "tests/test_redacted_trace.py"),
    ("Integration tests", "tests/"),
)


# I register routes and CLI commands together so the browser walkthrough and the sandbox tooling can be tested independently.
def create_app():
    # What this does: I register the presenter views and explicit terminal commands on the same Flask
    # app.
    # Why I chose it: That keeps the links and walkthrough together while separating a browser GET
    # from anything that might write to the sandbox.
    app = Flask(__name__)

    # ── Presenter routes: page navigation without tenant credentials ──────────
    # I keep the publisher-owned repository links reusable across the templates.
    # The optional brand image is not required for a fresh checkout.
    @app.context_processor
    def optional_local_brand():
        # What this does: I determine whether the local brand mark is available to the presenter.
        # Why I chose it: The public checkout still runs without the local artwork. Branding should
        # never be a dependency of the exercise.
        return {
            "has_local_logo": (demo_console.ROOT / "static" / "oxalis-logo.svg").is_file(),
            "source_ref": demo_console.source_ref,
        }

    # I resolve live page links from local configuration and the validated tenant, not from URL parameters.
    # The browser only receives the selected destinations and retains its own Confluence identity.
    def story_context():
        # What this does: I pair local settings with the validated Confluence destinations for the
        # ferry case.
        # Why I chose it: Callers reuse the same approved links rather than guessing a page address
        # from a title or accepting one from a visitor.
        local = demo_console.read_json(demo_console.ROOT / "config.local.json")
        site = demo_console.tenant()[0]
        return local, ferry_demo.story_links(local, site)

    # The homepage is my run of show: original requirements first, then the shipyard case and matching source.
    @app.get("/")
    def index():
        # What this does: I render the exercise first, the ferry case second, and the selected source
        # excerpt third.
        # Why I chose it: A panel can score the requested work before seeing the extension. The
        # source selector uses known topics so it cannot become an arbitrary file reader.
        _, live = story_context()
        selected = request.args.get("code", "read")
        # I fall back to the shared readback instead of accepting arbitrary source-selection values.
        if selected not in CODE_TABS:
            selected = "read"
        # I keep administration links separate from the story links so the original
        # exercise and the follow-on shipyard example are easy to tell apart.
        admin_links = demo_console.view()["links"]
        return render_template("ferry_stage.html", live=live, admin_links=admin_links,
                               code_tabs=CODE_TABS, sample=demo_console.source(selected),
                               source_requested="code" in request.args)

    # This is my presenter roster for selecting separate profiles, not a login screen.
    # I prevent the browser from storing the response because it can contain local account addresses.
    @app.get("/accounts")
    def accounts():
        # What this does: I render the five test personas and their configured local sign-in labels.
        # Why I chose it: These details help me choose the right browser profile. They do not sign
        # anyone in, and I keep this view out of the browser cache.
        local, live = story_context()
        # I build the roster from locally configured accounts and leave the GitHub
        # source independent of whichever sandbox identities are in use.
        response = app.make_response(render_template("ferry_accounts.html", live=live,
            roles=ferry_demo.role_cards(local), sources=ferry_demo.SOURCES))
        response.headers["Cache-Control"] = "no-store"
        return response

    # I give each persona its own work queue; no role here grants rights in the Atlassian tenant.
    @app.get("/accounts/<role>")
    def role_workspace(role):
        # I reject an unknown persona instead of manufacturing a workspace or inferring access.
        # What this does: I render one person’s work queue and the common CR-017 proof link.
        # Why I chose it: The points of comparison are what that person can do in Confluence and what
        # they cannot see. Choosing a role here is not an authentication step.
        if role not in ferry_demo.WORKSPACES:
            abort(404)
        local, live = story_context()
        card = next(row for row in ferry_demo.role_cards(local) if row["id"] == role)
        # The links below add useful navigation around the published artifacts without fetching their bodies.
        site, org = demo_console.tenant()
        # I derive the space overview from the configured desk; it is a navigation shortcut.
        if live.get("desk"):
            live["collaborative_space"] = live["desk"].rsplit("/pages/", 1)[0]+"/overview"
        admin_url = demo_console.links(site, org).get("users")
        if admin_url:
            live["admin"] = admin_url
        workspace = ferry_demo.WORKSPACES[role]
        # I reserve the full walkthrough for the presenter layout. This URL does not authenticate anyone.
        is_presenter = role == "giovanni"
        # I show only a persona’s relevant work links for clarity. This filtering is presentation, not access control.
        # Every persona receives the identical commercial review URL for the signed-in comparison.
        allowed = {key for _, key, _, _, _ in workspace["tasks"]}
        workspace_live = live if is_presenter else {key: url for key, url in live.items() if key in allowed}
        response = app.make_response(render_template("ferry_role.html", role=card,
            workspace=workspace, live=workspace_live, is_presenter=is_presenter,
            review_url=live.get("review"), review_access=ferry_demo.REVIEW_ACCESS[role]))
        response.headers["Cache-Control"] = "no-store"
        return response

    # I collect prerequisites, commands, expected access, receipts, and source links without invoking a live API on page load.
    @app.get("/technical")
    def technical_console():
        # I resolve the source filename alongside its annotated example so I can move
        # from a setup claim to the code that implements it during the walkthrough.
        # What this does: I assemble the command sequence, source index, and verification receipts.
        # Why I chose it: I want the audience to see exactly what each command would prove before I
        # run one. Loading the page itself is not a live API check.
        source_sections = [(step, name, purpose, demo_console.SOURCE[step][0])
                           for step, name, purpose in TECHNICAL_SOURCE]
        return render_template(
            "index.html", title=TITLE, labels=LABELS, group=GROUP, people=PEOPLE,
            page=PAGE, nav=demo_console.view(), site=demo_console.tenant()[0],
            repo=demo_console.repository(), source_sections=source_sections,
            supporting_source=SUPPORTING_SOURCE,
        )

    # I render a sanitized snapshot only after the readback command saves it.
    # The private review remains an outbound link that Confluence evaluates for the signed-in browser.
    @app.get("/presentation")
    def presenter():
        # What this does: I show the safe shared snapshot and separate links to the original
        # Confluence pages.
        # Why I chose it: I can explain where the excerpt came from without pulling private review
        # content into Flask or passing an old capture off as a fresh read.
        local = demo_console.read_json(demo_console.ROOT / "config.local.json")
        site = demo_console.tenant()[0]
        # The desk, inspection, and shift links go to Confluence; the evidence
        # passed to the template is only the shared desk’s bounded local excerpt.
        response = app.make_response(render_template("presentation.html",
            desk=release_scenario.playbook_link(local, site),
            review=release_scenario.review_link(local, site),
            inspector_page=release_scenario.playbook_link({"pilot_playbook_path":local.get("pilot_qa_path")}, site),
            shift_page=release_scenario.playbook_link({"pilot_playbook_path":local.get("pilot_shift_path")}, site),
            evidence=presenter_evidence.snapshot(local, site)))
        response.headers["Cache-Control"] = "no-store"
        return response

    # ── Shared control desk: a deliberate write and a separate readback ───────
    # I keep the inspector workflow on the CLI so visiting a page can never write to Confluence.
    # Preview is the default; a live run needs the exact site and Casey’s own credential.
    @app.cli.command("inspector-handoff")
    @click.option("--event-id", required=True, help="Fictional inspection event, e.g. QA-029-01.")
    @click.option("--note", required=True, help="Single synthetic update. Never use client data.")
    @click.option("--confirm-site", default="", help="Exact sandbox hostname; omit for an offline preview.")
    def inspector_handoff(event_id, note, confirm_site):
        # What this does: I preview one inspection event unless a live run is deliberately confirmed
        # for the configured sandbox.
        # Why I chose it: The inspector should demonstrate their own access, so the live path uses
        # Casey's identity rather than falling back to the administrator.
        """Version and verify an update to the shared desk as Casey, never as admin."""
        try:
            # No hostname means rehearsal: no token, account lookup, or network call.
            if not confirm_site:
                click.echo(f"Offline preview only · {event_id} · Casey · Shared control desk: {note}")
                return
            config = Config.load()
            config.require_standard_users()
            if confirm_site != config.site:
                raise SetupError("Confirmation must match the dedicated site hostname.")
            accounts = roster(config.admin_account_id)
            # I bind the expected caller to the configured inspector, so the admin identity cannot stand in for this proof.
            casey = replace(config, admin_account_id=accounts["user-4"], admin_email=config.standard_emails[3])
            # I prompt for this identity’s token in the terminal rather than reusing
            # an administrator token from the environment or passing a token through Flask.
            token = click.prompt("Casey’s scoped Confluence API token", hide_input=True)
            local = demo_console.read_json(demo_console.ROOT / "config.local.json")
            # The live update is not announced until its event and version are read back.
            version = presenter_evidence.write_inspector_event(Confluence(casey, token), local, event_id, note)
            click.echo(f"Verified {event_id} on the live shared desk, version {version}.")
        except SetupError as exc:
            raise click.ClickException(str(exc))

    # I fetch only approved shared excerpts. Refreshing the slide afterward reads the local snapshot, not a new API response.
    @app.cli.command("presenter-refresh")
    def presenter_refresh():
        # What this does: I verify the configured caller and refresh the local copy of the approved
        # shared desk.
        # Why I chose it: This is the live GET I can show in the terminal without changing the
        # tenant.
        """Read and cache three safe excerpts from the approved shared demo page."""
        try:
            config = Config.load()
            local = demo_console.read_json(demo_console.ROOT / "config.local.json")
            token = os.environ.get("ATLASSIAN_API_TOKEN") or click.prompt("Atlassian test-site API token", hide_input=True)
            # This reads the published desk; only the local snapshot is updated.
            data = presenter_evidence.refresh(Confluence(config, token), local)
            click.echo(f"Imported shared Confluence desk version {data['version']}. No Atlassian changes made.")
        except (SetupError, OSError) as exc:
            raise click.ClickException(str(exc) if isinstance(exc, SetupError) else "Could not save the local readback.")

    # ── Scenario navigation and source evidence ──────────────────────────────
    # This is a fictional dry run. I allowlist both artifact and role so the query cannot expand the data surface.
    @app.get("/release-scenario")
    @app.get("/release-scenario/<artifact>")
    def release_walkthrough(artifact="ticket"):
        # What this does: I open a selected part of the fictional refit walkthrough in its local
        # presentation view.
        # Why I chose it: This is a safe place to explain workflow and intended access before I show
        # what the real browser session can do.
        role = request.args.get("as", "riley")
        if artifact not in release_scenario.ARTIFACTS or role not in release_scenario.ROLES:
            abort(404)
        # I show synthetic artifact data separately from its real playbook link.
        return render_template("release_scenario.html", docs=release_scenario.ARTIFACTS,
                               roles=release_scenario.ROLES, artifact=artifact, role=role,
                               view=release_scenario.present(artifact, role),
                               live_playbook=release_scenario.playbook_link(
                                   demo_console.read_json(demo_console.ROOT / "config.local.json"),
                                   demo_console.tenant()[0]))

    # I keep the alternative industries synthetic to show that the same access design can support different workflows.
    @app.get("/clients")
    @app.get("/clients/<slug>")
    def client_simulation(slug="insurance"):
        # What this does: I choose an optional industry example and its presentation context.
        # Why I chose it: I keep these examples outside the required ferry walkthrough so they
        # demonstrate transferability without implying a live client or tenant.
        scenarios = {
            "insurance": ("Harbor Mutual", "Fictional insurer", "Keep underwriting evidence in the review team",
                          "An underwriter needs to validate a synthetic exception without exposing the review brief to the broader authoring team.",
                          "Intake checklist", "Underwriter review", "Decision record"),
            "public-sector": ("Civic Services Lab", "Fictional public agency", "Separate program authorship from release review",
                              "A modernization team collaborates on a release plan, while one reviewer validates a synthetic readiness brief.",
                              "Program intake", "Readiness review", "Release approval"),
        }
        personas = {
            "morgan": ("Designated reviewer (Morgan)", "Expected: brief and embedded image visible",
                       "The designated reviewer can edit in Collaborative Workspace and is the only intended reader of the review brief."),
            "riley": ("Content author (Riley)", "Expected: brief unavailable",
                      "The content author can edit in Collaborative Workspace but is not on the brief’s reader list."),
            "avery": ("Space administrator (Avery)", "Expected: space settings available",
                      "The space administrator manages Collaborative Workspace but is not directly on the brief’s reader list."),
        }
        # I validate the narrative switch before selecting a view. It does not change the signed-in Confluence account.
        persona = request.args.get("as", "morgan")
        if slug not in scenarios or persona not in personas:
            abort(404)
        return render_template("clients.html", scenarios=scenarios, slug=slug, scenario=scenarios[slug],
                               personas=personas, persona=persona)

    # I serve bounded, timestamped local receipts here. This polling endpoint does not make a Confluence request.
    @app.get("/demo-status")
    def demo_status():
        # What this does: I return the current local verification receipts as JSON.
        # Why I chose it: The technical page may poll this route. I keep that local so repeated
        # browser refreshes do not create repeated Atlassian requests.
        response = jsonify(demo_console.view()["items"])
        response.headers["Cache-Control"] = "no-store"
        return response

    # I merge public map definitions with locally validated destinations for the currently selected view.
    @app.get("/constellation")
    def constellation_page():
        # What this does: I choose the requirements map by default or the ferry map when requested,
        # then attach the approved links.
        # Why I chose it: The first view answers what I configured; the second answers why a customer
        # would want it. Neither view receives the private sign-in labels.
        nav = demo_console.view()
        _, nav["story"] = story_context()
        # I use the same model for story and integration paths so both diagrams
        # can take the audience to the same source and Confluence evidence.
        repo = demo_console.repository()
        graph = constellation.model(
            nav, repo, request.args.get("view", "access"), source_ref=demo_console.source_ref,
        )
        # I show persona names and outcomes only; local sign-in addresses stay off the map.
        personas = {card["id"]: card for card in ferry_demo.role_cards({})}
        account_checks = [(personas[key], ferry_demo.REVIEW_ACCESS[key])
                          for key in ("giovanni", "morgan", "riley", "avery", "casey")]
        return render_template("constellation.html", graph=graph, account_checks=account_checks,
                               responsibilities=constellation.FERRY_RESPONSIBILITIES,
                               repo=repo, admin_links=nav["links"])

    # I compare author edit, named reader, and denied contributor using one URL in separate Confluence sessions.
    # The labels are expectations and observed narrative, not new results obtained by rendering this route.
    @app.get("/proof")
    def proof():
        # What this does: I show five named checks against one configured commercial review.
        # Why I chose it: Three people being denied is still three individual tests. I can also show
        # author Edit honestly without implying that Morgan was the only account of any kind with
        # access.
        local, live = story_context()
        accounts = {role["id"]: role for role in ferry_demo.role_cards(local)}
        # I list all five identities explicitly. Three accounts share a denied outcome,
        # which is separate from their access elsewhere in Confluence.
        sequence = (
            ("morgan", "01", "READ ONLY", "Show the proposal and embedded diagram. Confirm there’s no Edit control."),
            ("riley", "02", "LOCKED", "Open the identical URL. Show the lock screen, then return to the shared shift brief."),
            ("giovanni", "03", "EDIT", "Open the review and point to the Edit control retained by the author."),
            ("avery", "04", "LOCKED", "Show the lock screen. Workspace administration is separate from direct access to this review."),
            ("casey", "05", "LOCKED", "Show the lock screen. Contributing inspection evidence does not open the commercial proposal."),
        )
        response = app.make_response(render_template("proof.html", live=live, accounts=accounts, sequence=sequence))
        response.headers["Cache-Control"] = "no-store"
        return response

    # I expose only explicitly selected project functions; a request cannot ask for arbitrary files.
    @app.get("/code/<step>")
    def code_step(step):
        # Only a known excerpt key resolves to a filename and source link.
        # What this does: I resolve a named example into an annotated source excerpt.
        # Why I chose it: Reviewers can jump straight to code without giving a URL the ability to
        # read arbitrary checkout files.
        sample = demo_console.source(step)
        if not sample:
            abort(404)
        return render_template("code.html", sample=sample, code_tabs=CODE_TABS)

    # ── Terminal walkthrough: evidence, identity, groups, spaces, and page ────
    # I keep the live REST client and the scripted offline examples on separate commands.
    @app.cli.command("error-demo")
    def error_demo():
        """Rehearse a 401 and uncertain write offline; never contact Atlassian."""
        # I keep the fixture transport out of live operations and require no local credentials.
        from error_rehearsal import rehearse

        try:
            rehearse(click.echo)
        except SetupError as exc:
            raise click.ClickException(str(exc)) from None

    # I collect current REST evidence as a separate CLI operation and save a local receipt rather than modifying Atlassian.
    @app.cli.command("demo-refresh")
    def demo_refresh():
        # What this does: I collect fresh REST evidence into the local demo status receipt.
        # Why I chose it: This is an explicit terminal operation. I don't let an older result or an
        # unrelated endpoint stand in for a successful current check.
        """Read live Confluence evidence and update the local control panel."""
        try:
            config = Config.load()
            mapping = roster(config.admin_account_id)
            token = os.environ.get("ATLASSIAN_API_TOKEN") or click.prompt("Atlassian test-site API token", hide_input=True)
            result = demo_console.refresh(Confluence(config, token), mapping)
            # I print per-check states so a partial readback is not mistaken for a pass.
            for name, row in result.items():
                click.echo(f"{name}: {row['state']}")
            click.echo("Updated the dashboard with this readback. No Atlassian changes made.")
        except (SetupError, OSError) as exc:
            raise click.ClickException("Could not save the local dashboard readback." if isinstance(exc,OSError) else str(exc))

    # I check the host and credential identity first. I verify the caller’s administrative role separately.
    @app.cli.command("verify-site")
    def verify_site():
        # What this does: I confirm the tenant and the account behind the supplied token.
        # Why I chose it: I run this first when troubleshooting, then separately check what that
        # identity is allowed to do.
        try:
            config = Config.load()
            token = os.environ.get("ATLASSIAN_API_TOKEN") or click.prompt("Atlassian test-site API token", hide_input=True)
            result = Confluence(config, token).verify()
            # I stop at identity here: a successful API request says nothing by itself
            # about group, space, or page permissions.
            click.echo(f"Verified {result['site']} and the expected account identity.")
            click.echo("Confirm administrator privileges in Atlassian Admin separately.")
        except SetupError as exc:
            raise click.ClickException(str(exc))

    # I print the project slot labels with their status, not the local account addresses.
    # A site-access response alone does not prove that someone accepted an invitation.
    @app.cli.command("user-status")
    def user_status():
        # What this does: I request the configured users’ site-access status after preflight.
        # Why I chose it: I use this to separate onboarding and accepted invitations from actual
        # group membership or space permissions.
        try:
            client = _client(prompt=True)
            client.verify()
            client.config.require_standard_users()
            emails = (client.config.admin_email, *client.config.standard_emails)
            # The email addresses are needed for lookup, but I show stable exercise
            # slot labels to keep the terminal evidence usable on a shared screen.
            states = client.status(emails)
            for label, email in zip(LABELS, emails):
                click.echo(f"{label}: {states[email]}")
            click.echo("Site access is not proof of account activation or privilege level.")
        except SetupError as exc:
            raise click.ClickException(str(exc))

    # I accept only the four standard slots. A preview does not send an invitation, and an applied run requires explicit hostname confirmation.
    @app.cli.command("invite-user")
    @click.argument("slot", type=click.IntRange(1, 4))
    @click.option("--confirm-site", default="", help="Type the exact dedicated site hostname to send.")
    def invite_user(slot, confirm_site):
        # What this does: I apply the invitation flow for one standard account after the site
        # confirmation.
        # Why I chose it: One explicit recipient keeps it easy to review who will be contacted and
        # prevents treating an admin slot as a test invite.
        try:
            if not confirm_site:
                click.echo(f"Preview: invite user-{slot} only. No request sent.")
                return
            config = Config.load()
            if confirm_site != config.site:
                raise SetupError("Confirmation must match the exact dedicated site hostname.")
            # The slot has already been range-checked by Click; any invitation
            # applies only to that configured standard account on this test site.
            click.echo(_client(config).invite(slot))
        except SetupError as exc:
            raise click.ClickException(str(exc))

    # I separate a no-network plan, an API read, and a sandbox-only apply so a rehearsal cannot silently mutate membership.
    @app.cli.command("group-management")
    @click.option("--live-check", is_flag=True, help="Read actual membership without changes.")
    @click.option("--confirm-site", default="", help="Exact test-site hostname; enables writes.")
    @click.option("--trace", is_flag=True, help="Report sanitized request metadata; requires --live-check.")
    def group_management(live_check, confirm_site, trace):
        # What this does: I show the proposed roster by default and separate the read-only check from
        # a confirmed apply.
        # Why I chose it: I can explain the plan without a token. If I ask Confluence to change
        # membership, I know which tenant and how many people the command is meant to touch.
        try:
            # I restrict tracing to read-only use because it is diagnostic, not an additional write mode.
            if trace and (not live_check or confirm_site):
                raise SetupError("--trace is available only with --live-check, without --confirm-site.")
            if live_check and confirm_site:
                raise SetupError("Choose either live check or apply, never both.")
            # My offline plan names the intended roster without asserting it already exists.
            if not live_check and not confirm_site:
                click.echo(f"OFFLINE PLAN · {GROUP} (North Pier Refit Team)")
                click.echo("  Include: Avery, Morgan, Riley, Casey")
                click.echo("  Exclude: Giovanni (site administrator)")
                click.echo("No API calls. This is not a live membership check.")
                return
            config = Config.load()
            if confirm_site and confirm_site != config.site:
                raise SetupError("Confirmation must match the exact dedicated site hostname.")
            mapping = roster(config.admin_account_id)
            token = os.environ.get("ATLASSIAN_API_TOKEN") or click.prompt("Atlassian test-site API token", hide_input=True)
            # The trace callback receives sanitized request metadata, not credentials or request bodies.
            client = Confluence(config, token, trace=click.echo) if trace else Confluence(config, token)
            # Reconciliation receives write permission only after exact host confirmation.
            click.echo(reconcile(client, mapping, apply=bool(confirm_site)))
            if trace:
                return  # No duplicate calls or local receipt changes in diagnostic mode.
            # If the local receipt fails, I tell the audience where to check the actual tenant.
            try:
                demo_console.save(config.site, group=demo_console.group_readback(client,mapping))
            except (SetupError, OSError):
                click.echo("Dashboard receipt not updated. Check the group directly in Atlassian Admin.")
        except SetupError as exc:
            raise click.ClickException(str(exc))

    # I use one routine for the two space matrices. Publishing the synthetic page is an additional opt-in, not a side effect of checking permissions.
    @app.cli.command("workspace-management")
    @click.option("--live-check", is_flag=True, help="Read current space permissions without changes.")
    @click.option("--confirm-site", default="", help="Exact dedicated site hostname; enables writes.")
    @click.option("--create-page", "with_page", is_flag=True, help="Also publish the synthetic single-reader page.")
    @click.option("--trace", is_flag=True, help="Report sanitized endpoint status; requires --live-check.")
    def workspace_management(live_check, confirm_site, with_page, trace):
        # What this does: I separate the workspace preview, live check, and confirmed provisioning
        # options.
        # Why I chose it: Creation and verification are different operations. I reserve write and
        # page-provisioning options for intentional runs against the dedicated sandbox.
        try:
            if trace and (not live_check or confirm_site or with_page):
                raise SetupError("--trace is available only with --live-check, without --confirm-site or --create-page.")
            if (live_check and confirm_site) or (with_page and not confirm_site):
                raise SetupError("Use --live-check alone, or --confirm-site with optional --create-page.")
            # The preview lets me discuss space roles and page visibility without a live token.
            if not live_check and not confirm_site:
                for label, name, persona, collab, restricted, page in PEOPLE:
                    click.echo(f"{label}: {name}, {persona} | {collab} | {restricted} | {page}")
                click.echo("Preview only. No API calls.")
                return
            config = Config.load()
            if confirm_site and confirm_site != config.site:
                raise SetupError("Confirmation must match the exact dedicated site hostname.")
            mapping = roster(config.admin_account_id)
            token = os.environ.get("ATLASSIAN_API_TOKEN") or click.prompt("Atlassian test-site API token", hide_input=True)
            client = Confluence(config, token, trace=click.echo) if trace else Confluence(config, token)
            # Apply and read-only use the same matrix so I can compare plan and observed state.
            results = configure_spaces(client, mapping, apply=bool(confirm_site))
            # A diagnostic trace observes the requests without replacing the last presenter receipt.
            if not trace:
                try:
                    demo_console.save(config.site, **{key:{"state":"verified" if ok else "present" if sid else "missing"} for key,(sid,ok) in results.items()})
                except OSError:
                    click.echo("Dashboard receipt not updated. Use Confluence Space Manager.")
            for key, (sid, verified) in results.items():
                state = "verified assignments" if verified else "assignments not verified" if sid else "not found"
                click.echo(f"{SPACES[key]} ({key}): {state}")
            # I stop before creating the page unless both space matrices are confirmed, then still compare actual sessions after publish.
            if confirm_site and not all(ok for _, ok in results.values()):
                raise SetupError("Do not create content until both space matrices match.")
            if with_page:
                # I publish only into Collaborative Workspace and target the named reviewer.
                page_id = create_page(client, results["OXCOLLAB"][0], mapping["user-2"])
                click.echo(f"Page ID {page_id}: API returned Morgan as the only direct reader.")
                try:
                    demo_console.save(config.site, page={"state":"verified","id":page_id})
                except OSError:
                    click.echo("Dashboard receipt not updated. Use the page ID printed above.")
                # An allowlist readback is not proof of effective access or image rendering.
                click.echo("Now prove effective access using separate Morgan and Riley sessions; also check the attachment renders.")
        except SetupError as exc:
            raise click.ClickException(str(exc))

    return app


# I centralize the environment-token client used by the account commands, keeping secrets outside project files.
def _client(config=None, *, prompt=False):
    # What this does: I build the CLI client from local settings and a terminal credential.
    # Why I chose it: The browser does not need the token to render the demonstration, and the token
    # does not belong in the repository.
    config = config or Config.load()
    token = os.environ.get("ATLASSIAN_API_TOKEN", "")
    if prompt and not token.strip():
        # I prompt for this invocation only; I do not save or export the token.
        token = click.prompt("Atlassian test-site API token", hide_input=True)
    return Confluence(config, token)


# Expose the same factory-created application to Flask CLI and the local server.
app = create_app()
