# Oxalis Senior Technical Specialist take-home exercise

**Giovanni Venegas · Solution architect and technical lead**

Oxalis asked me to use the **Confluence Cloud REST API** to set up a dedicated sandbox, configure users and permissions, and demonstrate what different users can see. The exercise tests whether I can implement an access model, verify it, and explain the outcome to both technical and business stakeholders.

## What the exercise requires

| Step | Required outcome |
| --- | --- |
| **1 · Environment setup** | Create a new Atlassian Cloud test site with Confluence and generate API credentials. Do not use a production environment. |
| **2.1 · User management** | Set up five named identities: one site administrator and four standard users. |
| **2.2 · Group management** | Create a custom group containing exactly the four standard users. Keep the site administrator out of the group. |
| **2.3 · Space permissions** | In **Collaborative Workspace**, make one standard user a space admin and give the other three read/write access. The site admin retains default access. In **Restricted Workspace**, only the site admin administers the space; the four standard users have read-only access. |
| **2.4 · Restricted content** | In **Collaborative Workspace**, publish a page with a meaningful title, body content, and at least one embedded image. Restrict page access to one named user. |
| **3 · Documentation and demo** | Provide source code, setup instructions, and clear attribution for authored and AI-assisted work, including what changed and why. In the panel, demonstrate the solution, explain how permissions work, and discuss trade-offs. |

## How I verified it

I built a Python REST client, Flask commands for repeatable setup, and a local walkthrough. I verified the sandbox and read a published page through the API. I checked the five accounts and four-member group in Atlassian Administration and tested page access in separate signed-in browser profiles. I configured the live sandbox by hand, so I don't count those UI checks as an end-to-end API provisioning run.

