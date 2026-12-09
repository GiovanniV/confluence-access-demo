"""Readback for one explicitly approved synthetic shared desk; never a generic content proxy."""
from datetime import datetime, timezone
from html.parser import HTMLParser
import json
from html import escape
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

from confluence import SetupError
from release_scenario import playbook_link

TITLE = "M/V Cascadia Belle | Refit control desk"
MARKER = "FICTIONAL CLIENT EXERCISE"
LOCAL = Path(__file__).resolve().parent / ".presenter-desk.local.json"
EXCERPTS = (
    ("Decision gate", r"Decision gate:"),
    ("What changed", r"What changed:"),
    ("Release rule", r"RELEASE RULE\s*:?"),
)


class DeskText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lines = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "iframe", "object"}:
            self.skip += 1
        if not self.skip and tag == "br":
            self.lines.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style", "iframe", "object"} and self.skip:
            self.skip -= 1
        if not self.skip and tag in {"p", "div", "td", "h1", "h2", "h3", "li"}:
            self.lines.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.lines.append(data)


def extract(text):
    if MARKER not in text:
        raise SetupError("The shared demo marker was not found. No content copied.")
    result = {}
    for label, anchor in EXCERPTS:
        match = re.search(anchor + r"[ \t]*([^\n]+)", text)
        if match:
            value = " ".join(match[1].split())
            if value and len(value) <= 600:
                result[label] = value
    if set(result) != {name for name, _ in EXCERPTS}:
        raise SetupError("The expected desk excerpts could not be verified. No content copied.")
    return result


def fetch_desk(client, source_config):
    url = playbook_link(source_config, client.config.site)
    path = urlsplit(url).path
    if not re.fullmatch(r"/wiki/spaces/OXCOLLAB/pages/[0-9]+", path):
        raise SetupError("No approved Collaborative Workspace control desk is configured.")
    page_id = path.rsplit("/", 1)[-1]
    client.verify()
    page = client._api(f"/wiki/api/v2/pages/{page_id}?body-format=storage")
    version = (page.get("version") or {}).get("number")
    body = ((page.get("body") or {}).get("storage") or {}).get("value")
    if (str(page.get("id")) != page_id or page.get("title") != TITLE or page.get("status") != "current"
            or type(version) is not int or not isinstance(body, str)):
        raise SetupError("The response was not the approved published control desk.")
    parser = DeskText()
    parser.feed(body)
    excerpts = extract("".join(parser.lines))
    return url, page_id, version, body, excerpts


def write_inspector_event(client, source_config, event_id, note):
    """Append one synthetic CRM event with the inspector's own credential."""
    if not re.fullmatch(r"QA-029-[0-9]{2}", event_id):
        raise SetupError("Use an event ID in the form QA-029-01.")
    if not note or len(note) > 400 or any(ord(c) < 32 for c in note):
        raise SetupError("Supply a single synthetic status note of up to 400 characters.")
    _, page_id, version, body, _ = fetch_desk(client, source_config)
    marker = f"Inspection event {event_id}:"
    if marker in body:
        raise SetupError("That event ID is already present. No update sent.")
    updated = body + f"<p><strong>{marker}</strong> {escape(note)}</p>"
    output = client._request(f"/wiki/api/v2/pages/{page_id}", {
        "id":page_id, "status":"current", "title":TITLE,
        "body":{"representation":"storage","value":updated},
        "version":{"number":version+1,"message":f"Synthetic CRM handoff {event_id}"},
    }, method="PUT")
    if str(output.get("id")) != page_id or (output.get("version") or {}).get("number") != version+1:
        raise SetupError("Publication not confirmed. Inspect Confluence before retrying.")
    _, _, observed_version, observed_body, _ = fetch_desk(client, source_config)
    if observed_version < version+1 or marker not in observed_body:
        raise SetupError("The event was not confirmed on readback. Inspect Confluence before retrying.")
    return observed_version


def refresh(client, source_config, dest=LOCAL):
    url, _, version, _, excerpts = fetch_desk(client, source_config)
    data = {"url":url, "captured":datetime.now(timezone.utc).isoformat(timespec="minutes"),
            "method":"Confluence REST", "version":version, "excerpts":excerpts}
    pending = None
    try:
        with NamedTemporaryFile(mode="w", dir=dest.parent, delete=False) as fp:
            pending = Path(fp.name)
            json.dump(data, fp)
        pending.replace(dest)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)
    return data


def snapshot(source_config, site, dest=LOCAL):
    url = playbook_link(source_config, site)
    if not url or not re.fullmatch(r"/wiki/spaces/OXCOLLAB/pages/[0-9]+", urlsplit(url).path):
        return {}
    try:
        data = json.loads(dest.read_text())
        excerpts = data["excerpts"]
        if (data["url"] != url or data["method"] not in {"Confluence REST", "Published page checked in Confluence"}
                or not isinstance(data["captured"],str) or len(data["captured"]) > 60
                or set(excerpts) != {name for name, _ in EXCERPTS}
                or not all(isinstance(x,str) and len(x) <= 600 for x in excerpts.values())):
            return {}
        return data
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        return {}
