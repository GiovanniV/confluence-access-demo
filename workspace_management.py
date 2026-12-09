"""Oxalis §2.3–2.4: space access and a single-reader synthetic page."""

# I explain three decisions separately: who can enter each space, what roles they have there, and
# who can see a specific page. I don't treat a successful create response as evidence that the
# audience is right; I inspect the grants and, for the commercial brief, verify the reader list
# before publishing the content.
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4
import struct
import zlib

from confluence import SetupError
from group_management import query, SLOTS
from release_scenario import PAGE_TITLE, review_storage

V1 = "/wiki/rest/api"
V2 = "/wiki/api/v2"
# These are the two intended exercise spaces. The same four standard users have different rights in each.
SPACES = {"OXCOLLAB": "Collaborative Workspace", "OXRESTRICT": "Restricted Workspace"}
MARKER = "Oxalis take-home demo: isolated synthetic workspace"
PAGE = PAGE_TITLE
PAGE_LEDGER = Path(".oxalis-page.local")
IMAGE = "cr-017-decision-path.png"
# The offline matrix describes the intended design; it is not a claim about every live account.
PEOPLE = (
    ("admin-user", "Giovanni", "Site Steward", "Default administrator", "Only administrator", "Not on allowlist"),
    ("user-1", "Avery", "Workspace Lead", "Space administrator", "Read only", "Denied"),
    ("user-2", "Morgan", "Design Reviewer", "Read and write", "Read only", "Only intended reader"),
    ("user-3", "Riley", "Content Author", "Read and write", "Read only", "Denied"),
    ("user-4", "Casey", "QA Reviewer", "Read and write", "Read only", "Denied"),
)
# These operations are the legacy counterpart to role-based grants, not interchangeable with content restrictions.
READ = ("read", "space")
WRITE = ("create", "page")
ADMIN = ("administer", "space")
ROLE = "Oxalis Read Only"


def rows(client, path, **params):
    # I read all pages of a collection before making a decision about existing permissions.
    # What this does: I collect result rows across the available pages of an API response.
    # Why I chose it: A single page of matches is not enough to decide that a space or permission is
    # missing.
    cursor = None
    seen = set()
    for _ in range(100):
        request = query(path, **params, cursor=cursor) if cursor else query(path, **params) if params else path
        data = client._api(request)
        results, links = data.get("results"), data.get("_links", {})
        if not isinstance(results, list) or any(not isinstance(x, dict) for x in results) or not isinstance(links, dict):
            raise SetupError("Unexpected paginated response. Stopping.")
        yield from results
        link = links.get("next")
        if not link:
            return
        # I retain only the next cursor, not the supplied URL, and reject a cursor that would repeat the same response.
        cursor = parse_qs(urlsplit(link).query).get("cursor", [None])[0]
        if not cursor or cursor in seen:
            raise SetupError("Could not verify the complete result set.")
        seen.add(cursor)
    raise SetupError("Pagination exceeded its safety limit.")


def number(value):
    # Before placing an ID in a resource path, I reject non-numeric, zero and non-ASCII values.
    # What this does: I check that a workspace identifier has the form this client expects.
    # Why I chose it: I validate identifiers before putting them into a request path, not after
    # sending the request.
    v = str(value)
    if not v.isascii() or not v.isdecimal() or int(v) < 1:
        raise SetupError("Confluence did not return a valid resource ID.")
    return v


def unique(results, purpose):
    # I require exactly one result for named roles and spaces. Picking the first could change the wrong target.
    # What this does: I accept one unambiguous lookup result or report that there is a problem.
    # Why I chose it: Picking the first duplicate could apply the right policy to the wrong object.
    result = list(results)
    if len(result) != 1 or not result[0].get("id"):
        raise SetupError(f"Could not identify exactly one {purpose}. No guessed assignment.")
    return result[0]