**What remains open:** The full space-role matrix is not yet verified. The restricted page has one named standard reader, and I retained Edit as the author, so the demo does not prove literal one-account-only access. See the [requirement crosswalk](#requirement-crosswalk) for the evidence and limits of each check.

**Start here:** [Hands-on Confluence setup](#what-i-configured-in-atlassian-by-hand) · [Live page checks](#december-9-live-page-checks) · [Code walkthrough](#code-walkthrough) · [Local setup](#local-setup-in-the-editor-terminal) · [Attribution](#attribution)

## Why I added the ferry example

The [fictional Cascadia Belle refit](#customer-scenario-cascadia-belle-ferry-refit) gives the permissions a business purpose. The crew needs to update the next shift's instructions, while the commercial estimate stays restricted to the reviewer. I use the scenario to explain why those permissions matter after showing what the assignment asked for and what Confluence actually enforced. The [local demo](http://127.0.0.1:5002/) follows that order.

## What I configured in Atlassian by hand

I created a dedicated Confluence Cloud test site on Free, then activated a Standard trial to configure custom permissions. I used Atlassian Administration for the accounts and group, Confluence for the spaces and pages, and separate signed-in browser profiles to check what each person could do.

| Step | What I did in Atlassian | How I checked it |
| --- | --- | --- |
| **1 · Create the sandbox and five identities** | I set up the test site under my administrator account, prepared four controlled inboxes, and sent invitations through Atlassian Administration. | The Users directory showed five active accounts and one organization administrator. I used separately signed-in profiles for page checks. |
| **2 · Create and verify the roster** | In Atlassian Administration, I created the North Pier Refit Team group (`oxalis-standard-users`) and added the four standard users. | I checked the **Members** tab against the invitation list. I found all four intended accounts and confirmed my administrator account was outside the group. The separate REST lookup returned HTTP 401. |
| **3 · Assign space roles** | I created **Collaborative Workspace** and **Restricted Workspace** with the private preset. In **Space settings → Users**, I set up the intended role model: workspace lead (Avery) as Admin in Collaborative and the other three standard users as Contributors; in Restricted, the site administrator manages the space and the four standard users are intended to be Viewers. | Several accounts had the same display name, so I used their email addresses to match each grant to the intended person. The signed-in checks below cover individual pages. The full space-role matrix remains pending. |
| **4 · Publish the working documents** | I put the refit control desk, QA-029 inspection evidence and SHIFT-04 shift brief in Collaborative. For the CR-017 commercial proposal, I set **Share → General access → Restricted**, granted the commercial reviewer **Can view**, and checked the reader list for the published page. I published the acceptance register in Restricted. | I opened the same CR-017 URL in all five profiles. The commercial reviewer (Morgan) could read it. I could edit as author. Confluence denied the workspace lead, shift brief editor and QA inspector. |
| **5 · Create the scoped API token** | In my Atlassian account, I opened **Security → Create and manage API tokens**, completed email verification, and selected **Create API token with scopes**. I chose Confluence, named the token, set its expiry and selected the scopes. I copied the value when Atlassian displayed it and entered it through the terminal’s hidden prompt. | I paired the token with the issuing account’s email. I obtained the Cloud ID from the test site's `/_edge/tenant_info` endpoint and kept the expected site and caller in the ignored local configuration. `verify-site` confirmed both. `presenter-refresh` read version 2 of the shared desk. [Credential setup and required scopes](#dedicated-site-and-credential-check) |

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
| **Code quality: clean, readable, well-structured** | I separated [Flask routes and CLI](app.py), [Confluence transport and identity](confluence.py), [group](group_management.py) and [workspace/page policy](workspace_management.py), and [shared evidence readback](presenter_evidence.py). The [Flask templates](templates) handle presentation, not authentication. The [tests](tests) exercise those boundaries, and each annotated source line links to the published code. |
| **API usage: Confluence REST** | I verify the dedicated tenant and caller before authenticated operations. The implementation covers site access, groups, space grants, content and page restrictions. The shared-desk read uses the page API and records the returned version. `verify-site` and `presenter-refresh` passed live. The group and space API checks returned 401 in rehearsal; I verified the group roster separately in Atlassian Admin. See the [REST client](confluence.py), [readback](presenter_evidence.py), and [API references](#api-references). |
| **Error handling: API errors and edge cases** | I cap request time and response size, reject unexpected response shapes, and redact traces. The client distinguishes 401, 403 and 429 without automatically retrying. If a write may have succeeded, I inspect the current state or read it back before trying again. The [redacted trace](tests/test_redacted_trace.py), [workspace policy](tests/test_workspace_management.py), and [handoff](tests/test_presenter_writeback.py) tests exercise redaction, permission mismatches, duplicate events, and readback. |
| **Attribution: original work, assistance, and fixes** | I designed and hand-coded the original reusable Three.js constellation for a prior project; it is not bundled here. I led this exercise and used ChatGPT to draft and revise parts of the Python, Flask, JavaScript, tests and docs, including the standalone Canvas adaptation. I directed fixes to credential handling, source-linked annotations, and verification. [Attribution and specific revisions](#attribution) explain what I authored, what was assisted, and why I requested the changes. |
| **Functionality: requirements implemented and verified** | The repository implements the exercise workflows and includes a [local regression suite](tests). The [requirement crosswalk](#requirement-crosswalk) separates implemented paths from observed live results. The full live space-role matrix and literal one-account-only case remain open; offline tests do not prove either one. |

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

Start with the [panel script and live test checklist](#cascadia-belle-panel-walkthrough).

## Panel run of show

The main presentation has three stops: [Walkthrough](http://127.0.0.1:5002/), [Live Proof](http://127.0.0.1:5002/proof), and [Engineering](http://127.0.0.1:5002/technical#run). Use the same review link for the commercial reviewer and the shift brief editor, then open the shared shift brief as the editor. Login emails and copy links sit under Presenter controls. Both constellation maps, the five role desks, the detailed source tabs, and the offline rehearsals remain available for questions.

1. **Show the assignment in Atlassian.** From [What I configured and how I verified it](http://127.0.0.1:5002/#requirements), open the user directory, group Members tab, Confluence space manager and both spaces, then the published restricted page. The links use the presenter’s local sandbox settings and require the appropriate Atlassian sign-in. Note where evidence comes from Admin, signed-in page checks, or the REST API. The full workspace role matrix remains pending.
2. **Compare actual access.** From [Live Proof](http://127.0.0.1:5002/proof), open the same review URL as the commercial reviewer and the shift brief editor. Confirm the same page ID. The reviewer sees the page and diagram; the editor is denied. I retained direct Edit access as the author.
3. **Apply the setup to a fictional customer.** Open the [ferry workflow](http://127.0.0.1:5002/#run) and show why the crew can update shared instructions without seeing the commercial estimate. Then open the acceptance register as the QA inspector to show the hold decision and the request-to-edit prompt.
4. **Show the implementation.** Use [Engineering](http://127.0.0.1:5002/technical#run) for the terminal, readback, error rehearsal, and annotated source.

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
| Live proof checklist | [proof runner template](templates/proof.html), [tests](tests) |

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

**Giovanni Venegas · Solution architect and technical lead**

I designed the access model, configured the Confluence site, and reviewed every module in the Flask application. I set the acceptance criteria and checked the results across five signed-in accounts. The crew could keep updating its shift brief while the commercial estimate stayed with the named reviewer and me as the page author.

**Implementation and code review.** I used ChatGPT to draft and revise portions of the Python, JavaScript, tests and documentation. I reviewed the Flask commands, REST client, permission logic, error handling and presentation code. I traced requests to Confluence, added comments explaining why each check was there, and decided which changes were ready to include.

**A decision I made during review.** I required the publication command to create a placeholder and read the access list back from Confluence before adding the estimate or its diagram. If the list includes an unexpected reader, publication stops. I checked the test that introduces an extra reader and confirms the command sends neither the diagram nor the proposal. This protects the estimate during the few steps it takes to publish the page. [Publication logic](workspace_management.py) · [Unexpected-reader test](tests/test_workspace_management.py)

**Original visual design.** I designed and hand-coded the original Three.js constellation for an earlier modernization project. For this exercise, I reused its interaction design and directed the standalone JavaScript Canvas adaptation with ChatGPT’s assistance. The original Three.js source is not bundled here.

### What I changed in the generated implementation, and why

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
> I checked the Members tab in Atlassian Administration and matched all four standard accounts to my intended roster. My administrator account was outside that group. When the separate group API lookup returned HTTP 401, I recorded the API check as pending.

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
  **Open in GitHub** action goes to the exact published file and line.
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

## Cascadia Belle panel walkthrough

### 1. Walkthrough | The original Oxalis assignment

I start with what I configured in the dedicated Confluence sandbox: five accounts, the standard users group, two workspaces, and a published page with an embedded diagram and restricted access. The [Walkthrough](http://127.0.0.1:5002/#requirements) opens the actual Atlassian records and distinguishes what I verified from checks still open.

The [North Pier Shipyard case](http://127.0.0.1:5002/#run) is a separate extension. The inspection, estimate, and schedule are fictional exercise data; the pages and access decisions are live in Confluence.

### 2. Live Proof | One proposal, two accounts

I start with two signed-in Chrome profiles. In each, I confirm the identity in Confluence and open the same CR-017 page ID. Then I use the editor’s profile to open SHIFT-04. Those three actions show both sides of the decision. [Live Proof](http://127.0.0.1:5002/proof)

| Signed-in role | Action | What I observed in Confluence |
| --- | --- | --- |
| Commercial reviewer (Morgan) | Open CR-017 | The proposal and diagram opened. The estimate was $18,400 and one additional shift. |
| Shift brief editor (Riley) | Open the same CR-017 link, then open SHIFT-04 for editing | Confluence locked the proposal. The shift brief opened with an editable body and an **Update** button. I closed it without saving. |
| Workspace lead (Avery) | Open CR-017 | Confluence denied access to the estimate. |
| QA inspector (Casey) | Open CR-017, read the acceptance register, then follow the register’s edit link | Confluence locked the proposal. The inspector could read the hold decision. The edit link returned to the register with **“Ask to edit this content?”** |
| Site administrator and page author (Giovanni) | Open CR-017 | I retained direct edit access as the author. The commercial reviewer was the only standard user who could read the proposal. |

### 3. Engineering | One decision in the code

> I reviewed the order in which the integration publishes a restricted page. If it uploads the estimate first, someone could see it before the restriction is in place. I required the command to start with a placeholder and read back the audience before attaching the diagram or writing the proposal. The test introduces an extra reader and confirms publication stops at that point.

For the live API example, I verified the expected site and caller, then read version 2 of the shared control desk. I confirmed the four-person group in Atlassian Administration. The group and space API checks returned HTTP 401, so the full workspace role matrix remains pending. [Engineering](http://127.0.0.1:5002/technical#run) · [Publication code](workspace_management.py) · [Publication test](tests/test_workspace_management.py)

[Manual Confluence setup](#what-i-configured-in-atlassian-by-hand) · [Implementation and attribution](#attribution) · [Control desk draft](docs/ferry-refit/01-control-desk.md) · [Commercial review draft](docs/ferry-refit/02-cr-017-restricted-review.md) · [Acceptance register draft](docs/ferry-refit/03-acceptance-register-read-only.md)
