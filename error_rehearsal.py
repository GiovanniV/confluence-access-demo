"""Giovanni Venegas · Offline examples for the terminal walkthrough."""

from contextlib import nullcontext
from io import BytesIO
from types import SimpleNamespace
from urllib.error import HTTPError

from confluence import Config, Confluence, SetupError


class FixtureOpener:
    """I substitute a fixed local transport so the real client cannot contact Atlassian."""

    def __init__(self, *responses):
        self.responses = iter(responses)
        self.calls = 0

    def open(self, request, timeout):
        # What: feed one fixture per call and reject any unexpected extra request.
        # Why: an accidental retry should fail this rehearsal, not quietly go to the network.
        self.calls += 1
        result = next(self.responses)
        if isinstance(result, Exception):
            raise result
        return nullcontext(SimpleNamespace(status=200, read=BytesIO(result).read))


def rehearse(emit):
    # What: run the ordinary REST client with synthetic responses and print its actual decisions.
    # Why: I want to show the panel a real error branch without interrupting the live sandbox.
    config = Config("sandbox.atlassian.net", "fixture-cloud", "fixture-caller", "presenter@example.invalid", ())
    emit("OFFLINE REHEARSAL · Synthetic responses. No token prompt, Confluence calls, or live writes.")
    emit("\n1. READ FAILURE · The caller is valid, but the group GET is rejected.")
    reads = FixtureOpener(
        b'{"cloudId":"fixture-cloud"}',
        b'{"accountId":"fixture-caller"}',
        HTTPError("https://api.atlassian.com", 401, "synthetic upstream detail", {}, None),
    )
    reader = Confluence(config, "offline-fixture", opener=reads, trace=emit)
    reader.verify()
    try:
        reader._api("/wiki/rest/api/group")
    except SetupError as exc:
        if "HTTP 401" not in str(exc) or reads.calls != 3:
            raise SetupError("The offline group error did not match the rehearsal.") from None
        emit(f"Handled: {exc}")
    else:
        raise SetupError("The offline group failure was not reported.")
    emit("Next: Check the failing endpoint’s authentication and scope. A passing caller check is not a passing group check.")

    emit("\n2. UNCERTAIN WRITE · The connection times out after one simulated PUT attempt.")
    writes = FixtureOpener(TimeoutError("synthetic transport detail"))
    writer = Confluence(config, "offline-fixture", opener=writes)
    try:
        writer._request("/wiki/api/v2/pages/123", {"id": "123"}, method="PUT")
    except SetupError as exc:
        if "Check state before any retry" not in str(exc) or writes.calls != 1:
            raise SetupError("The offline write error did not match the rehearsal.") from None
        emit(f"Handled: {exc}")
    else:
        raise SetupError("The offline write failure was not reported.")
    emit("Next: Read back the page version and event ID before deciding whether to retry.")
    emit("\nRehearsal complete. Both simulated failures were handled; no Atlassian state was checked or changed.")
