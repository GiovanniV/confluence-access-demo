"""Synthetic release scenario used by the presenter and provisioning example.

I use a single fictional packet for both the local walkthrough and the draft
Confluence storage body. These definitions do not call Jira or Confluence,
and the local role switch is not a permission check."""

# I use the ferry to make permissions tangible: one group keeps the shift moving while a smaller
# audience handles the change decision. These examples explain why the policy exists. I send the
# browser to the actual Confluence record when I need proof of effective access.
from dataclasses import dataclass
from html import escape
import re

# I use stable role aliases here to explain responsibilities without publishing actual account IDs or addresses.
ROLES = {
    "giovanni": ("Giovanni", "admin-user", "Site Steward", "Set the access model and maintain the release evidence template."),
    "avery": ("Avery", "user-1", "Workspace Lead", "Own the collaborative workspace and keep the rollout moving."),
    "morgan": ("Morgan", "user-2", "Design Reviewer", "Review the private design brief before the team proceeds."),
    "riley": ("Riley", "user-3", "Content Author", "Update the shift brief without opening the commercial review."),
    "casey": ("Casey", "user-4", "QA Reviewer", "Record test results in the control desk and read the acceptance register."),
}


# I group display content and the illustrative role matrix into a frozen record so the scenario views do not reassign its fields.
@dataclass(frozen=True)
class Artifact:
    title: str
    location: str
    access: dict
    summary: str
    entries: tuple


# This is the expected space-level model. A page-level restriction can still remove ordinary access to the private brief.
COLLABORATIVE = {"giovanni": "Administer", "avery": "Administer", "morgan": "Edit", "riley": "Edit", "casey": "Edit"}
PAGE_TITLE = "CR-017 | Cascadia Belle change review"
WORK_PACKAGE = "BW-417"
CASE_SOURCE = "https://oxalis.io/case-study-navigating-complex-repairs-vigor-industrial-technology-journey/"

# I show a four-part workflow: the work order, shared coordination, private review, and the acceptance record.
ARTIFACTS = {
    # The ticket illustrates the handoff and acceptance criteria; it does not represent a Jira record created by the application.
    "ticket": Artifact(
        "BW-417 · Accessible boarding refit", "Jira · illustrative issue",
        {role: "View example" for role in ROLES},
        "An inspection found that a mounting condition differs from the bid drawing. The changed work is on hold; unaffected work continues.",
        (("Workflow", "Discrepancy logged → Owner decision → QA evidence → Acceptance"),
         ("Next handoff", "The workspace lead (Avery) routes the change to the owner. The shift brief editor (Riley) tells the next shift what can still proceed."),
         ("Acceptance criteria", "Record the owner disposition and approved revision; the QA inspector (Casey) confirms the evidence matches that revision."))),
    # The shared control desk contains the work boundary and next owner, not commercial terms.
    "playbook": Artifact(
        "M/V Cascadia Belle | Refit control desk", "Confluence · Collaborative Workspace", COLLABORATIVE,
        "Keep the next shift moving without exposing commercial figures or mistaking a status note for approval.",
        (("Shift brief editor (Riley)", "Document the work that is paused and the unaffected work that can proceed."),
         ("QA inspector (Casey)", "Two checks passed. One unresolved decision handoff keeps acceptance on hold."),
         ("Workspace lead (Avery)", "Record the next owner and decision reference in BW-417 before moving the item to acceptance."))),
    # I isolate the fictional estimate and owner choice here to make the page-level permission boundary concrete.
    "brief": Artifact(
        PAGE_TITLE, "Confluence · Collaborative Workspace · Page restriction",
        {"morgan": "View"}, "The commercial reviewer (Morgan) is the only intended direct reader of this confidential-in-context, entirely fictional change packet.",
        (("Reviewer-only finding", "Observation O-024 shows a discrepancy with bid reference BRD-12 Rev B. It affects only the changed work in BW-417."),
         ("Option A · Approve revised scope", "Synthetic estimate: $18,400 and one additional shift. The owner must provide a written disposition before work advances."),
         ("Option B · Defer the changed item", "Keep unaffected work on schedule, record the item as deferred, and route it for a separately approved window."),
         ("Safe summary for the team", "Changed work remains on hold pending owner disposition. Unaffected work continues; the workspace lead (Avery) owns the next handoff."))),
    # I distinguish a reader’s ability to verify evidence from an administrator’s ability to maintain the controlled record.
    "record": Artifact(
        "BW-417 · Acceptance and evidence register", "Confluence · Restricted Workspace",
        {role: "Administer" if role == "giovanni" else "View" for role in ROLES},
        "The team reads the decision and its evidence without rewriting the controlled record.",
        (("Disposition", "Not accepted. Two sample inspection checks passed; the owner handoff remains unresolved."),
         ("Evidence required", "Record the owner decision, the approved revision, QA-029 and the acceptance outcome. Do not reproduce private pricing."),
         ("Permission rationale", "The QA inspector (Casey) can verify the state; the site steward maintains the acceptance record."))),
}


def review_storage(image_name):
    # What this does: I prepare Confluence storage markup for the synthetic review and its embedded
    # diagram.
    # Why I chose it: The page shows what the decision is about without using real commercial
    # details.
    """Convert the same fictional review packet used below to Confluence storage."""
    brief = ARTIFACTS["brief"]
    # I escape labels and values before building the table, so scenario text is stored as text rather than markup.
    rows = "".join(f"<tr><th>{escape(label)}</th><td>{escape(value)}</td></tr>"
                   for label, value in brief.entries)
    # I use Confluence storage markup to reference the attached image. The upload itself is handled elsewhere.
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
    # What this does: I select the simulation content and check what the requested role is allowed to
    # see in the rehearsal.
    # Why I chose it: I use this to explain expected outcomes when offline, not to prove a signed-in
    # person's permissions.
    """The local persona switch illustrates the matrix; it is not authentication."""
    item = ARTIFACTS[artifact]
    # An omitted role is denied in this illustration. I omit the body from a denied scenario response, without claiming a real permission check.
    access = item.access.get(role, "Denied")
    return {"title": item.title, "location": item.location, "access": access,
            "summary": item.summary if access != "Denied" else None,
            "entries": item.entries if access != "Denied" else ()}

# I compose an HTTPS URL only after validating both the tenant hostname and the expected page path shape.
def playbook_link(config, site):
    # What this does: I validate a configured page path before combining it with the sandbox
    # hostname.
    # Why I chose it: An optional live shortcut should never redirect the presenter to an arbitrary
    # host.
    path = config.get("pilot_playbook_path")
    if (isinstance(site, str) and re.fullmatch(r"[a-z0-9-]+\.atlassian\.net", site)
            and isinstance(path, str) and re.fullmatch(r"/wiki/spaces/[A-Z0-9]+/pages/[0-9]+", path)):
        return f"https://{site}{path}"
    return ""


def review_link(config, site):
    # I link to the review without reading, importing, or re-serving its body from Flask.
    # What this does: I take the configured restricted-review path through the same link validation.
    # Why I chose it: Flask can send a viewer to the right page without storing or showing that
    # page’s protected body.
    return playbook_link({"pilot_playbook_path": config.get("pilot_review_path")}, site)
