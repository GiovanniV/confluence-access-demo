"""Cascadia Belle story and access maps for the screen-share walkthrough.

I separate the work sequence from the permissions structure. Both maps use
the same fictional evidence and validated live destinations, but neither map
assigns a role or tests access."""

# I use the map to answer two questions in order: did the exercise cover its required pieces, and
# what does that setup buy a real team? Both maps reuse the same sandbox links and source
# excerpts. Moving a beacon on screen does not move a permission in Confluence.

# order, title, visual category, 3D position, presenter cue, evidence boundary, local links
# I place these stops along the handoff from the first inspection finding through acceptance and proof.
NODES = {
    "inspection": (
        "01", "Inspection finding", "local", (-2.66, 1.05, -.18),
        "During North Pier Shipyard’s scheduled refit for fictional customer Bluewater Ferry Lines, QA inspector (Casey) finds a mounting discrepancy on the Cascadia Belle. The unexpected work is put on hold; the unaffected work continues.",
        "Story context · synthetic inspection evidence, not a customer record.",
        (("Presenter brief", "/presentation"),),
    ),
    "desk": (
        "02", "Refit control desk", "space", (0, 1.12, .25),
        "The workspace lead (Avery) routes the owner’s decision and the shift brief editor (Riley) records what is on hold. The shared control desk carries the next action and owner, not the private cost options.",
        "Live source · the Control Desk opens in Confluence when configured.",
        (("Collaborative role setup", "/technical#spaces"),),
    ),
    "evidence": (
        "03", "QA & shift handoff", "space", (2.66, 1.05, -.22),
        "The QA inspector (Casey) records two passed checks and the open handoff in QA-029. The shift brief editor (Riley) uses SHIFT-04 to tell the next crew what they can keep doing without forwarding the commercial estimate.",
        "Live source · these two shared pages show evidence and handoff.",
        (("Choose an account to test", "/accounts"),),
    ),
    "review": (
        "04", "CR-017 review", "proof", (2.66, -1.08, .20),
        "The owner decision weighs whether to approve revised scope or defer it. The commercial reviewer (Morgan) reads the review and decision-path diagram. The site administrator (Giovanni) retains author access; standard readers do not get access by being contributors elsewhere.",
        "Reported live test · Commercial reviewer (Morgan) could read, site administrator (Giovanni) could edit, and workspace lead (Avery), shift brief editor (Riley), and QA inspector (Casey) were denied. Observed in separate signed-in Chrome profiles.",
        (("Page restriction implementation", "/code/page"),),
    ),
    "acceptance": (
        "05", "Acceptance on hold", "proof", (0, -1.12, -.20),
        "Keep the acceptance record on hold until the owner decision and matching QA evidence are available. The intended role policy is read-only for standard accounts; do not infer edit denial from a visible page link.",
        "Dec 9 page check · the QA inspector read the register and was offered a request to edit.",
        (("Restricted role setup", "/technical#spaces"),),
    ),
    "proof": (
        "06", "Same-link proof", "identity", (-2.66, -1.05, .24),
        "Each identity opened the identical CR-017 page in a separate Chrome profile. The shift brief was then checked separately using the shift brief editor account (Riley).",
        "Flask is the presenter, not an identity switch. Confluence enforces the outcome.",
        (("Open the five-account checklist", "/accounts"), ("Run the live access comparison", "/proof")),
    ),
}
# Each edge gives the next reason to advance. I distinguish the work flow, permission boundaries, and proof.
EDGES = (
    ("inspection", "desk", "record the discrepancy and hold", "flow"),
    ("desk", "evidence", "hand off the shared operational record", "flow"),
    ("evidence", "review", "route the commercial decision separately", "permission"),
    ("review", "acceptance", "keep acceptance on hold until the decision and QA evidence match", "permission"),
    ("acceptance", "proof", "compare the effective permissions under real accounts", "proof"),
)
# I reference only the validated local link map. A public clone can still render the story offline.
DESTINATIONS = {
    "inspection": (("Open QA-029 evidence in Confluence", "qa"),),
    "desk": (("Open the live control desk", "desk"),),
    "evidence": (("Open QA-029 inspector evidence", "qa"), ("Open SHIFT-04 shift brief", "shift")),
    "review": (("Open the live CR-017 review", "review"),),
    "acceptance": (("Open the live acceptance register", "acceptance"),),
    "proof": (("Use the identical CR-017 link", "review"), ("Compare with the shared shift brief", "shift")),
}


