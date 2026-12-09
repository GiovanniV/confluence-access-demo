"""Sanitized receipts and line-exact code navigation for the technical demo.

I keep the evidence cache local and tie it to the matching sandbox. The
browser can show a receipt or its code, but neither can stand in for the
signed-in Confluence permissions proof."""

# I want to show what I observed without making the browser an Atlassian client. This module
# translates local receipts and approved destinations into links and status labels. An absent or
# old receipt isn't a new result; a link to Admin isn't a successful REST response.
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote
from uuid import UUID
import ast
import json
import re

from code_walkthrough import CUES, ENGINEERING_EVIDENCE
from confluence import SetupError
from group_management import GROUP, GROUPS, pages
from workspace_management import lookup_space, configure_spaces, SPACES

# I resolve project paths relative to this module so the CLI and Flask routes work regardless of the caller’s working directory.
ROOT = Path(__file__).resolve().parent
STATE = ROOT / ".demo-status.local.json"
# This fixed catalog is the only set of functions I expose. Request values choose a topic, never a filename or line range.
SOURCE = {
    "verify": ("confluence.py", "def verify(", "Verify the test tenant and caller"),
    "flask": ("app.py", 'def presenter():', "Flask presenter route"),
    "read": ("presenter_evidence.py", "def fetch_desk(", "Read the shared desk from Confluence"),
    "write": ("presenter_evidence.py", "def write_inspector_event(", "Write an inspector handoff and read it back"),
    "roles": ("workspace_management.py", "def role_assignments(", "Assign and verify workspace roles"),
    "rest": ("confluence.py", "def _json(", "Send a controlled Confluence REST request"),
    # I reuse the real request boundary for the failure walkthrough, with different presenter cues.
    "errors": ("confluence.py", "def _json(", "Handle Confluence API failures safely"),
    "group": ("group_management.py", "def reconcile(", "Reconcile group membership"),
    "spaces": ("workspace_management.py", "def configure_spaces(", "Create private spaces and check permissions"),
    "page": ("workspace_management.py", "def create_page(", "Stage the restriction, then publish CR-017"),
}