def lookup_space(client, key):
    # I identify an existing demo space by key, display name and a marker I control.
    # What this does: I find the intended workspace by its exercise key and validate the returned
    # match.
    # Why I chose it: I use a stable key instead of assuming the title is unique or that a new
    # workspace must be created on every run.
    options = list(rows(client, f"{V2}/spaces", keys=key, **{"description-format":"plain"}))
    if not options:
        return None
    space = unique(options, "space for the exercise key")
    desc = space.get("description", {})
    text = desc.get("plain", {}).get("value") if isinstance(desc, dict) else None
    if not text and isinstance(desc, dict):
        text = desc.get("value")
    # A matching key on its own is not authorization to overwrite someone else's space.
    if space.get("key") != key or space.get("name") != SPACES[key] or text != MARKER:
        raise SetupError("A space already uses that key without the exercise marker. It was not changed.")
    return number(space["id"])


def read_only_role(client, viewer, roles, apply):
    # I derive the narrow read-only role from the tenant's permission catalog. The built-in Viewer can be broader.
    # What this does: I identify an appropriate read-only role before assigning it in the restricted
    # space.
    # Why I chose it: A role that can comment or change content isn't the role I'm demonstrating,
    # even if its name sounds close enough.
    view_set = set(viewer.get("spacePermissions") or [])
    catalog = {p["id"]: p for p in rows(client, f"{V2}/space-permissions") if p.get("id")}
    view_labels = {"view", "view space", "view content", "view space and its content", "view space and content", "read"}
    roots = [i for i in view_set if catalog.get(i, {}).get("displayName", "").strip().casefold() in view_labels]
    if len(roots) != 1:
        raise SetupError("Could not identify the tenant’s pure View permission. Do not substitute Viewer, which can comment.")
    expected = set(roots)
    # I resolve required permissions transitively, but refuse any prerequisite outside the read-only set.
    pending = list(roots)
    while pending:
        for dep in catalog[pending.pop()].get("requiredPermissionIds") or []:
            if dep not in catalog or dep not in view_set:
                raise SetupError("Unknown prerequisite for the read-only role.")
            if dep not in expected:
                if catalog[dep].get("displayName", "").strip().casefold() not in view_labels:
                    raise SetupError("Review the requested read-only role prerequisite before applying.")
                expected.add(dep)
                pending.append(dep)
    # Readback mode never creates a role; it records that the expected role could not be found.
    existing = [r for r in roles if r.get("name") == ROLE]
    if not existing and not apply:
        return None
    role = unique(existing, "Oxalis read-only role") if existing else client._api(f"{V2}/space-roles", {
        "name": ROLE, "description": "Oxalis demo: view only; no editing, commenting or administration.",
        "spacePermissions": sorted(expected),
    })
    # I do not assign a role until its returned capability set exactly matches the intended read-only set.
    if not role.get("id") or set(role.get("spacePermissions") or []) != expected:
        raise SetupError("The Oxalis read-only role has unexpected capabilities. It was not assigned.")
    return str(role["id"])