# I lead with the assignment: sandbox, accounts and group, space policies, then a restricted page.
ACCESS = {
    "site": ("01", "Confluence test site", "identity", (0, 2, .2),
             "One administrator and four standard demo users. Confluence checks the actual signed-in account, not the role label shown in Flask.",
             "Account identities are exercised in separate Chrome profiles.", (("Open the accounts checklist", "/accounts"), ("Check the refit team roster", "/technical#group"))),
    "roster": ("02", "Standard-user group", "identity", (2.10, 2, .10),
               "All four standard accounts are members. The site administrator (Giovanni) is excluded.",
               "The roster was checked in Atlassian Admin. A roster entry does not grant access to either space.",
               (("User and group setup", "/technical#group"), ("Five-account live proof", "/proof"))),
    "collaborative": ("03", "Collaborative Workspace", "space", (-1.95, .78, .16),
                      "The intended policy is workspace lead (Avery) as space administrator, with commercial reviewer (Morgan), shift brief editor (Riley), and QA inspector (Casey) as read/write contributors. A separate restriction can still narrow access to a particular page.",
                      "The shift brief editor (Riley) opened the shared brief in Edit.", (("Review the workspace setup", "/technical#spaces"),)),
    "restricted": ("04", "Restricted Workspace", "proof", (2.05, .78, .16),
                   "Only the site administrator (Giovanni) is the designated space administrator. The four standard accounts are intended to be read-only here.",
                   "Space policy, not proof of every account’s effective permissions.", (("Review the workspace setup", "/technical#spaces"),)),
    "shared": ("05", "Shared refit pages", "local", (-2.77, -.56, -.2),
               "The control desk, QA-029, and SHIFT-04 let the crew coordinate the refit without needing the commercial review.",
               "Open the source pages in Confluence when configured.", ()),
    "private": ("06", "Private CR-017 review", "proof", (-1.28, -1.65, .1),
                "CR-017 is inside the Collaborative Workspace but has its own page restriction. The commercial reviewer (Morgan) was the named viewer; site administrator (Giovanni) retained direct author edit access.",
                "Reported live: Commercial reviewer (Morgan) read it; workspace lead (Avery), shift brief editor (Riley), and QA inspector (Casey) were denied using the same URL.", (("Compare all five accounts on the same URL", "/proof"),)),
    "register": ("07", "Acceptance register", "proof", (2.05, -1.65, -.1),
                 "The release remains on hold while the owner decision is open. The QA inspector could read the register.",
                 "Dec 9 signed-in page check: the direct edit link returned to the register with “Ask to edit this content?” The full workspace matrix is pending.", (("Open the live access comparison", "/proof"),)),
}
# These links explain the relationship between layers. They do not imply one page inherits unrestricted access from a space.
ACCESS_EDGES = (
    ("site", "roster", "four standard members; administrator excluded", "membership"),
    ("site", "collaborative", "create a shared space", "flow"),
    ("site", "restricted", "create an administrator-managed space", "permission"),
    ("collaborative", "shared", "crew shares operational pages", "flow"),
    ("collaborative", "private", "restrict this page separately from the space", "permission"),
    ("restricted", "register", "verify read without edit", "proof"),
)
# I list only useful live evidence for each permission stop; unsupported or missing links disappear.
ACCESS_DESTINATIONS = {
    "collaborative": (("Open the live refit control desk", "desk"),),
    "shared": (("Open the live control desk", "desk"), ("Open QA-029", "qa"), ("Open SHIFT-04", "shift")),
    "private": (("Open the live CR-017 review", "review"),),
    "register": (("Open the live acceptance register", "acceptance"),),
}


