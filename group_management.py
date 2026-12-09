"""Section 2.2: plan, reconcile and verify one isolated Confluence group."""

# The group answers who is on the refit team. It does not by itself decide what the team can see.
# I read the existing roster and add only missing people on an explicitly approved run. An
# unexpected member is something I would investigate with the administrator, not silently remove.
import json
import re
from pathlib import Path
from urllib.parse import quote, urlencode

from confluence import SetupError

# I use a dedicated group for the four test personas. Group membership alone does not grant a space or page role.
GROUP = "oxalis-standard-users"
GROUPS = "/wiki/rest/api/group"
SLOTS = tuple(f"user-{i}" for i in range(1, 5))


def roster(admin, filename="config.local.json"):
    # I match stable Atlassian account IDs rather than names that may be repeated or edited.
    # What this does: I load the four configured account IDs and check that they are distinct and
    # exclude the admin.
    # Why I chose it: Invitations use email, but permission work should use stable account IDs. This
    # is the check that keeps the administrator outside the standard group.
    try:
        mapping = json.loads(Path(filename).read_text())["standard_account_ids"]
        if set(mapping) != set(SLOTS):
            raise ValueError
        values = [mapping[slot] for slot in SLOTS]
        if any(not isinstance(v, str) or not re.fullmatch(r"[A-Za-z0-9:_-]{4,128}", v) or v.startswith("replace-") for v in values):
            raise ValueError
        # The invariant is four distinct standard identities and zero site-admin memberships.
        if len(set(values)) != 4 or admin in values:
            raise ValueError
    except (OSError, KeyError, TypeError, ValueError):
        raise SetupError("Configure four verified standard account IDs, all distinct and none the administrator.") from None
    return {slot: mapping[slot] for slot in SLOTS}


# I URL-encode query parameters instead of concatenating caller-supplied values into the URL.
def query(path, **params):
    # What this does: I encode the API query parameters rather than building a URL from raw values.
    # Why I chose it: That keeps search inputs separate from the endpoint path and avoids changing
    # the structure of the request.
    return path + "?" + urlencode(params)


def pages(client, path):
    # I read the complete roster in bounded batches; the first page alone cannot prove there are no extra users.
    # What this does: I follow the group endpoint’s pagination while keeping requests inside the
    # approved API path.
    # Why I chose it: A later page may contain a duplicate group or unexpected member. I won't base a
    # write on an incomplete roster.
    start = 0
    for _ in range(100):
        data = client._api(query(path, start=start, limit=50))
        rows = data.get("results")
        links = data.get("_links", {})
        if not isinstance(rows, list) or not all(isinstance(x, dict) for x in rows) or not isinstance(links, dict):
            raise SetupError("Atlassian returned an unexpected list. Review the current state before retrying.")
        # Offset advances by the actual returned rows, even when the API returns fewer than the requested limit.
        yield from rows
        total = data.get("totalSize")
        if not links.get("next") and not (type(total) is int and total > start + len(rows)):
            return
        # An empty batch that still claims a next page is inconsistent; I stop instead of assuming completeness.
        if not rows:
            break
        start += len(rows)
    raise SetupError("Could not read the complete Atlassian list. Stopping.")


def reconcile(client, mapping, *, apply=False):
    # I recheck the roster inside reconciliation, even when the caller already loaded validated configuration.
    # What this does: I verify the caller, find the exact group, compare its members, and optionally
    # add only the missing accounts.
    # Why I chose it: A tidy rerun should be a no-op. I stop on unexpected memberships rather than
    # removing someone without an explicit decision.
    wanted = set(mapping.values())
    admin = client.config.admin_account_id
    if set(mapping) != set(SLOTS) or len(wanted) != 4 or admin in wanted:
        raise SetupError("Four distinct standard accounts are required. The administrator must be excluded.")
    client.verify()
    # I use the exact exercise group name; an ambiguous match should never be written to.
    matches = [row for row in pages(client, GROUPS) if row.get("name") == GROUP]
    if len(matches) > 1:
        raise SetupError("More than one group matches the exact name. No automatic changes made.")
    group = matches[0] if matches else None
    # A read-only invocation must not create anything. A write needs an explicit apply flag and verified accounts.
    if not group and apply:
        # Validate all configured account IDs before the first write.
        for account in mapping.values():
            user = client._api(query("/wiki/rest/api/user", accountId=account))
            if user.get("accountId") != account:
                raise SetupError("A standard identity lookup did not match. No writes made.")
        # I create the named roster only after verifying every identity the group is meant to contain.
        group = client._api(GROUPS, {"name": GROUP})
    if not group:
        return "Group not found. No writes made."
    # Once verified, the returned immutable group ID is safer for membership operations than the display name.
    group_id = group.get("id")
    if group.get("name") != GROUP or not isinstance(group_id, str) or not group_id:
        raise SetupError("Group identity could not be confirmed. No membership writes made.")
    path = f"{GROUPS}/{quote(group_id, safe='')}/membersByGroupId"

    # I inspect IDs rather than labels and stop if any existing member cannot be identified.
    def members():
        # What this does: I fetch the current group membership for the selected group.
        # Why I chose it: I use the same read both before and after apply so the success check is
        # tied to what was actually returned.
        ids = [row.get("accountId") for row in pages(client, path)]
        if any(not isinstance(account, str) or not account for account in ids):
            raise SetupError("A group member could not be identified. No further writes made.")
        return set(ids)

    # I reconcile additively. If the live group has anyone unexpected, I leave it unchanged for manual review.
    current = members()
    if apply and not current.issubset(wanted):
        raise SetupError("Unexpected membership, possibly the administrator. No automatic removals or additions.")
    # I only add absent accounts so a clean rerun does not duplicate work.
    missing = [slot for slot in SLOTS if mapping[slot] not in current]
    if apply and missing:
        # For a previously existing group, confirm missing accounts before touching membership.
        for slot in missing:
            account = mapping[slot]
            user = client._api(query("/wiki/rest/api/user", accountId=account))
            if user.get("accountId") != account:
                raise SetupError("A standard identity lookup did not match. No membership writes made.")
        # I send narrowly scoped additions after validation, then use a separate read to verify the outcome.
        for slot in missing:
            client._api(query(f"{GROUPS}/userByGroupId", groupId=group_id),
                        {"accountId": mapping[slot]}, allow_empty=True)
        current = members()
    if current == wanted:
        return "Verified: 4/4 standard users; administrator excluded; no extra members."
    # A returned success status is not membership proof. I require equality with the entire four-person set.
    if apply:
        raise SetupError("Writes were requested, but exact membership was not confirmed. Run group-management --live-check before retrying.")
    # Read-only diagnostics report counts and admin presence, not member names or account IDs.
    present = len(current & wanted)
    exclusion = "present" if admin in current else "excluded"
    return f"Observed: {present}/4 standard users; administrator {exclusion}; {len(current-wanted)} unexpected member(s)."
