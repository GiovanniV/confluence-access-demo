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

# ── Scope: one published page, three shareable fields ─────────────────────
# I limit the readback to the shared fictional control desk. The private review remains a signed-in Confluence link.
TITLE = "M/V Cascadia Belle | Refit control desk"
MARKER = "FICTIONAL CLIENT EXERCISE"
LOCAL = Path(__file__).resolve().parent / ".presenter-desk.local.json"
# The presenter uses three named fields rather than copying or displaying the entire source document.
EXCERPTS = (
    ("Decision gate", r"Decision gate:"),
    ("What changed", r"What changed:"),
    ("Release rule", r"RELEASE RULE\s*:?"),
)


# I translate the shared page's storage markup into plain text before extracting anything for Flask.
class DeskText(HTMLParser):
    def __init__(self):
        super().__init__()
        # I collect text fragments and track nested elements that I intentionally ignore.
        self.lines = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        # I discard embedded code and frame content; it is not part of the decision evidence.
        if tag in {"script", "style", "iframe", "object"}:
            self.skip += 1
        # A visible line break also ends a potential field value.
        if not self.skip and tag == "br":
            self.lines.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style", "iframe", "object"} and self.skip:
            self.skip -= 1
        # I preserve line boundaries so one field cannot accidentally absorb an entire section.
        if not self.skip and tag in {"p", "div", "td", "h1", "h2", "h3", "li"}:
            self.lines.append("\n")

    def handle_data(self, data):
        if not self.skip:
            # Appending text here does not preserve markup attributes or executable HTML.
            self.lines.append(data)


def extract(text):
    # I require the fictional-exercise marker before treating a page as eligible for a presenter snapshot.
    if MARKER not in text:
        raise SetupError("The shared demo marker was not found. No content copied.")
    result = {}
    # I normalize whitespace and impose a field length cap. A partial extraction should not look complete.
    for label, anchor in EXCERPTS:
        match = re.search(anchor + r"[ \t]*([^\n]+)", text)
        if match:
            value = " ".join(match[1].split())
            if value and len(value) <= 600:
                result[label] = value
    if set(result) != {name for name, _ in EXCERPTS}:
        raise SetupError("The expected desk excerpts could not be verified. No content copied.")
    return result


# ── Read boundary: approved destination, live identity, published version ──
def fetch_desk(client, source_config):
    # I derive the destination from the configured sandbox, not an arbitrary page ID supplied by a browser.
    url = playbook_link(source_config, client.config.site)
    path = urlsplit(url).path
    if not re.fullmatch(r"/wiki/spaces/OXCOLLAB/pages/[0-9]+", path):
        raise SetupError("No approved Collaborative Workspace control desk is configured.")
    # I make a normal authenticated READ only after constraining the destination to the shared workspace.
    page_id = path.rsplit("/", 1)[-1]
    # I check the current identity before requesting the page rather than relying
    # on the apparent role shown in the Flask demo.
    client.verify()
    page = client._api(f"/wiki/api/v2/pages/{page_id}?body-format=storage")
    # The page ID, title, publication state, and version tie the readback to the intended source.
    version = (page.get("version") or {}).get("number")
    body = ((page.get("body") or {}).get("storage") or {}).get("value")
    if (str(page.get("id")) != page_id or page.get("title") != TITLE or page.get("status") != "current"
            or type(version) is not int or not isinstance(body, str)):
        raise SetupError("The response was not the approved published control desk.")
    # I extract safe plain-text fields; no Confluence HTML is returned through the presenter view.
    parser = DeskText()
    parser.feed(body)
    excerpts = extract("".join(parser.lines))
    # The full body stays in the integration layer for a versioned update; only
    # the approved fields are selected for the presenter snapshot.
    return url, page_id, version, body, excerpts