# Concise chart labels plus a first-person narrative and supporting evidence.
PRESENTER = {
    'inspection': ('Find the change', 'QA inspector (Casey)', 'QA-029 · Work on hold',
        'The qa inspector (Casey) found a mounting discrepancy during the scheduled refit. I kept the hold limited to the affected work so the rest of the crew could continue.',
        'QA-029 records two passed checks and one unresolved handoff. That handoff is what keeps the changed work on hold.', '/constellation?view=access#shared'),
    'desk': ('Assign the decision', 'Workspace lead (Avery)', 'One owner · Clear next action',
        'I gave the crew one shared place to track the hold and the next decision without exposing the commercial estimate.',
        'The control desk names workspace lead (Avery) as the handoff owner and separates the affected work from work that can proceed.', '/constellation?view=access#collaborative'),
    'evidence': ('Brief the next shift', 'QA inspector (Casey) and shift brief editor (Riley)', 'QA-029 → SHIFT-04',
        'The QA inspector records the evidence. The shift brief editor uses it to brief the next shift.',
        'QA-029 carries the evidence. SHIFT-04 carries the crew instructions, and the shift brief editor can update it in Confluence.', '/constellation?view=access#shared'),
    'review': ('Review the change', 'Commercial reviewer (Morgan)', 'CR-017 · Restricted page',
        'I separated the commercial decision from the crew’s work instructions. The commercial reviewer (Morgan) can read the revised proposal and diagram; the author can edit it.',
        'The same CR-017 URL opened for the commercial reviewer (Morgan) and was denied for the shift brief editor (Riley). The shift brief remained editable for the shift brief editor (Riley).', '/constellation?view=access#private'),
    'acceptance': ('Hold acceptance', 'Site administrator (Giovanni)', 'Owner decision still open',
        'I kept acceptance on hold while the owner’s decision was open. The register records the disposition, not the day-to-day crew instructions.',
        'The QA inspector could read the register. The direct edit link returned to the register and offered to request access.', '/constellation?view=access#register'),
    'proof': ('Prove who sees what', 'All five accounts · Separate Chrome profiles', 'One URL · Three outcomes',
        'I used the same CR-017 address across independent browser profiles. The signed-in Confluence account was the only thing that changed.',
        'The author had Edit, the commercial reviewer could read, and the other three accounts were denied. The shift brief editor (Riley) could still edit SHIFT-04.', '/constellation?view=access#private'),
    'site': ('Start in the sandbox', 'Site administrator (Giovanni)', '1 admin · 4 standard users',
        'I used a dedicated Atlassian test site with one administrator and four standard accounts. My Flask client verifies the site and caller before reading the shared control desk.',
        'The live REST request imported shared desk version 2. The browser signs in to Confluence separately.', '/technical#run'),
    'roster': ('Verify the four-member group', 'Workspace lead (Avery), commercial reviewer (Morgan), shift brief editor (Riley), QA inspector (Casey) · Standard users', 'Site administrator (Giovanni) excluded',
        'I separated the four project members from the site administrator. This group records the roster; the space and page policies determine access.',
        'I verified membership in Atlassian Admin. The group REST check returned 401 in rehearsal, so the Admin roster and the API check are separate evidence.', '/technical#api-group'),
    'collaborative': ('Allow crew collaboration', 'Workspace lead (Avery) · Intended space administrator', 'Space-level policy',
        'I designed the Collaborative Workspace so the refit team could share evidence and update shift instructions. The commercial review has its own restriction.',
        'The shift brief editor (Riley) opened SHIFT-04 in Edit. The workspace lead (Avery) is the intended workspace lead; effective space administration is a separate check.', '/constellation?view=ferry#desk'),
    'restricted': ('Protect the register', 'Site administrator (Giovanni) · Intended space administrator', 'Space-level read-only policy',
        'I separated the acceptance register from day-to-day collaboration so that standard users could read it without changing it.',
        'The intended space policy reserves administration for site administrator (Giovanni). The plan and effective access are checked separately.', '/constellation?view=ferry#acceptance'),
    'shared': ('Share operational pages', 'QA inspector (Casey) and shift brief editor (Riley)', 'Control desk · QA-029 · SHIFT-04',
        'I kept the control desk, inspection evidence, and shift brief available to the people coordinating the refit.',
        'The shift brief editor (Riley) could open the shared brief in Edit. The crew did not need access to the commercial proposal to continue.', '/constellation?view=ferry#evidence'),
    'private': ('Restrict just CR-017', 'Commercial reviewer (Morgan) and review author (Giovanni)', 'Page-level restriction',
        'I narrowed access on CR-017 without locking down the whole Collaborative Workspace.',
        'The commercial reviewer (Morgan) was the only standard reader in the live test. Site administrator (Giovanni) retained author Edit; workspace lead (Avery), shift brief editor (Riley), and QA inspector (Casey) were denied.', '/constellation?view=ferry#proof'),
    'register': ('Verify read without edit', 'QA inspector (Casey) · Standard user', 'Dec 9 page check · Read only observed',
        'I separated acceptance from the crew’s editable work. The owner’s open decision keeps the release on hold.',
        'The QA inspector read the hold decision. The direct edit link returned to the register with “Ask to edit this content?”', '/constellation?view=ferry#acceptance'),
}
# What this does: pair every ferry stop with a question, owner, decision, and proof.
# Why I chose it: permissions are easier to explain after the panel knows what decision
# is being made and what record should show it. Do not turn a pending decision into a fact.
FERRY_DECISIONS = {
    "inspection": {
        "question": "Does the as-found mounting condition match the bid drawing?",
        "owner": "QA inspector (Casey)",
        "decision": "Record the discrepancy as QA-029. Hold the affected boarding work; keep unaffected work moving.",
        "show": "Open QA-029 in Confluence. Point to the two checks that passed and the unresolved handoff.",
    },
    "desk": {
        "question": "Who moves the scope change forward without exposing the commercial details?",
        "owner": "Workspace lead (Avery)",
        "decision": "Route the issue to the owner and keep the hold boundary and next action on the shared control desk. Leave pricing in CR-017.",
        "show": "Open the shared control desk. Identify who owns the handoff, what is on hold, and what the crew can still do.",
    },
    "evidence": {
        "question": "What does the next shift need to know before starting work?",
        "owner": "Shift brief editor (Riley), using the QA inspector’s evidence",
        "decision": "Use SHIFT-04 to communicate what can proceed and what must wait. Reference the inspection without copying the proposal.",
        "show": "Open SHIFT-04 as the shift brief editor (Riley) and show Edit. That is collaboration on the shared record, not access to the restricted review.",
    },
    "review": {
        "question": "Should the owner approve the revised scope or defer the changed work?",
        "owner": "Business owner decides · Commercial reviewer (Morgan) reviews",
        "decision": "Keep the decision pending. The commercial reviewer (Morgan) reads the proposal and decision diagram; site administrator (Giovanni) retains author Edit. The crew does not need the estimate to continue other work.",
        "show": "Open CR-017 as commercial reviewer (Morgan). Point to the embedded diagram, the $18,400 estimate and one additional shift, and the absence of Edit.",
    },
    "acceptance": {
        "question": "Is there enough evidence to release the changed scope?",
        "owner": "The workspace lead (Avery) routes the owner’s disposition · Site administrator (Giovanni) stewards the register",
        "decision": "Keep acceptance on hold until the owner records a decision and the outstanding QA handoff is resolved. A passed check on its own does not authorize release.",
        "show": "Open the acceptance register as the QA inspector. Show the hold decision, then the request-to-edit message from the direct edit link. The full workspace matrix remains pending.",
    },
    "proof": {
        "question": "Does Confluence enforce different outcomes on the exact same review?",
        "owner": "All five signed-in accounts",
        "decision": "Show author Edit, named read-only access, and each denial against the same CR-017 URL. Reopen SHIFT-04 as the shift brief editor (Riley) to show the denial is specific to the review.",
        "show": "Run the five-account Live Proof, then show the shared brief in the shift brief editor’s profile as a control. The map does not authenticate anyone or perform the test.",
    },
}

