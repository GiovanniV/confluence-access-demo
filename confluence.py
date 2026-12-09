"""Oxalis §2.1 Confluence integration. Initial scaffold generated with ChatGPT."""

# This is the one place I want to explain how the app talks to Atlassian: where a request can go,
# whose credential it uses, and what I consider a trustworthy response. Being signed in does not
# give you access to every endpoint. I keep that distinction visible rather than describing any
# successful request as proof of admin rights.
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


# I translate expected setup, policy, and transport failures into one CLI-friendly error.
class SetupError(Exception):
    pass


# I keep the validated site and account together so a request cannot switch identity mid-run.
@dataclass(frozen=True)
class Config:
    site: str
    cloud_id: str
    admin_account_id: str
    admin_email: str
    standard_emails: tuple

    @classmethod
    def load(cls, path="config.local.json"):
        # I load private values locally, then normalize host and address strings before comparing them.
        # What this does: I read and normalize the hostname, Cloud ID, and account details before I
        # build a client.
        # Why I chose it: I want a dedicated Atlassian Cloud host, not a URL with a path, a different
        # server, or the placeholder from the example. The hostname check narrows the destination;
        # the live Cloud ID check is what confirms it is the right sandbox.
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
        # I accept an Atlassian Cloud hostname only, without a path or arbitrary origin, and reject sample values.
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.atlassian\.net", site) or site.startswith("replace-") or not cloud.int:
            raise SetupError("Enter the dedicated Atlassian site host and its non-placeholder Cloud ID.")
        if not account or account.startswith("replace-"):
            raise SetupError("Enter the expected test-site administrator account ID.")
        # I allow an admin-only preflight, but a complete run needs four distinct controlled test inboxes.
        emails = (admin, *users)
        if len(users) not in (0, 4) or len(set(emails)) != len(emails) or any(
            not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", e) or e.endswith(".invalid") for e in emails
        ):
            raise SetupError("Configure a real admin address and either zero or four distinct test addresses you control.")
        return cls(site, str(cloud), account, admin, users)

    # I call this guard from operations that need all four accounts, not from the initial connection check.
    def require_standard_users(self):
        # What this does: I require four standard-user inboxes before running a command that needs
        # the full roster.
        # Why I chose it: That lets me do an administrator-only connection check while preventing a
        # partial setup from being treated as the five-account exercise.
        if len(self.standard_emails) != 4:
            raise SetupError("Add four controlled standard-user inboxes to config.local.json first.")


# I refuse redirects so an authentication header cannot follow a request to another destination.
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # What this does: I decline the redirect instead of repeating the request at its new
        # destination.
        # Why I chose it: The caller may have included a credential. I would rather see a clear
        # failure than let that request follow a different URL.
        return None


