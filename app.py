"""Local Flask dashboard and CLI for Oxalis §2.1. Initial scaffold generated with ChatGPT."""
import os

import click
from flask import Flask, abort, jsonify, render_template

import demo_console
import constellation

from group_management import GROUP, reconcile, roster
from workspace_management import PEOPLE, PAGE, SPACES, configure_spaces, create_page
from confluence import Config, Confluence, LABELS, SetupError

TITLE = "Oxalis Senior Technical Specialist take-home exercise"


def create_app():
    app = Flask(__name__)

    @app.get("/")
    def index():
        return render_template("index.html", title=TITLE, labels=LABELS, group=GROUP, people=PEOPLE, page=PAGE, nav=demo_console.view(), site=demo_console.tenant()[0], repo=demo_console.repository())

    @app.get("/demo-status")
    def demo_status():
        response = jsonify(demo_console.view()["items"])
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/constellation")
    def constellation_page():
        nav = demo_console.view()
        graph = constellation.model(nav, demo_console.repository())
        return render_template("constellation.html", graph=graph, statuses=nav["items"])

    @app.get("/proof")
    def proof():
        return render_template("proof.html", title=PAGE, item=demo_console.view()["items"]["page"])

    @app.get("/code/<step>")
    def code_step(step):
        sample = demo_console.source(step)
        if not sample:
            abort(404)
        return render_template("code.html", sample=sample)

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
            client = _client()
            result = client.verify()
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
    def group_management(live_check, confirm_site):
        try:
            if live_check and confirm_site:
                raise SetupError("Choose either live check or apply, never both.")
            if not live_check and not confirm_site:
                click.echo(f"Preview: create {GROUP}; add user-1 through user-4; exclude admin-user. No API calls.")
                return
            config = Config.load()
            if confirm_site and confirm_site != config.site:
                raise SetupError("Confirmation must match the exact dedicated site hostname.")
            mapping = roster(config.admin_account_id)
            token = os.environ.get("ATLASSIAN_API_TOKEN") or click.prompt("Atlassian test-site API token", hide_input=True)
            client = Confluence(config, token)
            click.echo(reconcile(client, mapping, apply=bool(confirm_site)))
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
