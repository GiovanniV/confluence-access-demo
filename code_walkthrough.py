"""Speaker annotations for the public integration examples.

I use real source fragments as start and end anchors rather than saving fixed
line numbers. This lets me edit comments without detaching the highlighted
ranges or the GitHub source links from the code they explain."""

# I pair an implementation decision with the exact lines that support it. The presenter note is
# my short answer to “why did you do it that way?”; the highlighted lines are where I ask a
# reviewer to verify my answer. I avoid fixed line numbers so these notes still land on the right
# code after edits.
# Each tuple holds the visual cue number, heading, explanation, first match, and optional last match.
# When an anchor spans lines, I keep the statements consecutive so the highlight is unambiguous.
CUES = {
    # I call out the source of the local configuration, the body we are allowed to render, and the cache boundary.
    "flask": (
        ("01","Keep tenant data local","I load the sandbox link settings from local configuration, not from the browser request.",'local = demo_console.read_json','site = demo_console.tenant()'),
        ("02","Render only the approved readback","The page renders a verified shared-page snapshot. The commercial review is a link, not HTML fetched and served with an admin credential.",'response = app.make_response','evidence=presenter_evidence.snapshot'),
        ("03","Avoid browser caching","This presenter response carries session-adjacent sandbox links, so I send no-store.",'response.headers["Cache-Control"]',None),
    ),
    # I follow the read from the approved page URL through caller verification to an exact response check.
    "read": (
        ("01","Pin the source to the shared workspace","I only read the configured control desk in Collaborative Workspace. This is not a generic page proxy.",'path = urlsplit(url).path','raise SetupError("No approved Collaborative'),
        ("02","Verify the caller and run GET","I check the tenant and expected identity before requesting the page’s storage body with the Confluence Cloud v2 API.",'client.verify()','page = client._api('),
        ("03","Confirm what came back","I verify the published title and page ID before extracting only the expected synthetic excerpts.",'if (str(page.get','return url, page_id'),
    ),
    # I explain how the event ID, incremented version, and a second GET make the handoff verifiable.
    "write": (
        ("01","Prevent duplicate inspection events","I check the synthetic event ID against what’s already on the shared desk. A duplicate stops before any write.",'marker = f"Inspection event','raise SetupError("That event ID'),
        ("02","Write the next version","I escape the event text and PUT the next Confluence page version. The inspector command uses Casey’s own checked identity, not the site admin.",'updated = body','}, method="PUT")'),
        ("03","Read it back before calling it done","I check the write response and fetch again. I don’t report success until the version and event are visible in Confluence.",'if str(output.get','return observed_version'),
    ),
    # I distinguish inspecting a matrix, adding only approved grants, and proving the result by reading it again.
    "roles": (
        ("01","Read the actual space assignments","I inspect Confluence’s current roles before proposing a grant. I stop on unexpected principals or roles rather than silently removing them.",'def inspect():','return found'),
        ("02","Add only the missing grants","I send only the named users and roles that are missing from the approved matrix.",'if apply and current != want:','client._api(path, changes)'),
        ("03","Read back the same matrix","A successful write response isn’t proof that the space now matches the intended roles.",'current = inspect()\n    return current == want','return current == want'),
    ),
    # I separate the cloud tenant, the authenticated identity, and administrative authority.
    "verify": (
        ("01", "Check the sandbox first", "I ask Atlassian for the Cloud ID without sending a token. If the ID differs from my dedicated sandbox, I stop before making an authenticated call or changing anything.", 'tenant = self._json(', 'raise SetupError("Cloud ID'),
        ("02", "Verify who is calling", "Then I ask Confluence who the token belongs to and compare the account ID with my expected test administrator. A valid token for another person still fails this check.", 'identity = self._api(CURRENT)', 'raise SetupError("Authenticated account'),
        ("03", "Keep identity and authority separate", "This confirms who is signed in. It does not prove what they can administer. I verify the admin role separately in Atlassian Admin before relying on it.", '"admin_role": "verify separately', None),
    ),
    # I show the credential, transport, and error boundaries before showing write-oriented examples.
    "rest": (
        ("01", "Send credentials only when needed", "I keep the authorization header behind an explicit flag. That lets the tenant lookup run without the token, while calls that need it use the credential held by the client.", 'if authenticated:', 'headers["Authorization"]'),
        ("02", "Bound the request and response", "A slow or oversized response shouldn’t hang the walkthrough. I cap the time and bytes, and reject a response that isn’t the JSON shape this client expects.", 'with self._opener.open(', 'raise SetupError("Unexpected JSON shape'),
        ("03", "Read back before retrying", "A failed response doesn’t always tell me whether Atlassian applied the change. I surface a short error and check the live state before I retry a write.", 'except HTTPError as exc:', 'Check state before any retry.'),
    ),
    # I use the actual transport function to explain three distinct failure paths.
    "errors": (
        ("01", "Reject untrustworthy data", "I cap the request at 15 seconds and the response body at 1 MiB. A 200 is not enough: I reject invalid JSON and unexpected response types.", "with self._opener.open(", "raise SetupError(\"Unexpected JSON shape"),
        ("02", "Give the operator a useful next step", "I distinguish authentication, missing access, plan entitlement, unavailable endpoints, and throttling. My error includes the status and a next step without exposing the token or upstream response text.", "except HTTPError as exc:", "No automatic retry."),
        ("03", "Treat a lost write response as uncertain", "If the request times out, I don’t know whether Confluence committed it. I read back the page, version, or membership before deciding whether to retry.", "except (URLError, TimeoutError", "Check state before any retry."),
    ),
    # I describe the exact four-member roster and how an unexpected account prevents a silent change.
    "group": (
        ("01", "Keep the admin out", "I check that the roster has four distinct standard accounts and excludes the administrator. Then I verify the test site and caller before doing anything with the group.", 'if set(mapping) != set(SLOTS)', 'client.verify()'),
        ("02", "Add only who is missing", "I compare the current roster with the expected roster. If I find an unexpected member, I stop rather than silently removing them. On a clean rerun, I only add people who aren’t already there.", 'current = members()', 'if apply and missing:'),
        ("03", "Prove the resulting roster", "After adding members, I ask Atlassian for the roster again. I report success only if it matches all four standard accounts and no one else.", 'current = members()\n    if current == wanted:', 'return "Verified: 4/4'),
    ),
    # I explain why the client detects the space permission model before setting either matrix.
    "spaces": (
        ("01", "Read the site's permission model", "I check whether this tenant uses legacy permissions or space roles. If the tenant is transitioning or the mode is unknown, I stop before any workspace writes rather than guessing.", 'mode = client._api(', 'raise SetupError("Unrecognized Confluence'),
        ("02", "Start private", "I create a new workspace with the site administrator as the starting point. That avoids relying on broader default access. Then I apply only the direct grants this exercise calls for.", 'if not space_id:\n            if role_mode:', '"description":{"plain":{"representation":"plain","value":MARKER}}})'),
        ("03", "Make the two matrices explicit", "In Collaborative, Avery administers and the other standard users can contribute. In Restricted, the four standard users are read-only. I read the assignments back instead of treating the write response as proof.", 'collab = key == "OXCOLLAB"', 'outcomes[key] = (space_id, verified)'),
    ),
    # I show why the creation receipt, restricted staging audience, and final reader check happen in this order.
    "page": (
        ("01", "Prevent a duplicate on retry", "I reserve a local page record before I send the create request. If the connection drops after Confluence receives it, I inspect the existing page instead of blindly creating a second copy.", '# Reserve this run', 'ledger.write_text(page_id'),
        ("02", "Attach and embed a real image", "Only after the staging reader list is verified do I attach the CR-017 decision-path PNG and write the review body. I verify the new page version before narrowing the reader list.", 'attachments = client._request(', 'raise SetupError("Versioned page update'),
        ("03", "Allow one reader, then prove it", "I remove the staging author grant, leave Morgan as the only direct reader, and confirm the returned list. For the panel, I open the same URL as Morgan and Riley. The API result tells me what was configured; the two sessions tell me what users actually see.", 'data = client._request(path, read_policy((viewer,)),', 'raise SetupError("The API response did not confirm'),
    ),
}