class Confluence:
    def __init__(self, config, token, opener=None, *, trace=None):
        # I use a supplied token only in memory. The configuration contains account details, not credentials.
        # What this does: I create an in-memory Basic authentication value and choose the request
        # opener.
        # Why I chose it: The credential enters through the CLI, not through the web page. Injecting
        # an opener lets me demonstrate failures in tests without contacting Confluence.
        if not token or not token.strip():
            raise SetupError("Set ATLASSIAN_API_TOKEN in this terminal using a hidden prompt.")
        self.config = config
        self._auth = "Basic " + base64.b64encode(
            f"{config.admin_email}:{token.strip()}".encode()
        ).decode()
        # The injectable opener lets the tests exercise the same logic without reaching the live sandbox.
        self._opener = opener or build_opener(NoRedirect)
        self._trace = trace

    def _json(self, url, payload=None, authenticated=True, allow_empty=False, method=None, raw=None, extra_headers=None):
        # I only attach Basic authentication when the operation explicitly calls for it.
        # What this does: I assemble the request, send it once, and return a JSON object or a short
        # operator-facing error.
        # Why I chose it: This is where I put the time and size limits and redact failures. On a
        # timeout after a write, I need to check Confluence before I decide whether to run it again.
        headers = {"Accept": "application/json"}
        if authenticated:
            headers["Authorization"] = self._auth
        if extra_headers:
            headers.update(extra_headers)
        # Raw multipart is reserved for attachments; ordinary API records use a JSON body.
        body = raw
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload).encode()
        request = Request(url, data=body, headers=headers, method=method)

        def record(status):
            # What this does: I reduce each diagnostic line to method, host, a redacted path, status,
            # and authentication type.
            # Why I chose it: That was enough to see the caller check pass and the group GET fail
            # without showing the token or sending another request.
            if self._trace is None:
                return
            # I emit only method, host, and a redacted path; identifiers, query values and credentials stay out of the trace.
            endpoint = urlsplit(request.full_url)
            path = re.sub(r"^/ex/confluence/[^/]+", "/ex/confluence/{cloudId}", endpoint.path)
            path = re.sub(r"(/group/)[^/]+(?=/membersByGroupId$)", r"\1{groupId}", path)
            path = re.sub(r"(/wiki/api/v2/spaces/)[^/]+", r"\g<1>{spaceId}", path)
            path = re.sub(r"(/wiki/api/v2/space-roles/)[^/]+", r"\g<1>{roleId}", path)
            path = re.sub(r"(/wiki/rest/api/space/)[^/]+", r"\g<1>{spaceKey}", path)
            auth_kind = "Basic" if authenticated else "none"
            self._trace(f"{request.get_method()} {endpoint.hostname} {path} -> {status} (auth: {auth_kind})")

        # I enforce this at the transport boundary, even if a caller passes the wrong method while tracing.
        if self._trace is not None and request.get_method() != "GET":
            raise SetupError("Read-only trace refused a non-GET request.")
        try:
            with self._opener.open(request, timeout=15) as response:
                record(response.status)
                # I read one byte beyond the limit so I can distinguish an exact-size payload from an oversized response.
                raw = response.read(1_048_577)
                if len(raw) > 1_048_576:
                    raise SetupError("Unexpectedly large Atlassian response.")
                # I accept an empty success only for operations that explicitly document it as valid.
                if not raw and allow_empty and response.status in (200, 201, 204):
                    return {}
                result = json.loads(raw)
                if not isinstance(result, dict):
                    raise SetupError("Unexpected JSON shape from Atlassian.")
                return result
        # I report the status without dumping remote error text; some failures leave the result of a write uncertain.
        except HTTPError as exc:
            record(exc.code)
            detail = {401: "check token, account email and authentication method",
                      402: "verify plan entitlement", 403: "verify scopes and account permissions",
                      404: "verify the Cloud ID and endpoint availability",
                      429: "wait before checking current state again"}.get(exc.code, "check site and operation")
            raise SetupError(f"Atlassian HTTP {exc.code}: {detail}. No automatic retry.") from None
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            raise SetupError("Could not verify Atlassian's response. Check state before any retry.") from None

    # I independently check where the client is pointed and which Confluence account the token represents.
    def verify(self):
        # What this does: I confirm the site’s Cloud ID with an unauthenticated lookup, then ask
        # Confluence who the token belongs to.
        # Why I chose it: I need both the right sandbox and the right identity. This still does not
        # tell me whether that account can administer a space.
        try:
            tenant = self._json(f"https://{self.config.site}/_edge/tenant_info", authenticated=False)
        except SetupError as exc:
            raise SetupError(f"Public tenant lookup (no token sent): {exc}") from None
        # I do not send credentials until the public tenant lookup matches the configured Cloud ID.
        if tenant.get("cloudId") != self.config.cloud_id:
            raise SetupError("Cloud ID does not match the configured test site. No writes made.")
        try:
            identity = self._api(CURRENT)
        except SetupError as exc:
            raise SetupError(f"Confluence account identity check: {exc}") from None
        # Matching identity does not prove admin privileges; I check that role separately in Atlassian Admin.
        if identity.get("accountId") != self.config.admin_account_id:
            raise SetupError("Authenticated account did not match the expected test identity.")
        return {"site": self.config.site, "identity": "verified", "admin_role": "verify separately in Atlassian Admin"}

    # I route scoped API requests through the validated Cloud ID rather than using arbitrary hostnames.
    def _api(self, path, payload=None, *, allow_empty=False):
        # What this does: I attach a known API path to the scoped Confluence gateway and use the JSON
        # transport.
        # Why I chose it: That keeps endpoint code focused on the operation and makes the shared
        # transport behavior apply consistently.
        url = f"https://api.atlassian.com/ex/confluence/{self.config.cloud_id}{path}"
        return self._json(url, payload, allow_empty=True) if allow_empty else self._json(url, payload)

    # I use this variant when an endpoint requires an explicit method or attachment payload.
    def _request(self, path, payload=None, *, method=None, raw=None, headers=None):
        # What this does: I send requests that need an explicit method or a raw attachment payload
        # through the same gateway.
        # Why I chose it: I keep upload and versioned PUT handling at this boundary rather than
        # scattering special HTTP code through the workspaces.
        if not path.startswith("/wiki/"):
            raise SetupError("Unexpected Confluence API path.")
        return self._json(f"https://api.atlassian.com/ex/confluence/{self.config.cloud_id}{path}", payload,
                          method=method, raw=raw, extra_headers=headers)

    # This endpoint reports site access, not account activation or the roles someone can exercise.
    def status(self, emails):
        # What this does: I turn the endpoint’s returned lists into a status for each requested
        # email.
        # Why I chose it: This is a site-access lookup, not evidence someone accepted an invitation.
        # If the service reports a different address, I stop instead of interpreting it as part of my
        # roster.
        result = self._api(CHECK, {"emails": list(emails)})
        missing = result.get("emailsWithoutAccess")
        invalid = result.get("invalidEmails")
        if not isinstance(missing, list) or not isinstance(invalid, list):
            raise SetupError("Unexpected site-access response. No invitation sent.")
        # I reject unexpected identities rather than drawing conclusions from a response for a different roster.
        if any(not isinstance(x, str) or x.lower() not in emails for x in missing + invalid):
            raise SetupError("Atlassian returned an unexpected address. No invitation sent.")
        missing, invalid = {e.lower() for e in missing}, {e.lower() for e in invalid}
        return {e: ("invalid" if e in invalid else "not verified" if e in missing else "site access reported") for e in emails}

    def invite(self, slot):
        # Before an invitation I check the complete roster and authenticated identity.
        # What this does: I check the roster, caller, and one selected standard account before
        # offering a single invitation.
        # Why I chose it: A rerun should leave an existing user alone. An accepted invite is a start,
        # not proof of an active account or its access level.
        self.config.require_standard_users()
        self.verify()
        if slot not in range(1, 5):
            raise SetupError("Choose standard user 1 through 4; never invite or elevate the admin here.")
        email = self.config.standard_emails[slot - 1]
        # I look up just this account and leave existing access alone.
        state = self.status((email,))[email]
        if state == "invalid":
            raise SetupError("Atlassian rejected the configured test address. No invitation sent.")
        if state == "site access reported":
            return "Site access already reported. No new invitation sent."
        # An accepted request is the start of onboarding; sign-in and standard access must still be verified.
        result = self._api(INVITE, {"emails": [email]})
        if not isinstance(result.get("invalidEmails"), list) or not isinstance(result.get("emailsWithoutAccess"), list):
            raise SetupError("Invite response did not match the expected shape. Check status before any retry.")
        if result["invalidEmails"]:
            raise SetupError("Atlassian reported an invalid address. Check the test identity.")
        return "Invitation request accepted. Sign-in and standard role are not yet verified."