# I validate the sandbox and roster before selecting the permission model. Both branches must enforce the same exercise matrix.
def configure_spaces(client, roster, *, apply=False):
    # What this does: I check the tenant’s permission model, look up both spaces, and inspect or
    # apply the intended assignments.
    # Why I chose it: A space should start private rather than rely on a broad default. I stop when I
    # can't establish which permission model is active instead of guessing.
    admin = client.config.admin_account_id
    if set(roster) != set(SLOTS) or len(set(roster.values())) != 4 or admin in roster.values():
        raise SetupError("An administrator and four distinct standard accounts are required.")
    client.verify()
    # I stop during a role-model transition rather than mixing legacy permissions and role grants.
    mode = client._api(f"{V2}/space-role-mode").get("mode")
    if mode == "ROLES_TRANSITION":
        raise SetupError("This site is transitioning to space roles. Review both access layers before applying; no workspace writes.")
    if mode not in {"PRE_ROLES", "ROLES"}:
        raise SetupError("Unrecognized Confluence space-role mode; no workspace writes.")
    spaces = {key: lookup_space(client, key) for key in SPACES}
    role_mode = mode != "PRE_ROLES"
    roles = {}
    # I look up system roles from this tenant rather than hard-coding role IDs from another site.
    if role_mode:
        available = list(rows(client, f"{V2}/space-roles"))
        for name in ("Admin", "Collaborator", "Viewer"):
            r = unique((x for x in available if x.get("type") == "SYSTEM" and x.get("name") == name), f"system role {name}")
            roles[name] = r
        view = read_only_role(client, roles["Viewer"], available, apply)
    else:
        view = None
    outcomes = {}
    for key, name in SPACES.items():
        space_id = spaces[key]
        # A missing space is a readback outcome; only explicit apply can create it.
        if not space_id and not apply:
            outcomes[key] = (None, False)
            continue
        # I start with a private space. The creator retains administration; standard grants come next.
        if not space_id:
            if role_mode:
                result = client._api(f"{V2}/spaces", {"key":key, "name":name,
                    "description":{"representation":"plain","value":MARKER}, "createPrivateSpace":True,
                    "roleAssignments":[{"principal":{"principalType":"USER","principalId":admin},
                                        "roleId":str(roles["Admin"]["id"])}]})
            else:
                result = client._api(f"{V1}/space/_private", {"key":key, "name":name,
                    "description":{"plain":{"representation":"plain","value":MARKER}}})
            # I validate the create response before using the new ID in any follow-up permission request.
            if result.get("key") != key or result.get("name") != name:
                raise SetupError("Created space identity was not confirmed. Check Confluence before retrying.")
            space_id = number(result.get("id"))
        # Avery administers Collaborative; the other three contribute there. Restricted remains read-only for all four.
        collab = key == "OXCOLLAB"
        if role_mode:
            admin_id, collab_id = str(roles["Admin"]["id"]), str(roles["Collaborator"]["id"])
            wanted = {admin: admin_id, **{account: (admin_id if slot == "user-1" else collab_id) if collab else view for slot, account in roster.items()}}
            if view is None and not collab:
                outcomes[key] = (space_id, False)
                continue
            verified = role_assignments(client, space_id, wanted, admin, apply)
        else:
            wanted = {account: ({READ, WRITE, ADMIN} if slot == "user-1" else {READ, WRITE}) if collab else {READ} for slot, account in roster.items()}
            verified = legacy_assignments(client, key, space_id, wanted, admin, apply)
        # I keep existence and verified access separate; a resource ID alone does not prove the policy.
        outcomes[key] = (space_id, verified)
    return outcomes


def role_assignments(client, space_id, want, admin, apply):
    # I compare the direct assignment matrix. Unexpected users, groups, app grants, or differing roles need manual review.
    # What this does: I compare modern space-role assignments with the expected accounts and add only
    # missing, approved grants on apply.
    # Why I chose it: I read them back because an API write response alone doesn't prove the whole
    # matrix matches.
    path = f"{V2}/spaces/{space_id}/role-assignments"
    def inspect():
        found = {}
        for row in rows(client, path):
            p = row.get("principal", {})
            account = p.get("principalId")
            if p.get("principalType") != "USER" or account not in want or account in found or not row.get("roleId"):
                raise SetupError("Unexpected user, group, or broad role assignment. Nothing was automatically removed.")
            found[account] = str(row["roleId"])
        # I retain and verify the creator's administration. I never use reconciliation to silently replace it.
        if found.get(admin) != want[admin]:
            raise SetupError("Creator’s existing admin role could not be confirmed. It was not overwritten.")
        if any(want[a] != r for a,r in found.items()):
            raise SetupError("An existing exercise role differs from the matrix. Review the space before applying.")
        return found
    current = inspect()
    # After verifying existing rows, I send only missing user assignments and read everything back.
    if apply and current != want:
        changes = [{"principal":{"principalType":"USER","principalId":a},"roleId":r} for a,r in want.items() if a not in current]
        client._api(path, changes)
        current = inspect()
    return current == want


