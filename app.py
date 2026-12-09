"""Local Flask dashboard and CLI for Oxalis §2.1. Initial scaffold generated with ChatGPT."""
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


CODE_TABS = {
    "flask": "Flask route", "verify": "Verify caller", "rest": "REST client",
    "read": "Read Confluence", "write": "Write & verify", "group": "Groups",
    "roles": "Workspace roles", "page": "Restrict a page",
}


TECHNICAL_SOURCE = (
    ("flask", "Flask presentation", "Routes the walkthrough and serves the shared readback without exposing private content."),
    ("verify", "Sandbox and caller", "Confirms the dedicated Atlassian tenant and the expected identity before an authenticated operation."),
    ("rest", "Confluence REST client", "Builds requests, limits responses, and reports errors without printing secrets."),
    ("read", "Read the shared control desk", "Reads the approved Confluence page and extracts the shared fields into a dated local snapshot."),
    ("group", "Group membership", "Checks the four-person roster and keeps the site administrator outside it."),
    ("roles", "Workspace roles", "Compares intended and actual space assignments before applying any missing grants."),
    ("page", "Restricted review and attachment", "Stages the reader list, attaches the diagram, publishes the page, and checks the result."),
    ("write", "Versioned inspector handoff", "Checks the event ID, writes the next version, and reads it back. The demo uses the offline preview unless live writeback is separately rehearsed."),
)
SUPPORTING_SOURCE = (
    ("Role work queues", "ferry_demo.py"),
    ("Work queue layout", "templates/ferry_role.html"),
    ("Constellation model", "constellation.py"),
    ("Constellation interaction", "static/constellation.js"),
    ("Live comparison view", "templates/proof.html"),
    ("Integration tests", "tests/"),
)


