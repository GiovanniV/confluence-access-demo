# Oxalis Senior Technical Specialist take-home exercise

This project implements a local Flask walkthrough and Confluence REST commands for **user verification and invitations, group membership, two workspace access models, and a single-reader page with an embedded image**. The dashboard is read-only. Live changes run through the CLI against a dedicated Atlassian test site. Local tests exercise the workflows without credentials; they are not proof of the live access result.

### Review the source

| Topic | Start here |
| --- | --- |
| Flask entry point and credential boundary | [app.py](app.py), [confluence.py](confluence.py) |
| Group membership | [group_management.py](group_management.py) |
| Workspace permissions and page restrictions | [workspace_management.py](workspace_management.py) |
| Interactive access map | [constellation model](constellation.py), [local JavaScript](static/constellation.js) |
| Live proof checklist | [proof runner template](templates/proof.html), [tests](tests/) |

The source is intended for inspection. The presenter runs the dashboard on localhost; this repository does not host the application or contain the real test-tenant configuration.

## Requirement and verification

| Identity label | Expected site access | How to verify |
| --- | --- | --- |
| admin-user | Administrator | New site bootstrap owner; confirm in Atlassian Administration and verify API identity |
| user-1 through user-4 | Standard Confluence users | Request invites individually, accept through controlled test inboxes, sign in and confirm role in Atlassian Administration |

The dedicated site's first administrator is bootstrapped when creating the site, not created or elevated by this script. Labels above are local demonstration aliases, not credentials or changes to Atlassian profiles. A site invite isn't a password or proof of activation. The experimental invite endpoint does not explicitly assign privilege levels. Confirm standard product access and no administrative roles in Atlassian Administration. Do not invite real coworkers or use a production site. If the experimental endpoint is unsupported, use the site's admin UI for the identities and explicitly document the manual exception.

## Local setup in the editor terminal

```zsh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp config.example.json config.local.json
python -m unittest discover -s tests -v
python -m flask --app app run --host 127.0.0.1 --port 5002
```

Open http://127.0.0.1:5002. Use a second terminal for CLI work. The dashboard does not need credentials.

## Dedicated site and credential check