# Older tenants express permissions as operation/target pairs rather than space role IDs.
def legacy_assignments(client, key, space_id, want, admin, apply):
    # What this does: I perform the corresponding permission comparison for the legacy model.
    # Why I chose it: I keep the same expected outcome across API versions rather than treating a
    # different endpoint as a different access policy.
    def inspect():
        found = {i:set() for i in (admin,*want)}
        for row in rows(client, f"{V2}/spaces/{space_id}/permissions"):
            p, action = row.get("principal", {}), row.get("operation", {})
            user = p.get("id")
            if p.get("type") != "user" or user not in found:
                raise SetupError("Space contains an unexpected user, group, or anonymous grant.")
            found[user].add((action.get("key"),action.get("targetType")))
        # I verify the creator has administration and view access before filling in standard-user grants.
        if ADMIN not in found[admin] or READ not in found[admin]:
            raise SetupError("Creator’s default admin access could not be confirmed.")
        if any(not found[u].issubset(expected) for u,expected in want.items()):
            raise SetupError("Unexpected extra permission for a demo user. Nothing was automatically removed.")
        return found
    current = inspect()
    # I add missing operation pairs only. An unexpectedly broad matrix requires an explicit human decision.
    if apply:
        for user, expected in want.items():
            for op,target in sorted(expected - current[user]):
                client._api(f"{V1}/space/{key}/permission", {"subject":{"type":"user","identifier":user},
                    "operation":{"key":op,"target":target}})
        current = inspect()
    return all(current[u] == expected for u,expected in want.items())


def diagram():
    # I generate a small synthetic PNG locally so the embedded asset does not depend on a remote image or real customer material.
    # Self-contained visual: observation → owner decision → acceptance evidence.
    # What this does: I generate the synthetic decision-path PNG embedded in the commercial review.
    # Why I chose it: The assignment asks for an image, and this one explains the decision without
    # publishing a genuine customer artifact.
    w, h = 600, 184
    rgba = bytearray(bytes([19,31,49]) * w * h)
    # Each rectangle draws the same RGB run across its rows; the canvas contains no external content.
    def rect(x,y,width,height,color):
        # What this does: I paint one rectangular part of the drawing into the pixel data.
        # Why I chose it: Small drawing operations keep the illustration reproducible without adding
        # an imaging dependency to the demo.
        rgb = bytes(color) * width
        for dy in range(y,y+height):
            begin = (dy*w+x)*3
            rgba[begin:begin+width*3] = rgb
    # The three panels represent the inspection, owner decision, and acceptance evidence.
    colors = ((133,243,210),(114,167,252),(248,196,119))
    for i,color in enumerate(colors):
        x = 35+188*i
        rect(x,30,154,124,color)
        rect(x+4,34,146,116,(28,46,69))
        if i<2:
            rect(x+158,88,24,8,(169,191,223))
        for n in range((4,3,1)[i]):
            rect(x+25+27*n,73,17,17,color)
            rect(x+21+27*n,98,25,12,color)
    # A PNG chunk consists of a length, type, data and CRC; the scanlines use filter type zero.
    def chunk(kind,data):
        # What this does: I build a PNG chunk with its length, type, data, and checksum.
        # Why I chose it: That gives me a self-contained attachment the panel can open even when no
        # source artwork is present.
        return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xFFFFFFFF)
    raw = b"".join(b"\0"+rgba[y*w*3:(y+1)*w*3] for y in range(h))
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b"")


# I require one readable restriction object, complete user/group lists, exact account IDs, and no group grants.
def exact_readers(response, allowed):
    # What this does: I compare the returned reader information with the intended audience.
    # Why I chose it: I don't treat a vaguely successful page update as evidence that only the
    # expected people are on the restriction.
    items = response.get("results")
    if not isinstance(items, list) or len([r for r in items if r.get("operation") == "read"]) != 1:
        return False
    read = next(r for r in items if r.get("operation") == "read").get("restrictions", {})
    users, groups = read.get("user", {}), read.get("group", {})
    for item in (users, groups):
        if not isinstance(item.get("results"),list) or item.get("_links", {}).get("next") or item.get("totalSize", len(item["results"])) != len(item["results"]):
            return False
    # Length plus set equality catches duplicate rows and prevents a partial list from satisfying the allowlist.
    actual = [u.get("accountId") for u in users["results"]]
    return len(actual) == len(allowed) and set(actual) == allowed and not groups["results"]


# This is a read restriction payload. Page editing and administrator recovery are separate controls.
def read_policy(accounts):
    # What this does: I turn the intended account IDs into the read-restriction request body.
    # Why I chose it: The IDs, not names or the roster display, are what the API uses to bind the
    # page restriction.
    return {"results":[{"operation":"read","restrictions":{
        "user":{"results":[{"accountId":account} for account in accounts]},"group":{"results":[]}}}]}