# ── Write boundary: one synthetic event and a fresh verification read ──────
def write_inspector_event(client, source_config, event_id, note):
    """Append one synthetic CRM event with the inspector's own credential."""
    # I accept only a synthetic inspection event ID and a short, single-line status note.
    if not re.fullmatch(r"QA-029-[0-9]{2}", event_id):
        raise SetupError("Use an event ID in the form QA-029-01.")
    # Keeping the note to one short line makes the handoff easy to find on readback.
    if not note or len(note) > 400 or any(ord(c) < 32 for c in note):
        raise SetupError("Supply a single synthetic status note of up to 400 characters.")
    # I use the inspector-scoped client passed in by the CLI; there is no fallback to an admin credential.
    _, page_id, version, body, _ = fetch_desk(client, source_config)
    # The marker is an idempotency safeguard. A repeated event cannot blindly append another entry.
    marker = f"Inspection event {event_id}:"
    if marker in body:
        raise SetupError("That event ID is already present. No update sent.")
    # I escape user-supplied text and PUT the next page version so the update is versioned in Confluence.
    updated = body + f"<p><strong>{marker}</strong> {escape(note)}</p>"
    # I send the existing title and full storage body with the appended event,
    # plus the next version so the change is visible in Confluence history.
    output = client._request(f"/wiki/api/v2/pages/{page_id}", {
        "id":page_id, "status":"current", "title":TITLE,
        "body":{"representation":"storage","value":updated},
        "version":{"number":version+1,"message":f"Synthetic CRM handoff {event_id}"},
    }, method="PUT")
    # I validate the write response, then independently verify the version and event marker with a fresh GET.
    if str(output.get("id")) != page_id or (output.get("version") or {}).get("number") != version+1:
        raise SetupError("Publication not confirmed. Inspect Confluence before retrying.")
    # I distinguish an accepted response from a published result that is visible
    # in a separate API read of the same page with the same identity.
    _, _, observed_version, observed_body, _ = fetch_desk(client, source_config)
    if observed_version < version+1 or marker not in observed_body:
        raise SetupError("The event was not confirmed on readback. Inspect Confluence before retrying.")
    return observed_version


# ── Presenter cache: local evidence, never a live permission decision ──────
def refresh(client, source_config, dest=LOCAL):
    # I write only the timestamped, approved fields locally; this branch never changes Confluence.
    url, _, version, _, excerpts = fetch_desk(client, source_config)
    # The timestamp and version let me identify which published revision I am showing.
    data = {"url":url, "captured":datetime.now(timezone.utc).isoformat(timespec="minutes"),
            "method":"Confluence REST", "version":version, "excerpts":excerpts}
    # I write a temporary sibling file and replace the snapshot atomically so Flask cannot render partial JSON.
    pending = None
    try:
        with NamedTemporaryFile(mode="w", dir=dest.parent, delete=False) as fp:
            pending = Path(fp.name)
            json.dump(data, fp)
        pending.replace(dest)
    # I remove the temporary file even if the atomic replacement failed.
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)
    return data


def snapshot(source_config, site, dest=LOCAL):
    # I reject old snapshots from a different sandbox or page if the configured source changes.
    url = playbook_link(source_config, site)
    if not url or not re.fullmatch(r"/wiki/spaces/OXCOLLAB/pages/[0-9]+", urlsplit(url).path):
        return {}
    try:
        # A browser refresh reads this file only; it does not send a token to Confluence.
        data = json.loads(dest.read_text())
        # I constrain field names, lengths and source before displaying a snapshot. It is not a live feed.
        excerpts = data["excerpts"]
        if (data["url"] != url or data["method"] not in {"Confluence REST", "Published page checked in Confluence"}
                or not isinstance(data["captured"],str) or len(data["captured"]) > 60
                or set(excerpts) != {name for name, _ in EXCERPTS}
                or not all(isinstance(x,str) and len(x) <= 600 for x in excerpts.values())):
            return {}
        return data
    # A missing or malformed cache means no evidence available, not a fabricated success.
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        return {}
