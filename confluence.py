"""Oxalis §2.1 Confluence integration. Initial scaffold generated with ChatGPT."""
import base64
import json
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import UUID

CHECK = "/wiki/api/v2/user/access/check-access-by-email"
INVITE = "/wiki/api/v2/user/access/invite-by-email"
CURRENT = "/wiki/rest/api/user/current"
LABELS = ("admin-user", "user-1", "user-2", "user-3", "user-4")


class SetupError(Exception):
    pass


@dataclass(frozen=True)
class Config:
    site: str
    cloud_id: str
    admin_account_id: str
    admin_email: str
    standard_emails: tuple

    @classmethod
    def load(cls, path="config.local.json"):
        try:
            data = json.loads(Path(path).read_text())
            site = data["site"].strip().lower()
            cloud = UUID(data["cloud_id"])
            account = data["admin_account_id"].strip()
            admin = data["admin_email"].strip().lower()
            if not isinstance(data["standard_emails"], list):
                raise ValueError
            users = tuple(s.strip().lower() for s in data["standard_emails"])
        except (OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
            raise SetupError("Fill in config.local.json using config.example.json.") from None
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.atlassian\.net", site) or site.startswith("replace-") or not cloud.int:
            raise SetupError("Enter the dedicated Atlassian site host and its non-placeholder Cloud ID.")
        if not account or account.startswith("replace-"):
            raise SetupError("Enter the expected test-site administrator account ID.")
        emails = (admin, *users)
        if len(users) not in (0, 4) or len(set(emails)) != len(emails) or any(
            not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", e) or e.endswith(".invalid") for e in emails
        ):
            raise SetupError("Configure a real admin address and either zero or four distinct test addresses you control.")
        return cls(site, str(cloud), account, admin, users)

    def require_standard_users(self):
        if len(self.standard_emails) != 4:
            raise SetupError("Add four controlled standard-user inboxes to config.local.json first.")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Confluence:
    def __init__(self, config, token, opener=None, *, trace=None):
        if not token or not token.strip():
            raise SetupError("Set ATLASSIAN_API_TOKEN in this terminal using a hidden prompt.")
        self.config = config
        self._auth = "Basic " + base64.b64encode(
            f"{config.admin_email}:{token.strip()}".encode()
        ).decode()
        self._opener = opener or build_opener(NoRedirect)
        self._trace = trace

    def _json(self, url, payload=None, authenticated=True, allow_empty=False, method=None, raw=None, extra_headers=None):
        headers = {"Accept": "application/json"}
        if authenticated:
            headers["Authorization"] = self._auth
        if extra_headers:
            headers.update(extra_headers)
        body = raw
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload).encode()
        request = Request(url, data=body, headers=headers, method=method)

        def record(status):
            if self._trace is None:
                return
            endpoint = urlsplit(request.full_url)
            path = re.sub(r"^/ex/confluence/[^/]+", "/ex/confluence/{cloudId}", endpoint.path)
            path = re.sub(r"(/group/)[^/]+(?=/membersByGroupId$)", r"\1{groupId}", path)
            auth_kind = "Basic" if authenticated else "none"
            self._trace(f"{request.get_method()} {endpoint.hostname} {path} -> {status} (auth: {auth_kind})")

        if self._trace is not None and request.get_method() != "GET":
            raise SetupError("Read-only trace refused a non-GET request.")
        try:
            with self._opener.open(request, timeout=15) as response:
                record(response.status)
                raw = response.read(1_048_577)
                if len(raw) > 1_048_576:
                    raise SetupError("Unexpectedly large Atlassian response.")
                if not raw and allow_empty and response.status in (200, 201, 204):
                    return {}
                result = json.loads(raw)
                if not isinstance(result, dict):
                    raise SetupError("Unexpected JSON shape from Atlassian.")
                return result
        except HTTPError as exc:
            record(exc.code)
            detail = {401: "check token, account email and authentication method",
                      402: "verify plan entitlement", 403: "verify scopes and account permissions",
                      404: "verify the Cloud ID and endpoint availability",
                      429: "wait before checking current state again"}.get(exc.code, "check site and operation")
            raise SetupError(f"Atlassian HTTP {exc.code}: {detail}. No automatic retry.") from None
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            raise SetupError("Could not verify Atlassian's response. Check state before any retry.") from None

    def verify(self):
        try:
            tenant = self._json(f"https://{self.config.site}/_edge/tenant_info", authenticated=False)
        except SetupError as exc:
            raise SetupError(f"Public tenant lookup (no token sent): {exc}") from None
        if tenant.get("cloudId") != self.config.cloud_id:
            raise SetupError("Cloud ID does not match the configured test site. No writes made.")
        try:
            identity = self._api(CURRENT)
        except SetupError as exc:
            raise SetupError(f"Confluence account identity check: {exc}") from None
        if identity.get("accountId") != self.config.admin_account_id:
            raise SetupError("Authenticated account did not match the expected test identity.")
        return {"site": self.config.site, "identity": "verified", "admin_role": "verify separately in Atlassian Admin"}

    def _api(self, path, payload=None, *, allow_empty=False):
        url = f"https://api.atlassian.com/ex/confluence/{self.config.cloud_id}{path}"
        return self._json(url, payload, allow_empty=True) if allow_empty else self._json(url, payload)

    def _request(self, path, payload=None, *, method=None, raw=None, headers=None):
        if not path.startswith("/wiki/"):
            raise SetupError("Unexpected Confluence API path.")
        return self._json(f"https://api.atlassian.com/ex/confluence/{self.config.cloud_id}{path}", payload,
                          method=method, raw=raw, extra_headers=headers)

    def status(self, emails):
        result = self._api(CHECK, {"emails": list(emails)})
        missing = result.get("emailsWithoutAccess")
        invalid = result.get("invalidEmails")
        if not isinstance(missing, list) or not isinstance(invalid, list):
            raise SetupError("Unexpected site-access response. No invitation sent.")
        if any(not isinstance(x, str) or x.lower() not in emails for x in missing + invalid):
            raise SetupError("Atlassian returned an unexpected address. No invitation sent.")
        missing, invalid = {e.lower() for e in missing}, {e.lower() for e in invalid}
        return {e: ("invalid" if e in invalid else "not verified" if e in missing else "site access reported") for e in emails}

    def invite(self, slot):
        self.config.require_standard_users()
        self.verify()
        if slot not in range(1, 5):
            raise SetupError("Choose standard user 1 through 4; never invite or elevate the admin here.")
        email = self.config.standard_emails[slot - 1]
        state = self.status((email,))[email]
        if state == "invalid":
            raise SetupError("Atlassian rejected the configured test address. No invitation sent.")
        if state == "site access reported":
            return "Site access already reported. No new invitation sent."
        result = self._api(INVITE, {"emails": [email]})
        if not isinstance(result.get("invalidEmails"), list) or not isinstance(result.get("emailsWithoutAccess"), list):
            raise SetupError("Invite response did not match the expected shape. Check status before any retry.")
        if result["invalidEmails"]:
            raise SetupError("Atlassian reported an invalid address. Check the test identity.")
        return "Invitation request accepted. Sign-in and standard role are not yet verified."
