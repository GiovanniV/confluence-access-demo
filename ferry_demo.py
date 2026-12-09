"""Local persona navigation for the North Pier Shipyard demo.

I keep the fictional story and the account-specific work queues together. A
work queue tells me what to present; the actual Confluence session still
decides whether the reader can open or edit the selected artifact."""

# I treat the five work queues as the narrative around the same tenant, not as five different
# security models. Each person needs a different piece of work to do. The commercial review URL
# stays the same so the panel can isolate what actually changes: the account signed into
# Confluence.
import re
from release_scenario import playbook_link

# I bind each story artifact to a specific configured page key and expected space.
# This keeps acceptance evidence in Restricted and the operational pages in Collaborative.
SOURCES = {
    "desk": ("pilot_playbook_path", "OXCOLLAB", "Refit control desk"),
    "qa": ("pilot_qa_path", "OXCOLLAB", "QA-029 · Inspector evidence"),
    "shift": ("pilot_shift_path", "OXCOLLAB", "SHIFT-04 · Next-shift brief"),
    "review": ("pilot_review_path", "OXCOLLAB", "CR-017 · Commercial review"),
    "acceptance": ("pilot_acceptance_path", "OXRESTRICT", "BW-417 · Acceptance register"),
}

# I use the same persona IDs in the roster, role URLs, and work queues.
# The verdict and presentation cue describe what the demonstrator should check.
ROLES = (
    ("morgan", "Morgan", "Commercial reviewer", "READ · COMMERCIAL REVIEW",
     "Open CR-017, show the estimate and decision diagram, and point out that there is no Edit button.",
     "review", "shift"),
    ("riley", "Riley", "Shift brief editor", "DENIED · COMMERCIAL REVIEW",
     "Open the identical CR-017 link and show the lock screen. Then open SHIFT-04 and show Edit.",
     "review", "shift"),
    ("casey", "Casey", "QA inspector", "CONTRIBUTE · INSPECTION EVIDENCE",
     "Open QA-029 and show two checks passed and one handoff open. In the acceptance register, verify read-only access before claiming it.",
     "qa", "acceptance"),
    ("avery", "Avery", "Workspace lead", "DENIED · COMMERCIAL REVIEW",
     "Show normal denial on CR-017. Separately verify the signed-in account can manage Collaborative Workspace settings before calling it a space admin.",
     "review", "desk"),
    ("giovanni", "Giovanni", "Site administrator and review author", "EDIT · COMMERCIAL REVIEW",
     "Open CR-017 and show the author’s Edit access. Show site administration separately; don’t use it as Morgan’s viewer proof.",
     "review", "acceptance"),
)


# I only render an approved path under the configured tenant. An absent or mismatched path produces no live link.
def story_links(config, site):
    # What this does: I map each artifact to its approved Confluence space and configured path.
    # Why I chose it: A useful hyperlink goes to the right record, not just any page on the right
    # tenant. The restricted register should not silently resolve inside the collaborative space.
    links = {}
    for name, (key, space, _) in SOURCES.items():
        path = config.get(key)
        # I constrain the page ID and space before handing the path to the common Atlassian URL validator.
        if isinstance(path, str) and re.fullmatch(fr"/wiki/spaces/{space}/pages/[1-9][0-9]{{0,24}}", path):
            href = playbook_link({"pilot_playbook_path":path}, site)
            if href:
                links[name] = href
    return links


# Local login addresses are optional aids for choosing the right Chrome profile.
# I do not treat an address displayed here as authentication or read it from the URL.
def role_cards(config):
    # What this does: I prepare the five role labels, work hints, and optional local sign-in labels.
    # Why I chose it: Selecting a role only chooses what view I present. A separate browser session
    # is still needed to test a real account.
    identities = config.get("presenter_login_emails", {})
    if not isinstance(identities, dict):
        identities = {}
    # I omit malformed addresses rather than showing arbitrary data from an invalid config.
    def email(role):
        # What this does: I display a private sign-in label only if the configured value looks like
        # an email address.
        # Why I chose it: This is a convenience for selecting a profile, not data used to
        # authenticate or assign a permission.
        value = identities.get(role, "")
        return value if isinstance(value,str) and re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",value) else ""
    return [dict(id=key, name=name, role=role, label=f"{role} ({name})",
                 account_type="Administrator" if key == "giovanni" else "Standard user",
                 verdict=verdict, cue=cue, primary=first,
                 secondary=second, email=email(key))
            for key,name,role,verdict,cue,first,second in ROLES]