# I separate the presenter’s main point from the evidence and its limits.
# Everything here is static demo copy, not a fresh result from the test tenant.
ENGINEERING_EVIDENCE = {
    'flask': {
        'title': 'Present the shared evidence without exposing the private review',
        'takeaway': 'Flask tells the story and shows the last verified read. Confluence still decides what the signed-in user can open.',
        'verified': 'The rendered presenter route serves a dated snapshot of approved fields. The commercial review is an outbound link; its body is not copied into Flask.',
        'limit': 'The page is not a live feed and does not prove the current browser identity.',
        'action_label': 'Open the presenter readback',
        'action_url': '/presentation',
        'test_file': 'tests/test_inline_code.py',
    },
    'verify': {
        'title': 'Verify the sandbox and caller before trusting a result',
        'takeaway': 'I check where the request is going and who the token belongs to before I proceed. That tells me who is calling, not what they can administer.',
        'verified': 'The live tenant and caller checks returned 200. Local tests stop the flow when the tenant or caller does not match.',
        'limit': 'A valid caller does not prove a group, space, or user-status request is authorized.',
        'action_label': 'Open the caller check command',
        'action_url': '/technical#api-identity',
        'test_file': 'tests/test_user_management.py',
    },
    'rest': {
        'title': 'Make request failures safe and explainable',
        'takeaway': 'I set limits on the request, keep credentials and upstream error text out of the output, and check current state before retrying a write.',
        'verified': 'Offline tests cover HTTP errors, malformed and oversized replies, the timeout, and redacted diagnostics. The live group and workspace traces showed exactly where the requests stopped.',
        'limit': 'A response or trace is evidence for that request only; it does not turn a failed check into a pass.',
        'action_label': 'Run the offline error rehearsal',
        'action_url': '/technical#terminal-errors',
        'test_file': 'tests/test_redacted_trace.py',
    },
    'read': {
        'title': 'Tie the shared snapshot to a real Confluence version',
        'takeaway': 'I only read the approved control desk. I check which page and version came back, then save just the few fields the panel needs.',
        'verified': 'In rehearsal, the live read imported shared-desk version 2. The presenter shows that capture and its timestamp.',
        'limit': 'The snapshot is not a live feed, and this read did not retrieve the private review or change anything in Atlassian.',
        'action_label': 'Open the captured readback',
        'action_url': '/presentation#desk',
        'test_file': 'tests/test_presenter_writeback.py',
    },
    'write': {
        'title': 'Confirm the handoff after the write',
        'takeaway': 'I use an event ID to avoid duplicates, send the next page version, and read the event back before calling it complete.',
        'verified': 'Local tests verify the versioned update and its readback, including duplicate and wrong-target cases that stop before writing.',
        'limit': 'No live Casey write was confirmed. The terminal walkthrough uses an offline preview; it is not evidence of a Confluence update.',
        'action_label': 'Open the terminal write-preview instructions',
        'action_url': '/technical#run',
        'test_file': 'tests/test_presenter_writeback.py',
    },
    'group': {
        'title': 'Verify who is on the team without assuming page access',
        'takeaway': 'I compare the four approved names against the actual roster. I add only missing members on a confirmed apply and never silently remove unexpected members.',
        'verified': 'Atlassian Admin showed Avery, Morgan, Riley, and Casey in the group, with Giovanni excluded. Local tests cover pagination and reruns.',
        'limit': 'The live group GET returned 401. The Members tab is the live roster evidence, not a passing REST check or proof of page access.',
        'action_label': 'Open the group evidence and commands',
        'action_url': '/technical#api-group',
        'test_file': 'tests/test_group_management.py',
    },
    'roles': {
        'title': 'Separate the intended policy from the live assignments',
        'takeaway': 'I compare the intended roles with the assignments Confluence returns. I apply only missing grants if explicitly requested, then read the assignments back.',
        'verified': 'Both spaces exist, and Riley opened the shared shift brief in Edit. Local tests exercise the permission comparison.',
        'limit': 'The space-role-mode request returned 401 before any assignment check. Avery’s effective space-admin role and Casey’s read-without-Edit check are still unverified.',
        'action_label': 'Open workspace diagnostics',
        'action_url': '/technical#api-spaces',
        'test_file': 'tests/test_workspace_management.py',
    },
    'spaces': {
        'title': 'Check which permission model the tenant uses before provisioning',
        'takeaway': 'I check the permission mode before touching either space. I don’t guess the policy if Confluence won’t tell me which model it uses.',
        'verified': 'Local tests cover the workspace policy across supported modes. The live trace showed the tenant and caller checks passed, then the permission-mode GET returned 401.',
        'limit': 'That trace never reached the assignment reads; it does not verify the full matrix.',
        'action_label': 'Open the workspace plan and trace',
        'action_url': '/technical#api-spaces',
        'test_file': 'tests/test_workspace_management.py',
    },
    'page': {
        'title': 'Prove the restriction with one URL and five accounts',
        'takeaway': 'I keep the review separate from the crew’s work, then open the same link as five people so the signed-in account is the only thing that changes.',
        'verified': 'Morgan read the review and its embedded diagram. Giovanni retained author Edit; Avery, Riley, and Casey were denied.',
        'limit': 'The live result proves one standard reader plus the author, not a literal one-account-only result. The API staging sequence was tested locally.',
        'action_label': 'Open the five-account live proof',
        'action_url': '/proof',
        'test_file': 'tests/test_workspace_management.py',
    },
}
