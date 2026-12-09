# Oxalis Senior Technical Specialist take-home exercise

**Giovanni Venegas · Solution architect and hands-on Confluence lead**

I built this presentation around one question: **How can a shipyard keep the crew working without giving everyone access to the commercial decision?** The Flask app presents the workflow and shows the Python behind it. Confluence enforces access in the live sandbox.

**Start here:** [My hands-on Confluence setup](#what-i-configured-in-atlassian-by-hand) · [What I verified live](#december-9-live-page-checks) · [Attribution](#attribution)

**GitHub reading order:** [Evaluation rubric](#evaluation-rubric-and-evidence) · [Error handling](#error-handling-and-edge-cases) · [Requirements and evidence](#requirement-crosswalk) · [North Pier Shipyard case](#customer-scenario-cascadia-belle-ferry-refit) · [Code walkthrough](#code-walkthrough) · [Local setup](#local-setup-in-the-editor-terminal) · [Configuration notes](docs/configuration.md)

The [local homepage](http://127.0.0.1:5002/) follows that same order: the assigned sandbox and access requirements first, then the fictional North Pier Shipyard extension.

## What I configured in Atlassian by hand

I didn't start with a finished tenant. I set up the dedicated Confluence Cloud sandbox, configured its accounts and content, and used the browser to verify what the setup did before I presented it.

| Step | What I did in Atlassian | How I checked it |
| --- | --- | --- |
| **1 · Create the sandbox and five identities** | I set up the test site under my administrator account, prepared four controlled inboxes, and sent invitations through Atlassian Administration. | The Users directory showed five active accounts and one organization administrator. I used separately signed-in profiles for page checks. |
| **2 · Create and verify the roster** | In Atlassian Administration, I created the North Pier Refit Team group (`oxalis-standard-users`) and added the four standard users, leaving the administrator out. | I checked the live Members tab. The group REST lookup later returned 401; that did not invalidate the separate Admin observation or count as an API pass. |
| **3 · Set up the spaces and documents** | In Confluence, I created Collaborative and Restricted workspaces and set up the shared control desk, inspection evidence, next-shift brief, restricted commercial proposal with its diagram, and acceptance register. I kept the proposal separate from the work instructions and set its reader access. | I opened the same CR-017 link under all five accounts. The page checks below are evidence about individual pages, not a substitute for the full workspace role matrix. |
| **4 · Create the scoped API credential** | In my Atlassian account’s security settings, I created and retrieved a scoped token for the sandbox. I recorded the test host, Cloud ID, and expected caller in the ignored local configuration, then entered the token in the terminal’s hidden prompt. | `verify-site` confirmed the sandbox and caller. `presenter-refresh` read the published shared control desk and returned version 2. The token itself is not in the repo or the demo. |

The CLI provides a separate, repeatable implementation with previews, guarded writes, and readback tests. The live sandbox was configured by hand; I don't count UI work as a successful REST provisioning run. [Repeatable local setup](#dedicated-site-and-credential-check) · [Implementation and evidence by requirement](#requirement-crosswalk)

### December 9 live page checks

| Signed-in account | Observed result |
| --- | --- |
| **QA inspector (Casey)** | Read the hold decision on the acceptance register. The direct edit link returned the inspector to the register and showed **“Ask to edit this content?”** |
| **Shift brief editor (Riley)** | Opened the SHIFT-04 editor and could see the editable page body and **Update** button. The editor was closed without saving. |

These are two page-level checks. The full workspace role matrix remains **pending**. The separate CR-017 comparison showed one standard reader plus the author’s retained Edit access.

## Evaluation rubric and evidence

**I’m Giovanni Venegas, and I’m responsible for this submission.** I set the architecture, designed the North Pier workflow and permission model, directed implementation and revisions, and defined what I needed to verify before presenting a result.

| Evaluation criterion | What I implemented and how to review it |
| --- | --- |
| **Code quality: clean, readable, well-structured** | I separated [Flask routes and CLI](app.py), [Confluence transport and identity](confluence.py), [group](group_management.py) and [workspace/page policy](workspace_management.py), and [shared evidence readback](presenter_evidence.py). The [Flask templates](templates/) handle presentation, not authentication. The [tests](tests/) exercise those boundaries, and each annotated source line links to the published code. |
| **API usage: Confluence REST** | I verify the dedicated tenant and caller before authenticated operations. The implementation covers site access, groups, space grants, content and page restrictions. The shared-desk read uses the page API and records the returned version. `verify-site` and `presenter-refresh` passed live. The group and space API checks returned 401 in rehearsal; I verified the group roster separately in Atlassian Admin. See the [REST client](confluence.py), [readback](presenter_evidence.py), and [API references](#api-references). |
| **Error handling: API errors and edge cases** | I cap request time and response size, reject unexpected response shapes, and redact traces. The client distinguishes 401, 403 and 429 without automatically retrying. If a write may have succeeded, I inspect the current state or read it back before trying again. The [redacted trace](tests/test_redacted_trace.py), [workspace policy](tests/test_workspace_management.py), and [handoff](tests/test_presenter_writeback.py) tests exercise redaction, permission mismatches, duplicate events, and readback. |
| **Attribution: original work, assistance, and fixes** | I designed and hand-coded the original reusable Three.js constellation for a prior project; it is not bundled here. I led this exercise and used ChatGPT to draft and revise parts of the Python, Flask, JavaScript, tests and docs, including the standalone Canvas adaptation. I directed fixes to credential handling, source-linked annotations, and verification. [Attribution and specific revisions](#attribution) explain what I authored, what was assisted, and why I requested the changes. |
| **Functionality: requirements implemented and verified** | The repository implements the exercise workflows and includes a [local regression suite](tests/). The [requirement crosswalk](#requirement-crosswalk) separates implemented paths from observed live results. The full live space-role matrix and literal one-account-only case remain open; offline tests do not prove either one. |

## Error handling and edge cases

I do not treat an HTTP success as proof that the intended change took effect. I verify the target before sending a request, validate the response, and read the result back when a write needs confirmation.

| Failure or edge case | What the code does | Evidence |
| --- | --- | --- |
| Wrong sandbox or caller | Compares the public Cloud ID before sending credentials, then checks the authenticated account before permitting the next operation. Requests do not follow redirects. | [Identity and invite tests](tests/test_user_management.py), [REST client](confluence.py) |
| HTTP 401, 402, 403, 404 or 429 | Returns an actionable message for credentials, plan entitlement, access/scopes, endpoint availability or rate limiting. It does not print the remote error body or retry automatically. | [HTTP failure tests](tests/test_redacted_trace.py) |
| Timeout, oversized or malformed response | Uses a 15-second request timeout and a 1 MiB response limit. Malformed JSON and unexpected data shapes produce a setup error rather than a success receipt. An empty success is accepted only where explicitly allowed. | [Response and timeout tests](tests/test_redacted_trace.py) |
| Unexpected membership or roles | Stops on an unexpected account, role or broader grant rather than removing access or widening it silently. A clean rerun adds only missing group members. | [Group tests](tests/test_group_management.py), [workspace policy tests](tests/test_workspace_management.py) |
| Uncertain page create or duplicate handoff | Reserves a local page record before creating, then stops if the result is ambiguous. A repeated inspection event ID is rejected before an update. A new event is sent with the next page version and verified with a fresh read. | [Publication tests](tests/test_workspace_management.py), [versioned writeback tests](tests/test_presenter_writeback.py) |

In the [terminal demo](http://127.0.0.1:5002/technical#terminal-errors), run `.venv/bin/python -m flask --app app error-demo` to show the actual client handling two synthetic failures. The rehearsal injects a 401 after a passing caller check, then simulates an uncertain write. It makes no Confluence requests, needs no token, and never changes the live site.

**What happened in the sandbox:** The caller check and shared-desk read succeeded. The group and space permission lookups returned 401, so I did not mark those API checks as passes. I used the live Atlassian Members tab to verify the group. The sanitized trace is GET-only and omits credentials, query values, and the Cloud ID. The live browser comparison is separate evidence of page access.

## Code walkthrough

The review notes are **inside the files**, not just visible in the Flask interface. For a quick look on GitHub: [Flask routes and CLI](app.py) · [Control desk data and REST readback](presenter_evidence.py) · [Control desk template](templates/presentation.html) · [Control desk design](docs/ferry-refit/01-control-desk.md) · [Presentation CSS](static/ferry-stage.css) · [Walkthrough tests](tests/test_code_walkthrough.py).


| # | What I’m demonstrating | Source |
| --- | --- | --- |
| 1 | **Flask routes to the right view.** The home page, constellation, and five personal work queues provide context without signing anyone into Confluence. | [Flask routes](app.py) · [Role assignments and work queues](ferry_demo.py) · [Role template](templates/ferry_role.html) |
| 2 | **The REST client verifies the sandbox and caller.** A hidden token prompt and an explicit sandbox confirmation separate reads from writes. | [REST client](confluence.py) · [Redacted-trace tests](tests/test_redacted_trace.py) |
| 3 | **The shared desk can be read live.** `presenter-refresh` verifies the caller and reads the approved published page. The presenter displays a dated local snapshot. | [Read and extract](presenter_evidence.py) · [Presenter template](templates/presentation.html) |
| 4 | **Group, space, and page rules are different.** Group membership excludes the site administrator. Space roles define collaboration, and CR-017 has a separate page restriction. | [Group reconciliation](group_management.py) · [Space roles, attachment, and page restriction](workspace_management.py) |
| 5 | **Independent browser sessions prove effective access.** All five views link to the same CR-017 URL. The comparison shows Giovanni can edit, Morgan can read, and Riley sees the lock screen but can still work on SHIFT-04. | [Comparison page](templates/proof.html) · [Role-view tests](tests/test_ferry_role_workspaces.py) |
| 6 | **The constellation links the business story to the technical design.** One map follows the refit. The other follows access from site to space to page. | [Constellation data](constellation.py) · [Canvas interaction](static/constellation.js) · [Annotated code views](code_walkthrough.py) |

**With Flask running locally:** [Presenter home](http://127.0.0.1:5002/) · [Annotated Confluence read](http://127.0.0.1:5002/code/read) · [Annotated API error handling](http://127.0.0.1:5002/code/errors) · [Technical source index](http://127.0.0.1:5002/technical#source) · [Terminal demo](http://127.0.0.1:5002/technical#run) · [Confluence access map](http://127.0.0.1:5002/constellation?view=access) · [Live access comparison](http://127.0.0.1:5002/proof)

The links in the source table work directly on GitHub. The local links require a running checkout. The requirements cards link to the relevant copyable API commands. Technical Setup, constellation stops, and the live comparison show the project-relative file and line and link directly to that line in the published GitHub commit. The annotated walkthrough stays available locally and serves as the fallback if no GitHub commit is configured. The public checkout does not contain the sandbox settings, account emails, tokens, or private review content.

## Customer scenario: Cascadia Belle ferry refit

Fictional ferry operator **Bluewater Ferry Lines** has a vessel at **North Pier Shipyard**. On BW-417, inspectors discover that the boarding equipment mounting condition differs from the bid drawing. Two QA checks pass, but the owner decision is still open. The change is on hold; unrelated work can continue. Riley needs to tell the next shift what can proceed without seeing the private pricing. Morgan needs the commercial proposal, and QA needs an acceptance record it cannot casually rewrite.

This fictional case is inspired by [Oxalis’s public Vigor Industrial case study](https://oxalis.io/case-study-navigating-complex-repairs-vigor-industrial-technology-journey/). It is not a Vigor implementation, customer record, or engineering instruction.

| Confluence artifact | What it shows | Evidence today |
| --- | --- | --- |
| Refit control desk | The release gate says HOLD while unaffected work continues. | Published. |
| QA-029 inspector evidence | Two checks pass; one owner handoff remains open. | Published. |
| SHIFT-04 next-shift brief | Riley can hand work to the next shift without sharing the estimate. | Published; Giovanni reported Riley opened the editor. |
| CR-017 commercial review | The same URL can open or deny depending on the signed-in identity. | Published; Giovanni reported Morgan could view, Giovanni could edit as author, and Avery, Riley, and Casey were denied. |
| Owner acceptance register | Standard users should be able to read approval evidence without editing it. | Dec 9: the QA inspector could read the hold decision; the edit URL returned to the register with an option to request access. |

Start with the [panel script and live test checklist](docs/ferry-refit/README.md).

## Panel run of show

The main presentation has three stops: [Walkthrough](http://127.0.0.1:5002/), [Live Proof](http://127.0.0.1:5002/proof), and [Engineering](http://127.0.0.1:5002/technical#run). Use the same review link for the commercial reviewer and the shift brief editor, then open the shared shift brief as the editor. Login emails and copy links sit under Presenter controls. Both constellation maps, the five role desks, the detailed source tabs, and the offline rehearsals remain available for questions.

1. **Frame the decision.** On the [presenter home](http://127.0.0.1:5002/), explain the inspection discovery, the two passed checks, and why the owner handoff keeps the changed work on hold.
2. **Follow the work.** Open the [constellation](http://127.0.0.1:5002/constellation), or go straight from QA-029 to SHIFT-04 in Confluence. Show where Riley records the handoff without exposing the commercial estimate.
3. **Prove the boundary.** From [Live Proof](http://127.0.0.1:5002/proof), copy the same CR-017 page link into separate Chrome profiles for Morgan and Riley. Confirm the account shown in Confluence and the same page ID in both address bars, then reload. Morgan reads the current proposal and image; Riley sees a lock screen. Show Riley can still edit SHIFT-04. Describe Morgan as the only **standard** reader, not the only person who can access the page: Giovanni retains direct author edit access.
4. **Close the loop.** Open the acceptance register as the QA inspector. Show the hold decision and the “Ask to edit this content?” result from the direct edit link. The full workspace role matrix remains pending. Keep [the live access comparison](http://127.0.0.1:5002/proof) and the [technical controls](http://127.0.0.1:5002/technical) ready for questions.

| Local route | Use it for |
| --- | --- |
| `/` | Main story, live page links, and the panel path. |
| `/accounts` | Five account cards and copying the same canonical review link. |
| `/constellation` | Scenario map and relationships among the inspection, handoff, review, and acceptance. |
| `/presentation` | Detailed presenter notes and dated excerpts from the shared desk. |
| `/proof` | Live same-link comparison with profile shortcuts and the SHIFT-04 follow-up. |
| `/technical` | Original requirement controls, commands, and API evidence. |

## Requirement crosswalk

| Exercise requirement | Implementation | Live evidence or remaining check |
| --- | --- | --- |
| 1 · Dedicated sandbox and API credential | Separate Confluence test site, local-only settings, and hidden token prompt | `verify-site` identified the expected caller in the dedicated tenant; `presenter-refresh` returned shared desk version 2. |
| 2.1 · One site admin and four standard users | Local aliases, verification and invitation commands | Atlassian Admin showed five active users and one organization admin. Alias labels do not prove the effective roles in each space. |
| 2.2 · Custom group excludes the administrator | Group preview, reconciliation and exact membership readback | The group was created in Atlassian Admin; its Members tab showed exactly four approved accounts, with Giovanni excluded. The group API check returned 401 during rehearsal. |
| 2.3 · Collaborative and Restricted workspace permissions | Role-mode detection, additive grants, matrix checks | Both spaces exist. The December 9 signed-in checks confirmed QA could read but not edit the acceptance register and the shift brief editor could open Edit on SHIFT-04. The full workspace role matrix remains pending. |
| 2.4 · One named reader on a page with an image | Create, attach, restrict and verify; real side-by-side browser proof | The observed live page has Morgan as its sole standard reader **plus** Giovanni’s direct author edit. That is not proof of the literal Morgan-only allowlist. |
| Extension · Inspector writes through the API | Casey-scoped, versioned handoff command with readback | Writeback was tested locally only; no successful live Casey API write is claimed. |

The original controls and REST commands are still available. Ordinary sandbox publication or role setup through the Confluence UI is not evidence that a REST command ran. Tests, role cards, and rehearsals are not evidence that Confluence enforced a permission.

### Shared desk readback and local writeback test

The detailed presenter page shows a dated snapshot of selected **shared** desk excerpts, not a live feed. Refresh it with `.venv/bin/python -m flask --app app presenter-refresh` using the caller check and `read:page:confluence` scopes. The live link opens the current Confluence page under the browser’s account. Flask does not fetch or proxy the private review body, and the presenter does not expose a browser write endpoint.

Preview the synthetic inspector handoff without credentials:

```sh
.venv/bin/python -m flask --app app inspector-handoff --event-id QA-029-01 --note 'Inspector handoff assigned to Avery; release remains on hold.'
```

For a deliberate live write on the dedicated sandbox, add `--confirm-site YOUR-SANDBOX.atlassian.net` and use Casey’s own scoped token, entered at the hidden prompt. A browser login is not an API token. Include the caller check and `read:page:confluence` / `write:page:confluence` scopes, and confirm Casey has edit access. The command verifies Casey’s identity, rejects duplicate event IDs, updates the configured shared desk at its next version, and checks the result by reading it back. Verify the page history in Confluence before claiming live writeback.

### Review the source

| Topic | Start here |
| --- | --- |
| Flask entry point and credential boundary | [app.py](app.py), [confluence.py](confluence.py) |
| Group membership | [group_management.py](group_management.py) |
| Workspace permissions and page restrictions | [workspace_management.py](workspace_management.py) |
| Interactive access map | [constellation model](constellation.py), [local JavaScript](static/constellation.js) |
| Live proof checklist | [proof runner template](templates/proof.html), [tests](tests/) |

I added first-person design and review notes inside the Python modules, Flask/Jinja templates, browser scripts, stylesheets, and configuration example. They describe the inputs, what each boundary protects, and what the checks do and do not prove. In the annotated views, a line number opens the exact published line on GitHub. The source is intended for inspection. The presenter runs the dashboard on localhost; this repository does not host the application or contain the real test-tenant configuration.

## Requirement and verification

| Identity label | Expected site access | How to verify |
| --- | --- | --- |
| admin-user | Administrator | New site bootstrap owner; confirm in Atlassian Administration and verify API identity |
| user-1 through user-4 | Standard Confluence users | Request invites individually, accept through controlled test inboxes, sign in and confirm role in Atlassian Administration |

The dedicated site's first administrator is bootstrapped when creating the site, not created or elevated by this script. Labels above are local demonstration aliases, not credentials or changes to Atlassian profiles. A site invite isn't a password or proof of activation. The experimental invite endpoint does not explicitly assign privilege levels. Confirm standard product access and no administrative roles in Atlassian Administration. Do not invite real coworkers or use a production site. If the experimental endpoint is unsupported, use the site's admin UI for the identities and explicitly document the manual exception.

## Local setup in the editor terminal

```zsh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp -n config.example.json config.local.json
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m flask --app app run --host 127.0.0.1 --port 5002
```

Open [the presenter home](http://127.0.0.1:5002/) and use [Terminal demo](http://127.0.0.1:5002/technical#run) for the copyable VS Code sequence: preview the plan, run the read-only `.venv/bin/python -m flask --app app presenter-refresh` to verify the sandbox and caller and read the shared page, then prove access in separate browser profiles. The group and space API checks are troubleshooting only; show the live Atlassian views for permission proof. Use a separate terminal for CLI work. The website itself needs no API token.

## Dedicated site and credential check

1. Create a new, disposable Atlassian Cloud site and bootstrap one admin. Confirm the actual hostname and [Cloud ID](https://support.atlassian.com/jira/kb/retrieve-my-atlassian-sites-cloud-id/), and use the expected admin account ID. Fill in the ignored local JSON with these. For site verification only, leave the standard email list empty. Before any status or invite operations, provide four distinct inboxes you control. The configured email is the identity that owns the token.
2. Create a short-lived scoped [Atlassian API token](https://support.atlassian.com/atlassian-account/docs/manage-api-tokens-for-your-atlassian-account/) with scopes appropriate for the operations. The current user API documents granular `read:content-details:confluence`; both experimental access operations currently document `read:configuration:confluence`. Independently verify the actual scope and plan availability in your test tenant. Revocation and expiry are normal controls. Nothing reads or serves a token from a file.
3. In an activated **zsh** terminal, turn off tracing and paste the token only into the hidden input, not into the command:

```zsh
set +x
read -rs 'ATLASSIAN_API_TOKEN?Scoped Atlassian token (hidden): '
printf '\n'
export ATLASSIAN_API_TOKEN
.venv/bin/python -m flask --app app verify-site
.venv/bin/python -m flask --app app user-status
.venv/bin/python -m flask --app app invite-user 1
```

The last command previews without calling the API. To intentionally send the invite, pass `--confirm-site` with the exact configured dedicated hostname. Verify one first, including inbox acceptance and product role, then repeat for slots 2–4. Invitations are asynchronous; never treat a 200 as proof of a fully provisioned identity. On timeout or unexpected responses, reconcile access and pending invitations in Atlassian Admin before repeating. When finished: `unset ATLASSIAN_API_TOKEN`. Rotate any token shared in chat. Never share the local config or include it in a screen recording.

## Files

- `app.py`: local dashboard and Flask commands.
- `confluence.py`: confines URL construction to Atlassian, blocks redirects, checks tenant and identity before mutation, and avoids logging credentials, test emails or raw error bodies.
- `tests/`: mocked site checks, invitation decisions, CLI preview and dashboard.
- `config.example.json`: placeholders only; actual identities are in ignored local configuration.

## API references

- [Current user](https://developer.atlassian.com/cloud/confluence/rest/v1/api-group-users/#api-wiki-rest-api-user-current-get)
- [Confluence v2 access check and invite](https://developer.atlassian.com/cloud/confluence/rest/v2/api-group-user/)
- [Confluence Standard permissions](https://support.atlassian.com/confluence-cloud/docs/confluence-standard/): free Atlassian account does not mean the Confluence Free plan is sufficient for later permissions.

## Attribution

**Giovanni Venegas · Solution architect and hands-on Confluence lead**

I designed the solution, configured the Confluence sandbox myself, created and handled the scoped credential, and defined the checks that determine what I can claim as verified. I also led the code review across the Flask routes, REST client, workspace and page policies, error handling, tests, and presentation. As part of that review, I added and refined comments to explain what each section does, why I chose that behavior, and what I would show a reviewer.

| Engineering decision I led | How it shows up in the implementation |
| --- | --- |
| **Keep the system small.** I chose a local Flask app calling Confluence directly, with a dedicated test site and no separate API service or hosted demo. | [The Flask CLI](app.py) handles the operations; the browser presents the walkthrough and readbacks without writing to Atlassian. |
| **Protect credentials and scope changes.** I oversaw token handling and kept changes confined to the test site. | [The REST client](confluence.py) checks the tenant and caller. The CLI accepts tokens through a hidden prompt and requires explicit confirmation of the target site before applying changes. |
| **Separate membership from authority.** I set up the five-account sandbox and kept the site administrator outside the standard-user group. I used distinct personas to explain the difference between a space role and a page restriction. | [Group reconciliation](group_management.py) checks the exact roster. [Workspace and page configuration](workspace_management.py) applies the two access models and a single named reader. |
| **Require evidence, not just a successful request.** I designed the demo so I could show what each user actually sees. | [The proof runner](templates/proof.html) uses the same page URL for Morgan and Riley. Avery’s effective space administration remains a separate check. |
| **Make the design inspectable.** I directed the switch to a constellation and asked for notes that link to the exact source statements behind each decision. | The [architecture map](constellation.py) connects the controls, and the [annotated code view](templates/code.html) shows what each one does. |

**Original source I brought to the project.** I designed and hand-coded the
original reusable Three.js constellation for an earlier modernization demo.
Its interaction design is the foundation for this exercise’s constellation.
The standalone JavaScript/Canvas adaptation is in this repo; my original
Three.js source is not bundled here.

**Code editing and implementation support.** I used ChatGPT as a code editor
and implementation assistant. It drafted and revised parts of the Python,
Flask, JavaScript, tests, and documentation under my direction. I set the
architecture and acceptance criteria, reviewed AI-assisted modules, refined
the commentary, and directed revisions. I take responsibility for the
submitted design, review, and evidence; I do not claim every line was
written by hand. The local tests exercise the implementation; the live
Confluence access checks are separate.

### What I changed in the generated implementation, and why

These are changes I requested while reviewing the generated work. I defined
what I wanted the revised behavior to do; ChatGPT implemented the revisions
under my direction.

**1. Replace a static code listing with a walkthrough I can present.**
The first version of the tenant-verification page showed an unannotated block
of Python. I asked for an explanation beside the code, with a link from each
note to the lines it describes. In [`demo_console.source()`](demo_console.py),
the revised implementation finds each cue by matching actual source
statements, then computes the line numbers rather than hard-coding them.
In [`findCue()`](templates/code.html), selecting a note highlights that
range and scrolls the source into view. That lets me point directly at the
unauthenticated Cloud ID check, the caller account check, and the distinction
between verifying identity and proving admin privileges. The
[walkthrough test](tests/test_code_walkthrough.py) checks the links and
highlight ranges across the original five annotated views; the tenant and REST views were also
checked interactively in Chrome.

**2. Make the credential path safe to use while presenting.**
I directed the app to use the dedicated test site's token without showing
or storing it in the demo. The [workspace command](app.py) uses a
hidden prompt when the token is not already in the terminal environment.
The browser remains read-only, and the
[tenant verification routine](confluence.py) compares the sandbox Cloud
ID before making an authenticated call, then verifies the expected caller.
This protects against running the demo against the wrong site or account.
The [wrong-site and wrong-caller tests](tests/test_user_management.py)
exercise those stop conditions without making live API requests.

## 2.2 · Group management

The exercise group is **`oxalis-standard-users`**. Its target roster is exactly
`user-1` through `user-4`. The site administrator is deliberately excluded;
this does not modify the site's administrator role, product access, or space permissions.

1. In Atlassian Administration, confirm which four accounts are standard users
   on the dedicated site. Copy their canonical Atlassian account IDs into
   `config.local.json` as `standard_account_ids`, keyed by the four labels.
   Do not guess IDs based on names, emails, or invitations. Do not commit local config.
2. Use a valid scoped token for the test-site administrator. Alongside the
   current-user read scope, the group endpoints list
   `read:group:confluence`, `read:user:confluence`, and `write:group:confluence`.
   See the [Confluence group API](https://developer.atlassian.com/cloud/confluence/rest/v1/api-group-group/).
   The group command prompts without echo when no token is already in the
   environment. The token stays in that command's process; never paste it into
   a shell command or share it in a recording.
3. Run the commands from the project directory in its virtual environment:

   ```sh
   .venv/bin/python -m flask --app app group-management
   .venv/bin/python -m flask --app app group-management --live-check
   .venv/bin/python -m flask --app app group-management --confirm-site YOUR-TEST-SITE.atlassian.net
   .venv/bin/python -m flask --app app group-management --live-check
   ```

To diagnose a failed read without changing the site or the local dashboard receipt,
run `.venv/bin/python -m flask --app app group-management --live-check --trace`. The
trace shows method, hostname, sanitized path, status, and auth scheme only.
No headers, query strings, or tokens are printed.

Preview makes no API calls. Live check only reads. Apply checks the tenant and
caller identity first, reuses the exact group if present, and adds only missing
members. Unexpected members stop the run; nothing is silently removed. If a
request fails mid-run or membership has not propagated, run the live check
before retrying. Success requires exactly four matching IDs and no administrator.
The local dashboard shows the expected design; the terminal supplies live proof.

### Presentation walkthrough

> I started with a dedicated Confluence site so I could test access safely.
> Then I separated the account that administers the site from the four accounts
> I’ll use to test everyday access. I named their group
> `oxalis-standard-users` because it tells you exactly who belongs there.
>
> For me, the important part is the check afterward. I read the roster back
> from Confluence and compare it with the four accounts I intended to add.
> I’m looking for four matches, no extra accounts, and no site administrator.
> That gives me a clean starting point for the space permissions I’ll show next.

Show the preview and the live check separately. Only call membership verified
when the live command reports the exact roster.

## 2.3 · Space configuration

| Identity | Collaborative Workspace | Restricted Workspace |
|---|---|---|
| `admin-user` · Giovanni, Site Steward | Retains default creator/admin access | Only administrator |
| `user-1` · Avery, Workspace Lead | Space administrator | Read only |
| `user-2` · Morgan, Design Reviewer | Read and write | Read only |
| `user-3` · Riley, Content Author | Read and write | Read only |
| `user-4` · Casey, QA Reviewer | Read and write | Read only |

The names are demo aliases, not changes to the real Atlassian accounts.
The CLI creates private spaces before granting direct access to the four users.
It verifies returned assignments and stops if it sees broad, unknown, or extra
permissions. It never silently strips an existing role. On role-based sites,
the default Viewer can comment, so the workflow attempts to create and verify
an exercise-specific View-only role from the tenant permission catalog. On
legacy sites it grants only the necessary individual permissions. If the tenant
is mid-transition between those models, the workflow stops for review rather
than assuming one layer is authoritative. No plan
change, trial enrollment, or charge is performed by this application.

```sh
.venv/bin/python -m flask --app app workspace-management
.venv/bin/python -m flask --app app workspace-management --live-check
.venv/bin/python -m flask --app app workspace-management --confirm-site YOUR-TEST-SITE.atlassian.net
```

Use a valid administrator token, supplied through the hidden terminal prompt.
Review the documented scopes for [space creation](https://developer.atlassian.com/cloud/confluence/rest/v2/api-group-space/),
[space roles](https://developer.atlassian.com/cloud/confluence/rest/v2/api-group-space-roles/) and
[legacy space permissions](https://developer.atlassian.com/cloud/confluence/rest/v1/api-group-space-permissions/).
A tenant mode, permission catalog, entitlement, or unexpected role that the
workflow cannot verify is a stop, not a successful configuration.

## 2.4 · CR-017 | Cascadia Belle change review

Use `--create-page` with the confirmed workspace command after validating the two space matrices. The REST sequence is deliberately ordered:

1. Create a harmless marker page and record its ID locally, even if a later request fails.
2. Apply a temporary allowlist of the provisioning administrator and Morgan. Read it back and stop if any other reader or group appears.
3. Attach the synthetic decision-path PNG and embed it in the real CR-017 body. Confirm the versioned update.
4. Remove the provisioning administrator from the direct reader list, leaving Morgan only. Verify the response, then test the same page URL as Morgan and Riley in separate Confluence sessions. Do not use an admin override as a positive viewer check.

Failure leaves the recorded page ID for manual inspection. Do not clear it and retry blindly. The workspace role and page-restriction controls must be supported by the tenant’s plan. Only synthetic data belongs in the test site.

Sources: [page create/update](https://developer.atlassian.com/cloud/confluence/rest/v2/api-group-page/),
[attachment upload](https://developer.atlassian.com/cloud/confluence/rest/v1/api-group-content---attachments/),
[page restrictions](https://developer.atlassian.com/cloud/confluence/rest/v1/api-group-content-restrictions/).

### Panel walkthrough

> Avery runs the Collaborative Workspace. Morgan, Riley, and Casey can create
> and edit pages there. In the Restricted Workspace, the same four people can
> read, and I keep administration with the site owner. I verify those rules
> before moving on to the page.
>
> Here’s the difference the second rule makes: Morgan can open the CR-017 commercial review
> and see the decision-path image. Riley can edit elsewhere in the space, but when
> Riley follows this exact link, the brief should be off limits. I check from
> both accounts rather than relying on what the administrator can see.

Acceptance checks before presenting:
1. Avery can manage Collaborative space settings; Riley can create a regular
   Collaborative page; Giovanni retains default access.
2. Each standard user can open Restricted but cannot create, edit, comment or
   manage its permissions.
3. Morgan sees the restricted brief and embedded image. Riley and Casey see
   no access. Test Avery in normal access mode; administrative recovery, where
   available, is not the same as being on the direct allowlist.
4. Use separate browser profiles or sessions. Record only demo aliases and
   outcomes, not credentials or account addresses. Mock success is not live proof.

## Technical controls for reviewer questions

Start Flask locally at port 5002 and open [the technical control panel](http://127.0.0.1:5002/technical).
Use the top shortcuts for Atlassian Admin Users and Groups, Confluence Home, All
Spaces, and the administrator's Space Manager. Links open in separate tabs.
Set `demo_org_id` in the ignored local config from the actual organization URL
shown by Atlassian Admin; do not use a Cloud ID in its place.

- Start with the persona table. Open a code excerpt beside the demo; its
  **Open this line in VS Code** action can be used when the desktop app is installed.
- Use **Copy command** to run one step in the existing VS Code terminal. Enter
  any token at the hidden prompt and keep the demo tab on screen while entering it.
- Refresh the applicable Atlassian tab after each write. The dashboard reads
  sanitized local receipts every four seconds; it neither retains tokens nor
  calls Atlassian from the browser. Run `demo-refresh` to capture current group and
  workspace API evidence without writing to Atlassian.
- A direct link appears only after the exercise resource has been confirmed.
  If a write is not authorized or the target is missing, use the directory link
  and state the blocker. The page publication receipt is historical evidence;
  prove access separately by opening the same URL as Morgan and Riley.

## Proof runner and source handoff

- **Keep Flask local:** bind to `127.0.0.1:5002`. The panel is a presentation
  aid; Confluence Cloud enforces the actual permissions. Reviewers cannot open
  your localhost URL, so show the runner by screen share.
- Open [the proof runner](http://127.0.0.1:5002/proof). The anchors
  `#giovanni`, `#morgan`, `#riley`, `#avery`, and `#casey` jump to the five visible account checks. The runner shows
  the same configured Confluence URL for every profile. It does not prove which person is signed in.
- Use two independently authenticated browser profiles for Morgan and Riley.
  Open the same permalink in both. Show the rendered image in Morgan’s session
  and the access denial in Riley’s. Then open the same URL as Avery and Casey
  to show the remaining denials, and as Giovanni to show author Edit. The runner
  links to Confluence; it does not record an automated access test.
- **GitHub is for the sanitized code, not hosting:** never publish the
  original exercise document, tokens, actual user addresses, sandbox IDs,
  local config, evidence/screenshots with identifying data, or `.venv`.
  Review the full Git history before enabling public visibility. If a token
  was exposed, revoke it and issue a new one; an ignore rule is not a cleanup.
- When the repo is ready, configure `github_repo` as `owner/repo` and
  `github_commit` as the full SHA for the checkout being presented, in the
  ignored local config. The dashboard then links to the repository; code
  views link to the matching file and line on GitHub.
  See [GitHub’s permalink instructions](https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files).

## Scenario constellation

Start with the [Confluence requirements constellation](http://127.0.0.1:5002/constellation): sandbox, one administrator and four standard accounts, the group, two spaces, and the page restriction. Compare all five accounts on CR-017 before opening the [ferry workflow](http://127.0.0.1:5002/constellation?view=ferry), the fictional live scenario that connects the scope discrepancy, inspector evidence, shared handoff, private review, and acceptance decision. Select a node to show who owns the decision, what can move forward, and which Confluence record to open. The six-stop decision trail also works as a written run of show, with all five roles and the CR-017 results in one view. Keep technical explanations in reserve and use Confluence links for live evidence. The map uses local JavaScript and canvas and makes no permission changes.