# The role summaries describe the work each person does, independent of their CR-017 result.
FERRY_RESPONSIBILITIES = {
    "giovanni": "Keeps the restricted review and acceptance register under the intended controls; demonstrates retained author Edit.",
    "morgan": "Reviews the proposed scope, cost, and decision diagram without changing the commercial record.",
    "riley": "Turns the shared handoff into shift instructions and updates SHIFT-04 without seeing the commercial proposal.",
    "avery": "Routes the owner’s decision and keeps the changed work on hold while other work can continue.",
    "casey": "Records the QA checks and the unresolved handoff without gaining access to the commercial proposal.",
}

# I reuse the same annotated source catalog for both maps so each narrative stop opens the relevant implementation.
CODE_BY_STOP = {
    "inspection": "read", "desk": "flask", "evidence": "write", "review": "page",
    "acceptance": "roles", "proof": "page", "site": "verify", "collaborative": "roles",
    "roster": "group", "restricted": "spaces", "shared": "read", "private": "page", "register": "roles",
}


def model(navigation, repo, view="access", *, source_ref=None):
    # What this does: I choose the requested map and assemble its stops, edges, source locations, and
    # approved evidence links.
    # Why I chose it: I can tell the assignment first and then the ferry story without creating a
    # second access policy. A missing link stays missing, rather than getting invented for the
    # screen.
    """Return one presenter map; live destinations come from validated local configuration."""
    # I open the Confluence requirements first unless the ferry extension is explicitly requested.
    is_access = view != "ferry"
    definitions = ACCESS if is_access else NODES
    edges = ACCESS_EDGES if is_access else EDGES
    destinations = ACCESS_DESTINATIONS if is_access else DESTINATIONS
    story = navigation.get("story", {})
    items = {}
    for key, (order, label, layer, point, explanation, evidence, shortcuts) in definitions.items():
        # I expose only destinations already validated by the route and omit unconfigured sandbox pages.
        actions = [
            {"label": text, "url": story[slug], "external": True}
            for text, slug in destinations.get(key, ())
            if story.get(slug)
        ]
        group_url = navigation.get("links", {}).get("refit_group")
        if key == "roster" and group_url:
            actions.append({"label": "Open the live Members tab", "url": group_url, "external": True})
        actions.extend({"label": text, "url": url, "external": False} for text, url in shortcuts)
        short, actor, artifact, narrative, detail, alternate = PRESENTER[key]
        # I keep the local explanation and, when configured, the published source location linked from the same step.
        step = CODE_BY_STOP[key]
        actions.append({"label": "Integration code", "url": "/code/" + step, "external": False})
        if source_ref:
            ref = source_ref(step)
            # The filename labels the source action, never the story stop itself.
            source_label = ref["label"] + (" · GitHub" if ref["external"] else "")
            actions.append({"label": source_label, "url": ref["url"], "external": ref["external"]})
        # I cross-link from the story to its matching access rule, and use the terminal anchor for the sandbox setup stop.
        alternate_label = {"site": "Terminal demo", "roster": "Group API commands"}.get(
            key, "See it in the ferry story" if is_access else "See the Confluence access layer")
        actions.append({"label": alternate_label, "url": alternate, "external": False})
        items[key] = {
            "short": short, "actor": actor, "artifact": artifact, "narrative": narrative, "detail": detail,
            "order": order, "label": label, "layer": layer, "point": point,
            "explanation": explanation, "evidence": evidence, "actions": actions,
            "decision": None if is_access else FERRY_DECISIONS[key],
        }
    # I return the insertion order as the guided route, with coordinates and actions available for exploration.
    return {"nodes": items, "edges": edges, "guide": tuple(definitions), "view": "access" if is_access else "ferry"}