def create_page(client, space_id, viewer, *, ledger=PAGE_LEDGER):
    # I keep the creation identity separate from the intended standard reader and guard against a duplicate publication.
    # What this does: I stage a new page, check the staging audience, attach and embed the diagram,
    # publish a new version, then verify the final reader list.
    # Why I chose it: I postpone adding the actual content until the staging audience is verified. If
    # the request is interrupted, I inspect the page and local record before creating another copy.
    author = client.config.admin_account_id
    if not viewer or viewer == author:
        raise SetupError("Choose a standard reader distinct from the provisioning administrator.")
    if ledger.exists():
        raise SetupError("This checkout already started a demo page. Check the recorded page ID before creating another.")
    existing = [p for p in rows(client, f"{V2}/spaces/{space_id}/pages", title=PAGE) if p.get("title") == PAGE]
    if existing:
        raise SetupError("A visible page already has the demo title. Check it manually to avoid changing or duplicating it.")
    # Reserve this run even if a network timeout leaves creation ambiguous.
    try:
        with ledger.open("x") as file:
            file.write("Unconfirmed page creation; inspect Confluence before retrying.\n")
    except OSError:
        raise SetupError("Could not reserve the page record; no page request sent.") from None
    # I create a harmless placeholder before attaching the fictional content. That keeps the staging window safe.
    plain = "<p>Synthetic Oxalis exercise. No customer data.</p>"
    new = client._api(f"{V2}/pages", {"spaceId":space_id,"status":"current","title":PAGE,
        "body":{"representation":"storage","value":plain}})
    page_id = number(new.get("id"))
    ledger.write_text(page_id + "\n")
    if new.get("title") != PAGE or str(new.get("spaceId")) != space_id:
        raise SetupError("Page creation could not be verified. Inspect the test site before retrying.")
    try:
        # I stage the exact reader list and independently GET it before inserting the review body or attachment.
        path = f"{V1}/content/{page_id}/restriction"
        stage = {author, viewer}
        client._request(path, read_policy((author, viewer)), method="PUT")
        live_access = client._api(query(path, expand="restrictions.user,restrictions.group"))
        if not exact_readers(live_access, stage):
            raise SetupError("Staging reader list did not confirm the author and Morgan only. No review content was written.")
        # I encode a multipart PNG upload with an explicit boundary; this is the only place the app sends binary content.
        boundary = uuid4().hex
        head = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{IMAGE}"\r\n'
                'Content-Type: image/png\r\n\r\n').encode()
        raw = head + diagram() + f"\r\n--{boundary}--\r\n".encode()
        attachments = client._request(f"{V1}/content/{page_id}/child/attachment", raw=raw,
            headers={"Content-Type":f"multipart/form-data; boundary={boundary}","X-Atlassian-Token":"nocheck"})
        if [a.get("title") for a in attachments.get("results", [])] != [IMAGE]:
            raise SetupError("The PNG attachment was not confirmed.")
        # I version the body update and validate the returned version before changing the final read policy.
        version = new.get("version", {}).get("number")
        if type(version) is not int or version < 1:
            raise SetupError("The page version could not be confirmed.")
        html = review_storage(IMAGE)
        saved = client._request(f"{V2}/pages/{page_id}", {"id":page_id,"status":"current","title":PAGE,
            "body":{"representation":"storage","value":html},"version":{"number":version+1}}, method="PUT")
        if str(saved.get("id")) != page_id or saved.get("version", {}).get("number") != version+1:
            raise SetupError("Versioned page update was not confirmed.")
        # I narrow the direct reader list to the configured reviewer. The demo's live browser sessions are separate evidence.
        data = client._request(path, read_policy((viewer,)), method="PUT")
        if not exact_readers(data, {viewer}):
            raise SetupError("The API response did not confirm the one-user allowlist. Check through the viewer session.")
    # If anything is uncertain after creation, I report the existing page ID and avoid a blind retry.
    except SetupError as error:
        raise SetupError(f"Page ID {page_id}: {error} Inspect this synthetic page before attempting another create.") from None
    return page_id
