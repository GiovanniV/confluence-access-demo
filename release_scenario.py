"""Fictional release exercise. This data never calls Jira or Confluence."""
from dataclasses import dataclass
from html import escape
import re

ROLES = {
    "giovanni": ("Giovanni", "admin-user", "Site Steward", "Set the access model and maintain the release evidence template."),
    "avery": ("Avery", "user-1", "Workspace Lead", "Own the collaborative workspace and keep the rollout moving."),
    "morgan": ("Morgan", "user-2", "Design Reviewer", "Review the private design brief before the team proceeds."),
    "riley": ("Riley", "user-3", "Content Author", "Update the shift brief without opening the commercial review."),
    "casey": ("Casey", "user-4", "QA Reviewer", "Record test results in the control desk and read the acceptance register."),
}


@dataclass(frozen=True)
class Artifact:
    title: str
    location: str
    access: dict
    summary: str
    entries: tuple


COLLABORATIVE = {"giovanni": "Administer", "avery": "Administer", "morgan": "Edit", "riley": "Edit", "casey": "Edit"}
PAGE_TITLE = "CR-017 | Cascadia Belle change review"
WORK_PACKAGE = "BW-417"
CASE_SOURCE = "https://oxalis.io/case-study-navigating-complex-repairs-vigor-industrial-technology-journey/"

ARTIFACTS = {
    "ticket": Artifact(
        "BW-417 · Accessible boarding refit", "Jira · illustrative issue",
        {role: "View example" for role in ROLES},
        "An inspection found that a mounting condition differs from the bid drawing. The changed work is on hold; unaffected work continues.",
        (("Workflow", "Discrepancy logged → Owner decision → QA evidence → Acceptance"),
         ("Next handoff", "Avery routes the change to the owner. Riley tells the next shift what can still proceed."),
         ("Acceptance criteria", "Record the owner disposition and approved revision; Casey confirms the QA evidence matches that revision."))),
    "playbook": Artifact(
        "M/V Cascadia Belle | Refit control desk", "Confluence · Collaborative Workspace", COLLABORATIVE,
        "Keep the next shift moving without exposing commercial figures or mistaking a status note for approval.",
        (("Shift brief · Riley", "Document the work that is paused and the unaffected work that can proceed."),
         ("Inspection evidence · Casey", "Two checks passed. One unresolved decision handoff keeps acceptance on hold."),
         ("Decision owner · Avery", "Record the next owner and decision reference in BW-417 before moving the item to acceptance."))),
    "brief": Artifact(
        PAGE_TITLE, "Confluence · Collaborative Workspace · Page restriction",
        {"morgan": "View"}, "Morgan is the only intended direct reader of this confidential-in-context, entirely fictional change packet.",
        (("Reviewer-only finding", "Observation O-024 shows a discrepancy with bid reference BRD-12 Rev B. It affects only the changed work in BW-417."),
         ("Option A · Approve revised scope", "Synthetic estimate: $18,400 and one additional shift. The owner must provide a written disposition before work advances."),
         ("Option B · Defer the changed item", "Keep unaffected work on schedule, record the item as deferred, and route it for a separately approved window."),
         ("Safe summary for the team", "Changed work remains on hold pending owner disposition. Unaffected work continues; Avery owns the next handoff."))),
    "record": Artifact(
        "BW-417 · Acceptance and evidence register", "Confluence · Restricted Workspace",
        {role: "Administer" if role == "giovanni" else "View" for role in ROLES},
        "The team reads the decision and its evidence without rewriting the controlled record.",
        (("Disposition", "Not accepted. Two sample inspection checks passed; the owner handoff remains unresolved."),
         ("Evidence required", "Record the owner decision, the approved revision, QA-029 and the acceptance outcome. Do not reproduce private pricing."),
         ("Permission rationale", "Casey can verify the state; the site steward maintains the acceptance record."))),
}


def review_storage(image_name):
    """Convert the same fictional review packet used below to Confluence storage."""
    brief = ARTIFACTS["brief"]
    rows = "".join(f"<tr><th>{escape(label)}</th><td>{escape(value)}</td></tr>"
                   for label, value in brief.entries)
    return (
        "<p><strong>Candidate exercise · fictional ferry operator · synthetic data.</strong></p>"
        "<h2>Decision gate: hold changed work</h2>"
        "<p>This is a coordination example, not an engineering or safety authorization.</p>"
        f"<table><tbody>{rows}</tbody></table>"
        '<ac:image ac:alt="CR-017 decision path: note the discrepancy, record owner disposition, then verify the acceptance evidence.">'
        f'<ri:attachment ri:filename="{escape(image_name, quote=True)}" /></ac:image>'
        "<p><strong>Release gate:</strong> Discrepancy → Owner disposition → QA evidence → Acceptance entry.</p>"
    )


def present(artifact, role):
    """The local persona switch illustrates the matrix; it is not authentication."""
    item = ARTIFACTS[artifact]
    access = item.access.get(role, "Denied")
    return {"title": item.title, "location": item.location, "access": access,
            "summary": item.summary if access != "Denied" else None,
            "entries": item.entries if access != "Denied" else ()}

def playbook_link(config, site):
    path = config.get("pilot_playbook_path")
    if (isinstance(site, str) and re.fullmatch(r"[a-z0-9-]+\.atlassian\.net", site)
            and isinstance(path, str) and re.fullmatch(r"/wiki/spaces/[A-Z0-9]+/pages/[0-9]+", path)):
        return f"https://{site}{path}"
    return ""


def review_link(config, site):
    # Link only. Never read, import, or re-serve the review body from Flask.
    return playbook_link({"pilot_playbook_path": config.get("pilot_review_path")}, site)
