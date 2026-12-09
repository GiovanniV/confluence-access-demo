"""Screen-share navigation and sanitized, time-stamped API readbacks."""
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote
from uuid import UUID
import json
import re

from code_walkthrough import CUES
from confluence import SetupError
from group_management import GROUP, GROUPS, pages
from workspace_management import lookup_space, configure_spaces, SPACES

ROOT = Path(__file__).resolve().parent
STATE = ROOT / ".demo-status.local.json"
SOURCE = {
    "verify": ("confluence.py", "def verify(", 15, "Verify the test tenant and caller"),
    "flask": ("app.py", 'def presenter():', 12, "Flask presenter route"),
    "read": ("presenter_evidence.py", "def fetch_desk(", 19, "Read the shared desk from Confluence"),
    "write": ("presenter_evidence.py", "def write_inspector_event(", 23, "Write an inspector handoff and read it back"),
    "roles": ("workspace_management.py", "def role_assignments(", 23, "Assign and verify workspace roles"),
    "rest": ("confluence.py", "def _json(", 44, "Send a controlled Confluence REST request"),
    "group": ("group_management.py", "def reconcile(", 74, "Reconcile group membership"),
    "spaces": ("workspace_management.py", "def configure_spaces(", 52, "Create private spaces and check permissions"),
    "page": ("workspace_management.py", "def create_page(", 68, "Stage the restriction, then publish CR-017"),
}


def read_json(path):
    try:
        data = json.loads(path.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def tenant():
    data = read_json(ROOT / "config.local.json")
    host = data.get("site", "")
    if not isinstance(host, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*\.atlassian\.net", host):
        return "", ""
    try:
        org = str(UUID(data.get("demo_org_id", "")))
    except (ValueError, TypeError, AttributeError):
        org = ""
    return host, org


def current(site):
    saved = read_json(STATE)
    return saved if site and saved.get("site") == site else {}


def save(site, **updates):
    saved = current(site)
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    saved.update({"site":site, **{k:{**v,"at":stamp} for k,v in updates.items()}})
    with NamedTemporaryFile(mode="w", dir=STATE.parent, prefix=".demo-state-", delete=False) as temp:
        tmp = Path(temp.name)
        try:
            json.dump(saved, temp)
            temp.flush()
            tmp.replace(STATE)
        finally:
            tmp.unlink(missing_ok=True)


def links(site, org):
    if not site:
        return {}
    wiki = f"https://{site}/wiki"
    result = {"home": wiki+"/home", "directory": wiki+"/spaces", "manager": wiki+"/admin/space-manager"}
    if org:
        admin = f"https://admin.atlassian.com/o/{org}"
        result.update(users=admin+"/users",groups=admin+"/groups")
    return result


def view():
    site, org = tenant()
    saved, navigation = current(site), links(site,org)
    if navigation.get("groups"):
        configured = read_json(ROOT / "config.local.json").get("presenter_group_id")
        try:
            group_id = str(UUID(configured))
        except (ValueError, TypeError, AttributeError):
            pass
        else:
            navigation["refit_group"] = f"{navigation['groups']}/{group_id}?tab=members"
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
        elif key in SPACES:
            row["status"] = {"verified":"Space and access verified","present":"Space exists; access not verified","missing":"Not listed at last API check","error":"Could not verify"}.get(state,"Not verified yet")
            if state in {"verified","present"} and site:
                row["url"] = f"https://{site}/wiki/spaces/{key}/overview"
        elif state == "verified":
            page_id = str(record.get("id"))
            if site and re.fullmatch(r"[1-9][0-9]{0,24}",page_id):
                row["status"] = "One direct reader confirmed when published; test both sessions"
                row["url"] = f"https://{site}/wiki/spaces/OXCOLLAB/pages/{page_id}"
    return {"links":navigation, "items":expected}


def group_readback(client, mapping):
    match = [row for row in pages(client,GROUPS) if row.get("name") == GROUP]
    if not match:
        return {"state":"missing"}
    if len(match) != 1 or not isinstance(match[0].get("id"),str) or not match[0]["id"]:
        return {"state":"error"}
    gid = match[0]["id"]
    members = [x.get("accountId") for x in pages(client,f"{GROUPS}/{quote(gid,safe='')}/membersByGroupId")]
    if any(not isinstance(a,str) or not a for a in members):
        return {"state":"error"}
    exact = len(members) == 4 and set(members) == set(mapping.values()) and client.config.admin_account_id not in members
    return {"state":"verified" if exact else "mismatch","id":gid}


def refresh(client,mapping):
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
    """Only accept a GitHub owner/repo and optional full commit SHA."""
    data = read_json(ROOT / "config.local.json")
    slug = data.get("github_repo", "")
    sha = data.get("github_commit", "")
    if not isinstance(slug, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}", slug):
        return {}
    return {"url":"https://github.com/"+slug,
            "sha":sha.lower() if isinstance(sha,str) and re.fullmatch(r"[a-fA-F0-9]{40}",sha) else ""}


def _source_position(step):
    name, needle, _, _ = SOURCE[step]
    path = ROOT / name
    lines = path.read_text().splitlines()
    offset = next(i for i, line in enumerate(lines) if needle in line)
    return path, lines, offset


def _published_source(name, line):
    repo = repository()
    return f"{repo['url']}/blob/{repo['sha']}/{name}#L{line}" if repo.get("sha") else ""


def source_ref(step):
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
    if step not in SOURCE:
        return None
    name, _, length, title = SOURCE[step]
    _, lines, offset = _source_position(step)
    excerpt = lines[offset:offset+length]
    annotations, by_line = [], {}
    for key, title_text, description, first, last in CUES.get(step, ()):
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
    return {"title":title,"file":name,"start":offset+1,"lines":"\n".join(lines[offset:offset+length]),
            "quick_open":f"{name}:{offset+1}","github":github,
            "code":code,"cues":annotations,"step":step}
