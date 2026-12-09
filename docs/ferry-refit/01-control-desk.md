# M/V Cascadia Belle · Refit control desk

<!-- Giovanni Venegas · Shared control desk design notes. I use this page as the operational handoff, not the approval record or the commercial packet. -->

**Demonstration only.** Bluewater Ferry Lines, the vessel, work packages, people and numbers are fictional. This is a workflow example, not an engineering or safety authorization.

<!-- I put the work package and hold at the top so either shift can tell what is affected before reading the detail. -->

**Work package:** BW-417 · Accessible boarding upgrade
**Current gate:** HOLD on changed work; unaffected work continues
**Next owner:** Avery, delivery lead
**Decision needed:** Who pays for the added scope, and what must be evidenced before the revised acceptance visit?

During a scheduled refit, inspection revealed a discrepancy between the vessel’s current mounting points and the drawing used in the original bid. The replacement accessible boarding equipment is already staged. The crew has two days of unrelated work it can continue while Morgan reviews the discrepancy and the owner decides whether to approve the change. The shared workspace records only the operational impact and the next owner, not vendor rates or negotiating positions.

<!-- I separate status, owner and next action. The crew gets information it can act on; the private review owns the cost details. -->

| Reference | Status | Owner | Next action |
|---|---|---|---|
| BW-417 | Hold on changed work | Avery | Confirm customer decision owner and move item to Decision pending |
| CR-017 | Commercial review pending | Morgan | Review the evidence and record a public-safe summary |
| QA-029 | Evidence pending | Casey | Collect revision IDs and inspection sign-off references |
| SHIFT-04 | Ready to update | Riley | Publish the changed hold boundary in the next shift brief |

<!-- Each handoff transfers only the evidence the next person needs. The owner decides, the crew communicates, and the steward retains the acceptance record. -->

## Customer-safe handoff

1. Riley updates the shift brief with the hold, owner, and next review time. No cost breakdown goes in that brief.
2. Avery keeps the Jira item in Decision pending until the owner representative confirms the change. The ticket links to the current packet; it is not the approval record.
3. Casey links QA evidence and checks that each item points to the same approved drawing revision. An absent or mismatched reference is marked missing, not guessed.
4. The site steward records the resulting approval reference in the read-only acceptance record. Nobody treats a meeting note as authorization.

<!-- This is an implementation proposal for a pilot, not a measured result. I would confirm the metrics and data source with the customer before reporting any improvement. -->

## Adoption and measurement

Pilot one work package and two shift handoffs. Compare median time from discrepancy logged to decision recorded, plus the share of packets returned for missing evidence. Use issue transition history and a checklist in Confluence. Train the next shift with one real handoff before expanding.

## Why I structured it this way

I separated the **hold**, the **decision owner**, and the **next action** so the next shift can proceed without reading the commercial review. The crew’s shared desk contains the operational decision status, not pricing or approval authority.

In the demo, my [REST reader](../../presenter_evidence.py) verifies the sandbox caller, reads only the approved shared desk, and keeps a dated snapshot of selected fields. The [Flask presenter template](../../templates/presentation.html) labels that snapshot and links to the current Confluence source. Neither retrieves the private CR-017 body. This Markdown is the synthetic design example; it is not a live Confluence export.