# Presenter expectations only. The browser's Confluence session decides actual access.
REVIEW_ACCESS = {
    "giovanni": ("Can edit", "Open the review and point to Edit. No need to change the page.", "edit"),
    "morgan": ("Read only", "Open the review and show the proposal and diagram. Edit should not be available.", "read"),
    "riley": ("Access denied", "Open the review to show the lock screen. Then open SHIFT-04 to show that shared work is still available.", "denied"),
    "casey": ("Access denied", "Open the review to show the lock screen. Your inspection evidence remains available from the work queue.", "denied"),
    "avery": ("Access denied", "Open the review to show the lock screen. Workspace access does not make you a reader on this page.", "denied"),
}


# Each desk groups the pages and actions that support a particular proof.
# I put the role-specific case first so a reader understands the work and its limits before
# opening the live review. The case describes the exercise; it never contains the proposal.
# The explicit access notes distinguish tested behavior from expectations still awaiting a session check.
WORKSPACES = {
    # I show the restricted proposal under the named reader and keep shared instructions on their own page.
    "morgan": {
        "desk": "Commercial review desk", "focus": 'Commercial decision packet',
        "status": "Decision pending", "case": "CR-017",
        "context": 'When the boarding upgrade uncovered work that wasn’t in the original plan, commercial reviewer (Morgan) needed the revised proposal to help the owner decide what to do next.',
        "case_study": {
            'title': 'Review the scope change without changing the proposal',
            'work': 'Commercial reviewer (Morgan) reviews the cost, schedule, and decision diagram so the owner can decide whether to approve the changed work or defer it.',
            'access': 'The commercial reviewer (Morgan) can open CR-017 and read the complete proposal and diagram.',
            'limit': 'Commercial reviewer (Morgan) has no Edit control on CR-017 and does not approve the change. The crew only needs the decision status and work instructions, not the estimate.',
        },
        "summary": 'The owner needs the revised scope and decision diagram. The next shift needs only the operational decision, not the estimate.',
        "tasks": (
            ('CR-017 · Commercial review', 'review', 'Open CR-017', 'The proposal and diagram give the owner the information needed to decide whether to proceed with the revised boarding upgrade.', 'Read only · Edit is not available'),
            ('SHIFT-04 · Next-shift brief', 'shift', 'Open SHIFT-04', 'The crew brief shows which work can proceed while the changed scope is on hold. It does not include the commercial estimate.', 'Shared workspace · contributor access expected'),
        ),
        "proof": "Open CR-017 as commercial reviewer (Morgan). Show the proposal and diagram and the absence of Edit. Open the identical URL in the shift brief editor’s profile to prove the contrast.",
        "code": "page",
    },
    # This desk proves a contributor can edit the shift brief without gaining access to commercial detail.
    "riley": {
        "desk": "Next-shift dispatch desk", "focus": 'Shift instructions and work boundaries',
        "status": "Changed work on hold", "case": "SHIFT-04",
        "context": 'After inspection put part of the refit on hold, the next shift needed clear instructions about what could still go ahead.',
        "case_study": {
            'title': 'Give the next shift a plan it can use',
            'work': 'The shift brief editor (Riley) turns the QA inspector’s findings and the workspace lead’s handoff into a next-shift brief: what can continue, what is on hold, and who owns the next step.',
            'access': 'The shift brief editor (Riley) can open SHIFT-04 and use Edit to update the shared brief.',
            'limit': 'CR-017 is locked for shift brief editor (Riley). The shift brief editor (Riley) can keep the crew moving without seeing the commercial estimate or changing the owner’s decision.',
        },
        "summary": 'The next crew needs a clear hold boundary, the work it can continue, and the name of the person who owns the handoff.',
        "tasks": (
            ('SHIFT-04 · Next-shift brief', 'shift', 'Open SHIFT-04', 'The shift brief editor (Riley) can update the instructions that the crew uses at the start of the next shift.', 'Edit available in the live check'),
            ('Cascadia Belle · Refit control desk', 'desk', 'Open the control desk', 'The shared desk records the current hold and the workspace lead’s handoff. It is the source shift brief editor (Riley) uses to keep the brief consistent.', 'Shared workspace · contributor access expected'),
        ),
        "proof": "Show the lock screen on CR-017 while signed in as shift brief editor (Riley). Then return to SHIFT-04 and show Edit without changing it during the access test.",
        "code": "page",
    },
    # I separate inspection evidence from the controlled register and keep the observed page check separate from space-role verification.
    "casey": {
        "desk": "Inspection and evidence desk", "focus": 'Inspection evidence and acceptance',
        "status": "2 passed · 1 open", "case": "QA-029",
        "context": 'The QA inspector (Casey) found that the mounting points didn’t match the drawings. Two inspection checks passed, but one handoff remains open.',
        "case_study": {
            'title': 'Keep the inspection evidence clear without closing acceptance early',
            'work': 'The QA inspector (Casey) records the finding and the passed checks in QA-029, then flags what still needs to be resolved before the changed work can be accepted.',
            'access': 'QA-029 is the shared inspection record. On Dec 9 the QA inspector read the hold decision on the acceptance register. The direct edit link returned to the register with “Ask to edit this content?”',
            'limit': 'CR-017 is locked for QA inspector (Casey). Reporting the inspection findings does not give the inspector access to pricing or authority to release the work.',
        },
        "summary": 'Two checks passed. The owner’s decision is still open, so the evidence supports a partial hold rather than acceptance.',
        "tasks": (
            ('QA-029 · Inspector evidence', 'qa', 'Open QA-029', 'The inspection record keeps the passed checks and the unresolved handoff together so the next decision has a clear basis.', 'Shared workspace · contributor access expected'),
            ('Owner acceptance register', 'acceptance', 'Open the acceptance register', 'This register records the owner’s disposition separately from the editable inspection record.', 'Read only observed · Dec 9 signed-in page check'),
        ),
        "proof": "Show the QA inspector’s read-only register and the request-to-edit result from the direct edit link. The CRM-style writeback is separate and requires the QA inspector’s own scoped token.",
        "code": "write",
    },
    # I show workspace coordination separately from the commercial reviewer’s direct page grant.
    "avery": {
        "desk": "Workspace lead desk", "focus": 'Owner decision and crew coordination',
        "status": "Owner handoff due", "case": "BW-417",
        "context": 'The shipyard has two things to coordinate: work the crew can finish now, and a scope change that needs the owner’s decision.',
        "case_study": {
            'title': 'Keep shared work moving while the owner decides',
            'work': 'The workspace lead (Avery) routes the scope change to the owner and keeps the hold and next action clear on the shared control desk.',
            'access': 'The shared desk is the workspace lead’s coordination record. The workspace lead (Avery) is the intended administrator for Collaborative Workspace; the effective space role is a separate live check.',
            'limit': 'CR-017 is locked for workspace lead (Avery). Coordinating the decision, or being assigned to administer the workspace, does not put the workspace lead on this review’s reader list.',
        },
        "summary": 'The workspace lead (Avery) routes the open scope decision to the owner, keeps the changed work on hold, and makes sure the next shift knows what can continue.',
        "tasks": (
            ('Cascadia Belle · Refit control desk', 'desk', 'Open the control desk', 'The desk shows the current hold, what can proceed, and who owns the next handoff. Workspace lead (Avery) keeps that record current for the crew.', 'Shared workspace · Edit expected'),
            ('QA-029 · Inspector evidence', 'qa', 'Open QA-029', 'The two passed checks and one open handoff give workspace lead (Avery) the evidence to route the decision without reopening completed checks.', 'Shared workspace · Edit expected'),
            ('Collaborative Workspace', 'collaborative_space', 'Open Collaborative Workspace', 'The space brings the crew’s shared records together. The commercial review has its own restriction even though it lives in this space.', 'Space administrator intended · verify separately'),
        ),
        "proof": "Demonstrate normal denial on CR-017. Separately confirm this exact account can manage the Collaborative Workspace before describing the role as verified.",
        "code": "roles",
    },
    # I keep author edit access and site administration distinct from the named reviewer’s proof.
    "giovanni": {
        "desk": "Site steward desk", "focus": 'Review ownership and access verification',
        "status": "Author access · admin check", "case": "OXALIS SANDBOX",
        "context": 'The handoff depends on having a shared record for the crew, a private proposal for review, and a separate record for acceptance.',
        "case_study": {
            'title': 'Manage the sandbox and verify where access stops',
            'work': 'The site administrator (Giovanni) maintains the test accounts and spaces and authored CR-017. The job here is to verify that the setup supports both collaboration and a restricted review.',
            'access': 'The site administrator (Giovanni) can open CR-017 and sees Edit as its author. The Atlassian Admin directory is where to check the five sandbox accounts separately.',
            'limit': 'Author Edit does not prove that commercial reviewer (Morgan) can read or that the other three accounts are denied. Each result is checked in that person’s own Confluence session.',
        },
        "summary": 'The administrator’s view connects the author’s Edit access on CR-017 to the separately managed acceptance register and team roster.',
        "tasks": (
            ('CR-017 · Commercial review', 'review', 'Open CR-017', 'This is the published proposal and diagram used for the same-link comparison. As author, site administrator (Giovanni) can open Edit without changing the review.', 'Author Edit available in the live check'),
            ('Owner acceptance register', 'acceptance', 'Open the acceptance register', 'The separate register preserves the decision and its evidence while the release remains on hold.', 'Site administrator · edit access expected'),
            ('Atlassian Admin · User directory', 'admin', 'Open the user directory', 'The directory shows the five test identities and the administrator account. It is separate from the page-level reader list.', 'Administrator view'),
        ),
        "proof": "Show the named viewer and author separately. Don’t use the admin session to stand in for commercial reviewer (Morgan)’s protected viewer check.",
        "code": "verify",
    },
}
