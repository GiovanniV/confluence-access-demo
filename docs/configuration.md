# Sandbox configuration and evidence

**Giovanni Venegas · Configuration design notes**

I separate the public example from the sensitive sandbox settings. The [strict JSON example](../config.example.json) includes documentation as an ordinary JSON value, not JavaScript-style comments. The app reads the declared settings and ignores the documentation.

| Setting | Why it is there |
| --- | --- |
| `site` | I use the hostname of a dedicated test sandbox, never production. |
| `cloud_id` | I compare this identifier to the public tenant lookup before sending credentials. |
| `admin_account_id` | I verify that the current authenticated caller matches this expected account before using any administrative workflow. |
| `admin_email` | I pair this sandbox email with its scoped token for basic authentication. The token is not stored in the configuration. |
| `standard_emails` | I keep four separate inboxes in role order so invitations and status lookups can be tied to the intended test account. |
| `standard_account_ids` | I use stable Atlassian account IDs for assignments, not display names. I verify the roster and exclude the administrator before writing. |
| `demo_org_id` | I use the organization ID to construct local shortcuts to Atlassian Admin. It does not grant access. |
| `github_repo` | I use the public owner/repository slug for source links. Private settings and receipts stay out of Git. |
| `github_commit` | I pin file and line links to the full published commit so they agree with the source I present. |
| `presenter_login_emails` | Optional, local-only mapping from each demo role to the login email shown on the owner’s machine. |
| `presenter_group_id` | Optional, local-only group ID for the Members tab shortcut; browser access is still enforced by Atlassian. |
| `pilot_playbook_path` | Optional, local-only reviewed OXCOLLAB control desk path. Shared readback is limited to this approved page. |
| `pilot_review_path` | Optional, local-only CR-017 link. Flask never reads or displays its private page body. |
| `pilot_qa_path` | Optional, local-only QA evidence link; it must be in Collaborative Workspace. |
| `pilot_shift_path` | Optional, local-only shift brief link; it must be in Collaborative Workspace. |
| `pilot_acceptance_path` | Optional, local-only register link; it must be in Restricted Workspace. |

## What I do not put in configuration

- A real API token. The CLI can prompt without echoing it. Flask does not use it to authenticate a browser.
- Real account details in this public repository. Local persona labels are demonstration context; actual permissions come from Confluence.
- Proof of access in a link. An asserted or saved page ID does not show what a browser session can read or edit.

## Local receipts

The group and space receipts record specific checks, rather than authorizing changes. The presenter snapshot stores a timestamp, the source version, and selected shared-page excerpts, not the protected CR-017 body. Both are local files. The page-creation ledger protects against accidentally creating a duplicate after an uncertain response.