def create_app():
    app = Flask(__name__)

    @app.context_processor
    def optional_local_brand():
        return {
            "has_local_logo": (demo_console.ROOT / "static" / "oxalis-logo.svg").is_file(),
            "source_ref": demo_console.source_ref,
        }

    def story_context():
        local = demo_console.read_json(demo_console.ROOT / "config.local.json")
        site = demo_console.tenant()[0]
        return local, ferry_demo.story_links(local, site)

    @app.get("/")
    def index():
        _, live = story_context()
        selected = request.args.get("code", "read")
        if selected not in CODE_TABS:
            selected = "read"
        admin_links = demo_console.view()["links"]
        return render_template("ferry_stage.html", live=live, admin_links=admin_links,
                               code_tabs=CODE_TABS, sample=demo_console.source(selected))

    @app.get("/accounts")
    def accounts():
        local, live = story_context()
        response = app.make_response(render_template("ferry_accounts.html", live=live,
            roles=ferry_demo.role_cards(local), sources=ferry_demo.SOURCES))
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/accounts/<role>")
    def role_workspace(role):
        if role not in ferry_demo.WORKSPACES:
            abort(404)
        local, live = story_context()
        card = next(row for row in ferry_demo.role_cards(local) if row["id"] == role)
        site, org = demo_console.tenant()
        if live.get("desk"):
            live["collaborative_space"] = live["desk"].rsplit("/pages/", 1)[0]+"/overview"
        admin_url = demo_console.links(site, org).get("users")
        if admin_url:
            live["admin"] = admin_url
        workspace = ferry_demo.WORKSPACES[role]
        is_presenter = role == "giovanni"
        allowed = {key for _, key, _, _, _ in workspace["tasks"]}
        workspace_live = live if is_presenter else {key: url for key, url in live.items() if key in allowed}
        response = app.make_response(render_template("ferry_role.html", role=card,
            workspace=workspace, live=workspace_live, is_presenter=is_presenter,
            review_url=live.get("review"), review_access=ferry_demo.REVIEW_ACCESS[role]))
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/technical")
    def technical_console():
        source_sections = [(step, name, purpose, demo_console.SOURCE[step][0])
                           for step, name, purpose in TECHNICAL_SOURCE]
        return render_template(
            "index.html", title=TITLE, labels=LABELS, group=GROUP, people=PEOPLE,
            page=PAGE, nav=demo_console.view(), site=demo_console.tenant()[0],
            repo=demo_console.repository(), source_sections=source_sections,
            supporting_source=SUPPORTING_SOURCE,
        )

    @app.get("/presentation")
    def presenter():
        local = demo_console.read_json(demo_console.ROOT / "config.local.json")
        site = demo_console.tenant()[0]
        response = app.make_response(render_template("presentation.html",
            desk=release_scenario.playbook_link(local, site),
            review=release_scenario.review_link(local, site),
            inspector_page=release_scenario.playbook_link({"pilot_playbook_path":local.get("pilot_qa_path")}, site),
            shift_page=release_scenario.playbook_link({"pilot_playbook_path":local.get("pilot_shift_path")}, site),
            evidence=presenter_evidence.snapshot(local, site)))
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.cli.command("inspector-handoff")
    @click.option("--event-id", required=True, help="Fictional inspection event, e.g. QA-029-01.")
    @click.option("--note", required=True, help="Single synthetic update. Never use client data.")
    @click.option("--confirm-site", default="", help="Exact sandbox hostname; omit for an offline preview.")
    def inspector_handoff(event_id, note, confirm_site):
        """Version and verify an update to the shared desk as Casey, never as admin."""
        try:
            if not confirm_site:
                click.echo(f"Offline preview only · {event_id} · Casey · Shared control desk: {note}")
                return
            config = Config.load()
            config.require_standard_users()
            if confirm_site != config.site:
                raise SetupError("Confirmation must match the dedicated site hostname.")
            accounts = roster(config.admin_account_id)
            casey = replace(config, admin_account_id=accounts["user-4"], admin_email=config.standard_emails[3])
            token = click.prompt("Casey’s scoped Confluence API token", hide_input=True)
            local = demo_console.read_json(demo_console.ROOT / "config.local.json")
            version = presenter_evidence.write_inspector_event(Confluence(casey, token), local, event_id, note)
            click.echo(f"Verified {event_id} on the live shared desk, version {version}.")
        except SetupError as exc:
            raise click.ClickException(str(exc))

    @app.cli.command("presenter-refresh")
    def presenter_refresh():
        """Read and cache three safe excerpts from the approved shared demo page."""
        try:
            config = Config.load()
            local = demo_console.read_json(demo_console.ROOT / "config.local.json")
            token = os.environ.get("ATLASSIAN_API_TOKEN") or click.prompt("Atlassian test-site API token", hide_input=True)
            data = presenter_evidence.refresh(Confluence(config, token), local)
            click.echo(f"Imported shared Confluence desk version {data['version']}. No Atlassian changes made.")
        except (SetupError, OSError) as exc:
            raise click.ClickException(str(exc) if isinstance(exc, SetupError) else "Could not save the local readback.")

    @app.get("/release-scenario")
    @app.get("/release-scenario/<artifact>")
    def release_walkthrough(artifact="ticket"):
        role = request.args.get("as", "riley")
        if artifact not in release_scenario.ARTIFACTS or role not in release_scenario.ROLES:
            abort(404)
        return render_template("release_scenario.html", docs=release_scenario.ARTIFACTS,
                               roles=release_scenario.ROLES, artifact=artifact, role=role,
                               view=release_scenario.present(artifact, role),
                               live_playbook=release_scenario.playbook_link(
                                   demo_console.read_json(demo_console.ROOT / "config.local.json"),
                                   demo_console.tenant()[0]))

    @app.get("/clients")
    @app.get("/clients/<slug>")
    def client_simulation(slug="insurance"):
        scenarios = {
            "insurance": ("Harbor Mutual", "Fictional insurer", "Keep underwriting evidence in the review team",
                          "An underwriter needs to validate a synthetic exception without exposing the review brief to the broader authoring team.",
                          "Intake checklist", "Underwriter review", "Decision record"),
            "public-sector": ("Civic Services Lab", "Fictional public agency", "Separate program authorship from release review",
                              "A modernization team collaborates on a release plan, while one reviewer validates a synthetic readiness brief.",
                              "Program intake", "Readiness review", "Release approval"),
        }
        personas = {
            "morgan": ("Morgan · designated reviewer", "Expected: brief and embedded image visible",
                       "Morgan can edit in Collaborative Workspace and is the only intended reader of the review brief."),
            "riley": ("Riley · content author", "Expected: brief unavailable",
                      "Riley can edit in Collaborative Workspace but is not on the brief’s reader list."),
            "avery": ("Avery · space administrator", "Expected: space settings available",
                      "Avery administers Collaborative Workspace but is not directly on the brief’s reader list."),
        }
        persona = request.args.get("as", "morgan")
        if slug not in scenarios or persona not in personas:
            abort(404)
        return render_template("clients.html", scenarios=scenarios, slug=slug, scenario=scenarios[slug],
                               personas=personas, persona=persona)

    @app.get("/demo-status")
    def demo_status():
        response = jsonify(demo_console.view()["items"])
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/constellation")
    def constellation_page():
        nav = demo_console.view()
        _, nav["story"] = story_context()
        graph = constellation.model(
            nav, demo_console.repository(), request.args.get("view", "ferry"), source_ref=demo_console.source_ref,
        )
        return render_template("constellation.html", graph=graph, statuses=nav["items"], story=nav["story"])

    @app.get("/proof")
    def proof():
        local, live = story_context()
        accounts = {role["id"]: role for role in ferry_demo.role_cards(local)}
        sequence = (
            ("giovanni", "01", "EDIT", "Open the review and point to Edit. You don’t need to modify the page."),
            ("morgan", "02", "READ ONLY", "Show the proposal and embedded diagram. Confirm there’s no Edit control."),
            ("riley", "03", "LOCKED", "Open the identical URL. Show the lock screen, then return to the shared shift brief."),
        )
        response = app.make_response(render_template("proof.html", live=live, accounts=accounts, sequence=sequence))
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/code/<step>")
    def code_step(step):
        sample = demo_console.source(step)
        if not sample:
            abort(404)
        return render_template("code.html", sample=sample, code_tabs=CODE_TABS)

    @app.cli.command("demo-refresh")
    def demo_refresh():
        """Read live Confluence evidence and update the local control panel."""
        try:
            config = Config.load()
            mapping = roster(config.admin_account_id)
            token = os.environ.get("ATLASSIAN_API_TOKEN") or click.prompt("Atlassian test-site API token", hide_input=True)
            result = demo_console.refresh(Confluence(config, token), mapping)
            for name, row in result.items():
                click.echo(f"{name}: {row['state']}")
            click.echo("Updated the dashboard with this readback. No Atlassian changes made.")
        except (SetupError, OSError) as exc:
            raise click.ClickException("Could not save the local dashboard readback." if isinstance(exc,OSError) else str(exc))

    @app.cli.command("verify-site")
    def verify_site():
        try:
            config = Config.load()
            token = os.environ.get("ATLASSIAN_API_TOKEN") or click.prompt("Atlassian test-site API token", hide_input=True)
            result = Confluence(config, token).verify()
            click.echo(f"Verified {result['site']} and the expected account identity.")
            click.echo("Confirm administrator privileges in Atlassian Admin separately.")
        except SetupError as exc:
            raise click.ClickException(str(exc))

    @app.cli.command("user-status")
    def user_status():
        try:
            client = _client()
            client.verify()
            client.config.require_standard_users()
            emails = (client.config.admin_email, *client.config.standard_emails)
            states = client.status(emails)
            for label, email in zip(LABELS, emails):
                click.echo(f"{label}: {states[email]}")
            click.echo("Site access is not proof of account activation or privilege level.")
        except SetupError as exc:
            raise click.ClickException(str(exc))

    @app.cli.command("invite-user")
    @click.argument("slot", type=click.IntRange(1, 4))
    @click.option("--confirm-site", default="", help="Type the exact dedicated site hostname to send.")
    def invite_user(slot, confirm_site):
        try:
            if not confirm_site:
                click.echo(f"Preview: invite user-{slot} only. No request sent.")
                return
            config = Config.load()
            if confirm_site != config.site:
                raise SetupError("Confirmation must match the exact dedicated site hostname.")
            click.echo(_client(config).invite(slot))
        except SetupError as exc:
            raise click.ClickException(str(exc))

    @app.cli.command("group-management")
    @click.option("--live-check", is_flag=True, help="Read actual membership without changes.")
    @click.option("--confirm-site", default="", help="Exact test-site hostname; enables writes.")
    @click.option("--trace", is_flag=True, help="Report sanitized request metadata; requires --live-check.")
    def group_management(live_check, confirm_site, trace):
        try:
            if trace and (not live_check or confirm_site):
                raise SetupError("--trace is available only with --live-check, without --confirm-site.")
            if live_check and confirm_site:
                raise SetupError("Choose either live check or apply, never both.")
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
            client = Confluence(config, token, trace=click.echo) if trace else Confluence(config, token)
            click.echo(reconcile(client, mapping, apply=bool(confirm_site)))
            if trace:
                return  # No duplicate calls or local receipt changes in diagnostic mode.
            try:
                demo_console.save(config.site, group=demo_console.group_readback(client,mapping))
            except (SetupError, OSError):
                click.echo("Dashboard receipt not updated. Check the group directly in Atlassian Admin.")
        except SetupError as exc:
            raise click.ClickException(str(exc))

    @app.cli.command("workspace-management")
    @click.option("--live-check", is_flag=True, help="Read current space permissions without changes.")
    @click.option("--confirm-site", default="", help="Exact dedicated site hostname; enables writes.")
    @click.option("--create-page", "with_page", is_flag=True, help="Also publish the synthetic single-reader page.")
    def workspace_management(live_check, confirm_site, with_page):
        try:
            if (live_check and confirm_site) or (with_page and not confirm_site):
                raise SetupError("Use --live-check alone, or --confirm-site with optional --create-page.")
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
            client = Confluence(config, token)
            results = configure_spaces(client, mapping, apply=bool(confirm_site))
            try:
                demo_console.save(config.site, **{key:{"state":"verified" if ok else "present" if sid else "missing"} for key,(sid,ok) in results.items()})
            except OSError:
                click.echo("Dashboard receipt not updated. Use Confluence Space Manager.")
            for key, (sid, verified) in results.items():
                state = "verified assignments" if verified else "assignments not verified" if sid else "not found"
                click.echo(f"{SPACES[key]} ({key}): {state}")
            if confirm_site and not all(ok for _, ok in results.values()):
                raise SetupError("Do not create content until both space matrices match.")
            if with_page:
                page_id = create_page(client, results["OXCOLLAB"][0], mapping["user-2"])
                click.echo(f"Page ID {page_id}: API returned Morgan as the only direct reader.")
                try:
                    demo_console.save(config.site, page={"state":"verified","id":page_id})
                except OSError:
                    click.echo("Dashboard receipt not updated. Use the page ID printed above.")
                click.echo("Now prove effective access using separate Morgan and Riley sessions; also check the attachment renders.")
        except SetupError as exc:
            raise click.ClickException(str(exc))

    return app


def _client(config=None):
    return Confluence(config or Config.load(), os.environ.get("ATLASSIAN_API_TOKEN", ""))


app = create_app()
