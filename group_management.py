"""Section 2.2: plan, reconcile and verify one isolated Confluence group."""
import json
import re
from pathlib import Path
from urllib.parse import quote, urlencode

from confluence import SetupError

GROUP = "oxalis-standard-users"
GROUPS = "/wiki/rest/api/group"
SLOTS = tuple(f"user-{i}" for i in range(1, 5))


def roster(admin, filename="config.local.json"):
    try:
        mapping = json.loads(Path(filename).read_text())["standard_account_ids"]
        if set(mapping) != set(SLOTS):
            raise ValueError
        values = [mapping[slot] for slot in SLOTS]
        if any(not isinstance(v, str) or not re.fullmatch(r"[A-Za-z0-9:_-]{4,128}", v) or v.startswith("replace-") for v in values):
            raise ValueError
        if len(set(values)) != 4 or admin in values:
            raise ValueError
    except (OSError, KeyError, TypeError, ValueError):
        raise SetupError("Configure four verified standard account IDs, all distinct and none the administrator.") from None
    return {slot: mapping[slot] for slot in SLOTS}


def query(path, **params):
    return path + "?" + urlencode(params)


def pages(client, path):
    start = 0
    for _ in range(100):
        data = client._api(query(path, start=start, limit=50))
        rows = data.get("results")
        links = data.get("_links", {})
        if not isinstance(rows, list) or not all(isinstance(x, dict) for x in rows) or not isinstance(links, dict):
            raise SetupError("Atlassian returned an unexpected list. Review the current state before retrying.")
        yield from rows
        total = data.get("totalSize")
        if not links.get("next") and not (type(total) is int and total > start + len(rows)):
            return
        if not rows:
            break
        start += len(rows)
    raise SetupError("Could not read the complete Atlassian list. Stopping.")


def reconcile(client, mapping, *, apply=False):
    wanted = set(mapping.values())
    admin = client.config.admin_account_id
    if set(mapping) != set(SLOTS) or len(wanted) != 4 or admin in wanted:
        raise SetupError("Four distinct standard accounts are required. The administrator must be excluded.")
    client.verify()
    matches = [row for row in pages(client, GROUPS) if row.get("name") == GROUP]
    if len(matches) > 1:
        raise SetupError("More than one group matches the exact name. No automatic changes made.")
    group = matches[0] if matches else None
    if not group and apply:
        # Validate all configured account IDs before the first write.
        for account in mapping.values():
            user = client._api(query("/wiki/rest/api/user", accountId=account))
            if user.get("accountId") != account:
                raise SetupError("A standard identity lookup did not match. No writes made.")
        group = client._api(GROUPS, {"name": GROUP})
    if not group:
        return "Group not found. No writes made."
    group_id = group.get("id")
    if group.get("name") != GROUP or not isinstance(group_id, str) or not group_id:
        raise SetupError("Group identity could not be confirmed. No membership writes made.")
    path = f"{GROUPS}/{quote(group_id, safe='')}/membersByGroupId"

    def members():
        ids = [row.get("accountId") for row in pages(client, path)]
        if any(not isinstance(account, str) or not account for account in ids):
            raise SetupError("A group member could not be identified. No further writes made.")
        return set(ids)

    current = members()
    if apply and not current.issubset(wanted):
        raise SetupError("Unexpected membership, possibly the administrator. No automatic removals or additions.")
    missing = [slot for slot in SLOTS if mapping[slot] not in current]
    if apply and missing:
        # For a previously existing group, confirm missing accounts before touching membership.
        for slot in missing:
            account = mapping[slot]
            user = client._api(query("/wiki/rest/api/user", accountId=account))
            if user.get("accountId") != account:
                raise SetupError("A standard identity lookup did not match. No membership writes made.")
        for slot in missing:
            client._api(query(f"{GROUPS}/userByGroupId", groupId=group_id),
                        {"accountId": mapping[slot]}, allow_empty=True)
        current = members()
    if current == wanted:
        return "Verified: 4/4 standard users; administrator excluded; no extra members."
    if apply:
        raise SetupError("Writes were requested, but exact membership was not confirmed. Run group-management --live-check before retrying.")
    present = len(current & wanted)
    exclusion = "present" if admin in current else "excluded"
    return f"Observed: {present}/4 standard users; administrator {exclusion}; {len(current-wanted)} unexpected member(s)."