1. Create a new, disposable Atlassian Cloud site and bootstrap one admin. Confirm the actual hostname and [Cloud ID](https://support.atlassian.com/jira/kb/retrieve-my-atlassian-sites-cloud-id/), and use the expected admin account ID. Fill in the ignored local JSON with these. For site verification only, leave the standard email list empty. Before any status or invite operations, provide four distinct inboxes you control. The configured email is the identity that owns the token.
2. Create a short-lived scoped [Atlassian API token](https://support.atlassian.com/atlassian-account/docs/manage-api-tokens-for-your-atlassian-account/) with scopes appropriate for the operations. The current user API documents granular `read:content-details:confluence`; both experimental access operations currently document `read:configuration:confluence`. Independently verify the actual scope and plan availability in your test tenant. Revocation and expiry are normal controls. Nothing reads or serves a token from a file.
3. In an activated **zsh** terminal, turn off tracing and paste the token only into the hidden input, not into the command:

```zsh
set +x
read -rs 'ATLASSIAN_API_TOKEN?Scoped Atlassian token (hidden): '
printf '\n'
export ATLASSIAN_API_TOKEN
python -m flask --app app verify-site
python -m flask --app app user-status
python -m flask --app app invite-user 1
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

**Giovanni Venegas · Project lead and solution designer**

I led the technical work and reviewed it step by step. My decisions shaped
the design: what the app can change, where it can run, and what I need to see
before I call a permissions change successful.

| Engineering decision I led | How it shows up in the implementation |
| --- | --- |
| **Keep the system small.** I chose a local Flask app calling Confluence directly, with a dedicated test site and no separate API service or hosted demo. | [The Flask CLI](app.py) handles the operations; the browser presents the walkthrough and readbacks without writing to Atlassian. |
| **Protect credentials and scope changes.** I oversaw token handling and kept changes confined to the test site. | [The REST client](confluence.py#L103) checks the tenant and caller. The CLI accepts tokens through a hidden prompt and requires explicit confirmation of the target site before applying changes. |
| **Separate membership from authority.** I directed the five-account setup and kept the site administrator outside the standard-user group. I used distinct personas to explain the difference between a space role and a page restriction. | [Group reconciliation](group_management.py) checks the exact roster. [Workspace and page configuration](workspace_management.py) applies the two access models and a single named reader. |
| **Require evidence, not just a successful request.** I designed the demo so I could show what each user actually sees. | [The proof runner](templates/proof.html) uses the same page URL for Morgan and Riley. Avery's space administration is demonstrated separately from the direct reader list. |
| **Make the design inspectable.** I directed the switch to a constellation and asked for notes that link to the exact source statements behind each decision. | The [architecture map](constellation.py) connects the controls, and the [annotated code view](templates/code.html) shows what each one does. |

**Original source I brought to the project.** I designed and hand-coded the
original reusable Three.js constellation for an earlier modernization demo.
Its interaction design is the foundation for this exercise’s constellation.
The standalone JavaScript/Canvas adaptation is in this repo; my original
Three.js source is not bundled here.

**Code editing and implementation support.** I used ChatGPT as a code editor
and implementation assistant. It drafted and revised parts of the Python,
Flask, JavaScript, tests, and documentation under my direction. I set the
architecture and acceptance criteria, reviewed each iteration, and directed
the revisions. The local tests exercise the implementation; the live
Confluence access checks are separate.

### What I changed in the generated implementation, and why

These are changes I requested while reviewing the generated work. I defined
what I wanted the revised behavior to do; ChatGPT implemented the revisions
under my direction.

**1. Replace a static code listing with a walkthrough I can present.**
The first version of the tenant-verification page showed an unannotated block
of Python. I asked for an explanation beside the code, with a link from each
note to the lines it describes. In [`demo_console.source()`](demo_console.py#L156),
the revised implementation finds each cue by matching actual source
statements, then computes the line numbers rather than hard-coding them.
In [`findCue()`](templates/code.html#L28), selecting a note highlights that
range and scrolls the source into view. That lets me point directly at the
unauthenticated Cloud ID check, the caller account check, and the distinction
between verifying identity and proving admin privileges. The
[walkthrough test](tests/test_code_walkthrough.py#L7) checks the links and
highlight ranges across all five views; the tenant and REST views were also
checked interactively in Chrome.

**2. Make the credential path safe to use while presenting.**
I directed the app to use the dedicated test site's token without showing
or storing it in the demo. The [workspace command](app.py#L137) uses a
hidden prompt when the token is not already in the terminal environment.
The browser remains read-only, and the
[tenant verification routine](confluence.py#L103) compares the sandbox Cloud
ID before making an authenticated call, then verifies the expected caller.
This protects against running the demo against the wrong site or account.
The [wrong-site and wrong-caller tests](tests/test_user_management.py#L15)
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
   python -m flask --app app group-management
   python -m flask --app app group-management --live-check
   python -m flask --app app group-management --confirm-site YOUR-TEST-SITE.atlassian.net
   python -m flask --app app group-management --live-check
   ```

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

## 2.4 · Design Review Brief: Access Before Release

Add `--create-page` to the confirmed workspace command after validating both
spaces. The program creates the page, uploads a generated PNG and embeds it in
the page body, then sets Morgan as the single named reader. It uses only
synthetic content: there is a short interval between initial page publication
and the final restriction. Never use confidential material for this test.
The command records the page ID locally to avoid duplicate creation after a
timeout or admin lockout. If the last write cannot be verified, inspect that
page rather than clearing the record and retrying blindly.

Sources: [page create/update](https://developer.atlassian.com/cloud/confluence/rest/v2/api-group-page/),
[attachment upload](https://developer.atlassian.com/cloud/confluence/rest/v1/api-group-content---attachments/),
[page restrictions](https://developer.atlassian.com/cloud/confluence/rest/v1/api-group-content-restrictions/).

### Panel walkthrough

> Avery runs the Collaborative Workspace. Morgan, Riley, and Casey can create
> and edit pages there. In the Restricted Workspace, the same four people can
> read, and I keep administration with the site owner. I verify those rules
> before moving on to the page.
>
> Here’s the difference the second rule makes: Morgan can open this design
> brief and see the diagram. Riley can edit elsewhere in the space, but when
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

## Present from the control panel

Start Flask locally at port 5002 and open [the control panel](http://127.0.0.1:5002/).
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
  `#morgan`, `#riley`, and `#avery` jump to the three checks. The runner shows
  one canonical Confluence URL only when the application has a verified
  publication receipt. It does not prove which person is signed in.
- Use two independently authenticated browser profiles for Morgan and Riley.
  Open the same permalink in both. Show the rendered image in Morgan’s session
  and the access denial in Riley’s; use Avery to show space administration is
  separate. The checkboxes are presenter notes, not live API evidence.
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

## 3D architecture constellation

From the running local app, open [Access Constellation](http://127.0.0.1:5002/constellation).
Select a node or follow the eight-step sequence: Flask → REST verification →
test identities → standard-user group → Collaborative and Restricted spaces →
restricted page → proof. Drag the diagram to orbit, use the rotation buttons,
or present the ordered step list. The relationship list also works without the
3D view. Deep links such as `/constellation#OXCOLLAB` open the corresponding
inspector. The diagram uses local JavaScript and canvas, with no CDN, GPU
dependency, or external 3D asset. It never makes permission changes.