# A fresh checkout can render the walkthrough without receipts or private settings. I accept only a JSON object and fall back when it is absent or malformed.
def read_json(path):
    # What this does: I read a dictionary from a local receipt or configuration file, or fall back if
    # it can't be used.
    # Why I chose it: A public clone should still open the walkthrough. Missing or malformed evidence
    # never turns into a successful check.
    try:
        data = json.loads(path.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


# I validate the dedicated site hostname and organization UUID before constructing navigation links. An invalid organization disables Admin links but not valid Confluence links.
def tenant():
    # What this does: I identify the configured sandbox and optional organization used for presenter
    # links.
    # Why I chose it: Those are navigation parameters, not credentials or proof the viewer can access
    # Atlassian Admin.
    data = read_json(ROOT / "config.local.json")
    host = data.get("site", "")
    if not isinstance(host, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*\.atlassian\.net", host):
        return "", ""
    try:
        org = str(UUID(data.get("demo_org_id", "")))
    except (ValueError, TypeError, AttributeError):
        org = ""
    return host, org


# I refuse to interpret receipts from a different site as proof for the current sandbox.
def current(site):
    # What this does: I select a saved receipt only for the current site.
    # Why I chose it: I don't want yesterday's sandbox to light up today's walkthrough.
    saved = read_json(STATE)
    return saved if site and saved.get("site") == site else {}


# I merge only the checks that just ran and give them a UTC timestamp. Existing records keep their original timestamps.
def save(site, **updates):
    # What this does: I merge an update into a local receipt and replace the file as a unit.
    # Why I chose it: The dashboard shouldn't read an incomplete receipt while the terminal is
    # writing it.
    saved = current(site)
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    saved.update({"site":site, **{k:{**v,"at":stamp} for k,v in updates.items()}})
    # I replace the receipt atomically so the Flask reader does not see a partially written JSON file. The temporary file is placed beside its destination.
    with NamedTemporaryFile(mode="w", dir=STATE.parent, prefix=".demo-state-", delete=False) as temp:
        tmp = Path(temp.name)
        try:
            json.dump(saved, temp)
            temp.flush()
            tmp.replace(STATE)
        finally:
            tmp.unlink(missing_ok=True)


# I build same-sandbox Confluence links and separate Atlassian Admin links; navigation is not a permission grant.
def links(site, org):
    # What this does: I build predictable Admin and Confluence destinations from verified or
    # validated local settings.
    # Why I chose it: The links are shortcuts, not claims that the signed-in account has permission
    # there.
    if not site:
        return {}
    wiki = f"https://{site}/wiki"
    result = {"home": wiki+"/home", "directory": wiki+"/spaces", "manager": wiki+"/admin/space-manager"}
    # I use the exercise’s fixed space keys so the walkthrough can open each live space
    # even when the REST role matrix has not been verified.
    result.update(collaborative=wiki+"/spaces/OXCOLLAB/overview",
                  restricted=wiki+"/spaces/OXRESTRICT/overview")
    if org:
        admin = f"https://admin.atlassian.com/o/{org}"
        result.update(users=admin+"/users",groups=admin+"/groups")
    return result


# I turn local receipts into clear screen-share states and omit links when their identifiers cannot be trusted.
def view():
    # What this does: I assemble display labels, local links and timestamps into the technical page’s
    # evidence model.
    # Why I chose it: I keep steps that still need verification visible instead of presenting blank
    # information as completion.
    site, org = tenant()
    saved, navigation = current(site), links(site,org)
    # I can provide an Admin Members link from validated local configuration without claiming the REST group check passed.
    if navigation.get("groups"):
        configured = read_json(ROOT / "config.local.json").get("presenter_group_id")
        try:
            group_id = str(UUID(configured))
        except (ValueError, TypeError, AttributeError):
            pass
        else:
            navigation["refit_group"] = f"{navigation['groups']}/{group_id}?tab=members"
    # I start with an explicit unverified state. Only a matching receipt can replace it.
    expected = {
        "group": {"status":"Not verified yet"},
        "OXCOLLAB": {"status":"Not verified yet"},
        "OXRESTRICT": {"status":"Not verified yet"},
        "page": {"status":"Not verified yet"},
    }
    for key, row in expected.items():
        record = saved.get(key)
        if not isinstance(record, dict):
            continue
        row["at"] = record.get("at","")
        state = record.get("state")
        if key == "group":
            row["status"] = {"verified":"Four standard members verified","missing":"Not listed at last API check","mismatch":"Membership differs from the plan","error":"Could not verify"}.get(state,"Not verified yet")
            group_id = record.get("id")
            if navigation.get("groups") and isinstance(group_id,str) and re.fullmatch(r"[0-9a-fA-F-]{36}",group_id) and state in {"verified","mismatch"}:
                row["url"] = f"{navigation['groups']}/{group_id}?tab=members"
        # I keep existence distinct from validation of that space’s access matrix.
        elif key in SPACES:
            row["status"] = {"verified":"Space and access verified","present":"Space exists; access not verified","missing":"Not listed at last API check","error":"Could not verify"}.get(state,"Not verified yet")
            if state in {"verified","present"} and site:
                row["url"] = f"https://{site}/wiki/spaces/{key}/overview"
        # The page receipt describes the publication-time readback, not a current result for each signed-in account.
        elif state == "verified":
            page_id = str(record.get("id"))
            if site and re.fullmatch(r"[1-9][0-9]{0,24}",page_id):
                row["status"] = "One direct reader confirmed when published; test both sessions"
                row["url"] = f"https://{site}/wiki/spaces/OXCOLLAB/pages/{page_id}"
    return {"links":navigation, "items":expected}


# I locate the exact group and compare all pages of member results against the four configured accounts, excluding the site administrator.
def group_readback(client, mapping):
    # What this does: I ask for the actual group and membership and compare it with the intended
    # roster.
    # Why I chose it: The Admin Members tab is separately useful, but it doesn't change whether this
    # REST request passed.
    match = [row for row in pages(client,GROUPS) if row.get("name") == GROUP]
    if not match:
        return {"state":"missing"}
    # I cannot prove the roster if the group name is ambiguous or the record has no usable ID.
    if len(match) != 1 or not isinstance(match[0].get("id"),str) or not match[0]["id"]:
        return {"state":"error"}
    gid = match[0]["id"]
    members = [x.get("accountId") for x in pages(client,f"{GROUPS}/{quote(gid,safe='')}/membersByGroupId")]
    if any(not isinstance(a,str) or not a for a in members):
        return {"state":"error"}
    exact = len(members) == 4 and set(members) == set(mapping.values()) and client.config.admin_account_id not in members
    return {"state":"verified" if exact else "mismatch","id":gid}


# I verify the caller first and read the group and space states independently. A failure on one endpoint does not become a successful check on another.
def refresh(client,mapping):
    # What this does: I check the caller and then collect independent group and space results.
    # Why I chose it: A single endpoint failure shouldn't hide other evidence or be swallowed into
    # one broad success label.
    client.verify()
    values = {}
    try:
        values["group"] = group_readback(client,mapping)
    except SetupError:
        values["group"] = {"state":"error"}
    for key in SPACES:
        try:
            values[key] = {"state":"present" if lookup_space(client,key) else "missing"}
        except SetupError:
            values[key] = {"state":"error"}
    # I verify space assignments separately from existence. This is a read-only pass; a mismatch is not automatically corrected.
    if any(values[key]["state"] == "present" for key in SPACES):
        try:
            outcomes = configure_spaces(client,mapping,apply=False)
            for key,(sid,ok) in outcomes.items():
                values[key] = {"state":"verified" if ok else "present" if sid else "missing"}
        except SetupError:
            pass  # Keep independently checked existence, never mark access as passed.
    save(client.config.site, **values)
    return values


def repository():
    # What this does: I validate the repository and full commit used by published source links.
    # Why I chose it: A moving branch or arbitrary link could point the presenter at different code
    # or an unrelated host.
    """Only accept a GitHub owner/repo and optional full commit SHA."""
    data = read_json(ROOT / "config.local.json")
    slug = data.get("github_repo", "")
    sha = data.get("github_commit", "")
    if not isinstance(slug, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}", slug):
        return {}
    return {"url":"https://github.com/"+slug,
            "sha":sha.lower() if isinstance(sha,str) and re.fullmatch(r"[a-fA-F0-9]{40}",sha) else ""}


# I resolve the declaration in the allowlisted file, then use the same starting line for both the display and its source link.
def _source_position(step):
    # What this does: I find the declared function in a file from the fixed source catalog.
    # Why I chose it: When I add comments, the demo should still open the right line without making a
    # browser parameter an input path.
    name, needle, _ = SOURCE[step]
    path = ROOT / name
    lines = path.read_text().splitlines()
    offset = next(i for i, line in enumerate(lines) if needle in line)
    return path, lines, offset


# I include the published commit SHA in each line link so GitHub does not silently move the target when main advances.
def _published_source(name, line=None):
    # What this does: I build an exact file-and-line link from the verified published commit.
    # Why I chose it: That makes the source shown in the panel reproducible even after the main
    # branch moves.
    repo = repository()
    anchor = f"#L{line}" if line is not None else ""
    return f"{repo['url']}/blob/{repo['sha']}/{name}{anchor}" if repo.get("sha") else ""


def source_ref(step):
    # What this does: I return the published GitHub location when pinned or a local excerpt
    # otherwise.
    # Why I chose it: I can still rehearse offline. I won't put up an inaccurate GitHub line just to
    # have a link.
    """Return a pinned GitHub source link, or the local excerpt when offline."""
    if step not in SOURCE:
        return None
    path, _, offset = _source_position(step)
    name = path.relative_to(ROOT).as_posix()
    line = offset + 1
    published = _published_source(name, line)
    return {"label": f"{name}:{line}", "url": published or f"/code/{step}#source-location",
            "external": bool(published)}


def source(step):
    # What this does: I use Python's parsed function bounds to select the excerpt and calculate
    # highlight lines from the note anchors.
    # Why I chose it: I want comments and examples to evolve without exposing the next function or
    # causing a note to highlight unrelated code.
    if step not in SOURCE:
        return None
    name, _, title = SOURCE[step]
    _, lines, offset = _source_position(step)
    # I bound the excerpt to this allowlisted function rather than a fixed
    # line count. Adding comments cannot cut off a cue or expose the next function.
    tree = ast.parse("\n".join(lines))
    function = next(node for node in ast.walk(tree)
                    if isinstance(node, ast.FunctionDef) and node.lineno == offset + 1)
    excerpt = lines[offset:function.end_lineno]
    # I match each note to its source anchors, then use the same line map to highlight the excerpt and label the note.
    annotations, by_line = [], {}
    for key, title_text, description, first, last in CUES.get(step, ()):
        # I require consecutive lines for multi-line anchors so similar statements elsewhere cannot become the highlight.
        parts = first.splitlines()
        begin = next((j for j in range(len(excerpt) - len(parts) + 1)
                      if all(part in excerpt[j+k] for k, part in enumerate(parts))), None)
        if begin is None:
            continue
        end = next((j for j in range(begin, len(excerpt)) if last and last in excerpt[j]), begin)
        annotations.append({"key":key,"title":title_text,"description":description,
                            "first":offset+begin+1, "last":offset+end+1})
        for j in range(begin,end+1):
            by_line[j] = key
    code = [{"number":offset+j+1,"text":line,"cue":by_line.get(j,"")} for j,line in enumerate(excerpt)]
    github = _published_source(name, offset + 1)
    # I pin the supporting regression-test link to the same revision as the source excerpt.
    evidence = ENGINEERING_EVIDENCE.get(step)
    test_url = _published_source(evidence["test_file"]) if evidence else ""
    return {"title":title,"file":name,"start":offset+1,"lines":"\n".join(excerpt),
            "quick_open":f"{name}:{offset+1}","github":github,
            "code":code,"cues":annotations,"step":step,"evidence":evidence,"test_url":test_url}
