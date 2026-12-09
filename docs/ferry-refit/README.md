# Cascadia Belle panel script and proof checklist

**Open first:** [Presenter home](http://127.0.0.1:5002/) · [Five account cards](http://127.0.0.1:5002/accounts) · [Scenario constellation](http://127.0.0.1:5002/constellation)

Bluewater Ferry Lines and North Pier Shipyard are fictional. The story is inspired by [Oxalis’s public Vigor Industrial case study](https://oxalis.io/case-study-navigating-complex-repairs-vigor-industrial-technology-journey/), not a recreation of that client’s workflow. Everything in the sandbox is synthetic and is not engineering authorization.

## Opening line

> The morning shift needs to know what can proceed, even though the owner hasn’t approved a scope change. I separate the shift handoff that the crew needs, the pricing only the reviewer should see, and the acceptance evidence that standard users should be able to read without rewriting.

## Show the work in this order

| Stop | What to show | Presenter cue |
| --- | --- | --- |
| QA-029 inspector evidence | Two sample checks passed; the owner handoff is still open. | “Passing inspection checks doesn’t close the owner decision.” |
| Refit control desk and SHIFT-04 | The changed scope stays on hold; Riley can communicate what can continue. | “Keep the crew moving without copying the quote into the shift brief.” |
| CR-017 commercial review | The same URL in separate Morgan and Riley profiles. | “Morgan can see the estimate and diagram. Riley cannot, even though Riley can edit SHIFT-04.” |
| Owner acceptance register | Show the evidence and decision that must exist before the hold can lift. | “Casey should be able to read this but not edit it. I don’t call that proven until I test Casey’s real session.” |

## Five-account check

1. Open [Account cards](http://127.0.0.1:5002/accounts). Copy the real link from Flask; confirm the account in each separate Chrome profile **inside Confluence**. Selecting an account card in Flask does not authenticate, impersonate, or switch anyone.
2. Open the **same CR-017 page ID** in every profile. On the day, use Morgan and Riley side by side and reload both. Show the current content and image on Morgan’s side, and the lock screen on Riley’s, then open the shared shift brief in Riley’s profile and show Edit.
3. Giovanni’s test confirmed that Morgan could read, Giovanni could edit as author, and Avery, Riley, and Casey were denied on CR-017. Describe this as **Morgan is the only standard reader; Giovanni retains author access**. It is not a claim that Giovanni is absent from the direct reader list.
4. Verify Avery’s actual Collaborative space management role before demonstrating administration; an earlier setup used the opposite Avery/Morgan mapping. Verify Casey can **read** the acceptance register and cannot edit it. An unavailable page does not prove read-only.
5. Preflight any live API operation separately. [The repository README](../../README.md#shared-desk-readback-and-local-writeback-test) records the locally tested writeback command and its Casey-token requirement. Do not present UI publication, local rehearsals, or test fixtures as successful REST writes.

The [proof checklist](http://127.0.0.1:5002/proof) is for real browser checks. The [technical controls](http://127.0.0.1:5002/technical) retain exercise requirements and commands. The feature design and content are in [the control desk draft](01-control-desk.md), [the CR-017 review draft](02-cr-017-restricted-review.md), and [the acceptance register draft](03-acceptance-register-read-only.md).
