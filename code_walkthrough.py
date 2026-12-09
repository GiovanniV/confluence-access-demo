"""Presenter cues anchored to source statements instead of fixed line numbers."""
CUES = {
    "verify": (
        ("01", "Check the sandbox first", "I ask Atlassian for the Cloud ID without sending a token. If the ID differs from my dedicated sandbox, I stop before making an authenticated call or changing anything.", 'tenant = self._json(', 'raise SetupError("Cloud ID'),
        ("02", "Verify who is calling", "Then I ask Confluence who the token belongs to and compare the account ID with my expected test administrator. A valid token for another person still fails this check.", 'identity = self._api(CURRENT)', 'raise SetupError("Authenticated account'),
        ("03", "Keep identity and authority separate", "This confirms who is signed in. It does not prove what they can administer. I verify the admin role separately in Atlassian Admin before relying on it.", '"admin_role": "verify separately', None),
    ),
    "rest": (
        ("01", "Send credentials only when needed", "I keep the authorization header behind an explicit flag. That lets the tenant lookup run without the token, while calls that need it use the credential held by the client.", 'if authenticated:', 'headers["Authorization"]'),
        ("02", "Bound the request and response", "A slow or oversized response shouldn’t hang the walkthrough. I cap the time and bytes, and reject a response that isn’t the JSON shape this client expects.", 'with self._opener.open(', 'raise SetupError("Unexpected JSON shape'),
        ("03", "Read back before retrying", "A failed response doesn’t always tell me whether Atlassian applied the change. I surface a short error and check the live state before I retry a write.", 'except HTTPError as exc:', 'Check state before any retry.'),
    ),
    "group": (
        ("01", "Keep the admin out", "I check that the roster has four distinct standard accounts and excludes the administrator. Then I verify the test site and caller before doing anything with the group.", 'if set(mapping) != set(SLOTS)', 'client.verify()'),
        ("02", "Add only who is missing", "I compare the current roster with the expected roster. If I find an unexpected member, I stop rather than silently removing them. On a clean rerun, I only add people who aren’t already there.", 'current = members()', 'if apply and missing:'),
        ("03", "Prove the resulting roster", "After adding members, I ask Atlassian for the roster again. I report success only if it matches all four standard accounts and no one else.", 'current = members()\n    if current == wanted:', 'return "Verified: 4/4'),
    ),
    "spaces": (
        ("01", "Read the site's permission model", "I check whether this tenant uses legacy permissions or space roles. If the tenant is transitioning or the mode is unknown, I stop before any workspace writes rather than guessing.", 'mode = client._api(', 'raise SetupError("Unrecognized Confluence'),
        ("02", "Start private", "I create a new workspace with the site administrator as the starting point. That avoids relying on broader default access. Then I apply only the direct grants this exercise calls for.", 'if not space_id:\n            if role_mode:', '"description":{"plain":{"representation":"plain","value":MARKER}}})'),
        ("03", "Make the two matrices explicit", "In Collaborative, Avery administers and the other standard users can contribute. In Restricted, the four standard users are read-only. I read the assignments back instead of treating the write response as proof.", 'collab = key == "OXCOLLAB"', 'outcomes[key] = (space_id, verified)'),
    ),
    "page": (
        ("01", "Prevent a duplicate on retry", "I reserve a local page record before I send the create request. If the connection drops after Confluence receives it, I inspect the existing page instead of blindly creating a second copy.", '# Reserve this run', 'ledger.write_text(page_id'),
        ("02", "Attach and embed a real image", "I generate the diagram, upload it as a PNG, and reference that attachment in the page body. I check the updated version before moving on to the restriction.", 'attachments = client._request(', 'raise SetupError("Versioned page update'),
        ("03", "Allow one reader, then prove it", "I set Morgan as the only direct reader and confirm the returned list. For the panel, I open the same URL as Morgan and Riley. The API result tells me what was configured; the two sessions tell me what users actually see.", 'path = f"{V1}/content/{page_id}/restriction"', 'raise SetupError("The API response did not confirm'),
    ),
}
