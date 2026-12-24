# Interface redesign: notes for review

## Routes and features found

`/health`, `/health/ready`, `/metrics`; auth register, login, logout; `DELETE /api/account`; documents upload, list, preview, delete, analyze; `/api/demo/sample-workspace`; summary; analyses list, review update, PDF and CSV reports; feedback create and list. Four text-only routes (`bills/parse-text`, `policies/retrieve`, `claims/checklist`, `bills/export.csv`) were not used by the old UI and are still not used.

**No routes, request or response schemas, database tables or dependencies changed.** `api.py` changes are wording only, in error messages and one docstring.

## UX audit of the previous interface

| Problem | Change |
|---|---|
| Sidebar "API URL" field let any visitor point the Streamlit server, and the bearer token sent with it, at any address | Removed. `SEHATSAATHI_API_URL` only |
| Signing out kept the analysis and document preview in session state for the next sign-in in that tab | Sign-out, expiry and account deletion clear everything except language |
| Raw exception text (including internal addresses) shown in errors | Translated messages with a recovery step |
| Hindi covered a handful of strings | All interface copy is in `i18n.py`, with a parity test |
| Dark-mode devices mixed a dark theme with light custom CSS | Light theme set in `.streamlit/config.toml` |
| Wide editable grid was hard to use on a phone | One card per bill line, policy references beside it |
| Each "Analyze" made another saved analysis, and reopening was not possible | The latest check opens by default; "Make a new check" is explicit |
| History fetched a PDF and CSV for every entry on every rerun, and showed raw JSON | Files are prepared on request; readable table |
| Delete had no confirmation | Two-step confirmation that says what else is deleted |
| `streamlit run app/ui.py` could not import `app` | `ui.py` adds the project root to the path |

Design choices: warm off-white surfaces, deep teal for actions, marigold used only as an accent and focus ring, system fonts (no CDN), status always written in words with a symbol.

## Flow map

| Screen and action | API route |
|---|---|
| Sign in / Create account | `POST /api/auth/login`, `/register` |
| Sign out | `POST /api/auth/logout` |
| Home progress, counts, recent work | `GET /api/summary`, `GET /api/documents` |
| Load example bill and policy | `POST /api/demo/sample-workspace` |
| Save bill / Save policy | `POST /api/documents/upload` |
| Document list, search, filter | `GET /api/documents` (filtering is in the UI) |
| View text / original bill text | `GET /api/documents/{id}/preview` |
| Delete document | `DELETE /api/documents/{id}` |
| Check this bill / Make a new check | `POST /api/documents/{id}/analyze` |
| Open a saved check, policy references, checklist | `GET /api/analyses` |
| Save my review (unticked lines are omitted) | `PUT /api/analyses/{id}/review` |
| Download these lines (CSV) | none; built from the lines on screen, same columns as before |
| Prepare PDF summary / full spreadsheet | `GET /api/analyses/{id}/report.pdf`, `.csv` |
| Send feedback, feedback counts and notes | `POST /api/feedback`, `GET /api/feedback` |
| Delete account | `DELETE /api/account` |

## Before deploying

1. The Dockerfile and compose file were not in the handoff. Confirm they copy `.streamlit/` and all of `app/` (including `app/views/`). Without the config, dark-mode devices will look wrong and the upload widget will advertise 200 MB.
2. `render.yaml` is unchanged on purpose: renaming `sehatsaathi-demo` would create a new service and URL.

## Manual verification checklist

Run these checks on the local app and hosted service before relying on the redesign. The Claude-provided checklist has not been independently verified in this repository session.

- [ ] Desktop 1280 px and mobile 375 px: no horizontal overflow on any screen
- [ ] A real phone and a tablet, including the on-screen keyboard
- [ ] English and Hindi on every signed-in screen
- [ ] A Hindi speaker reads the copy for naturalness
- [ ] Create account, short password, wrong password, sign out
- [ ] Load examples, check, edit amount, untick a line, save
- [ ] PDF and both CSV downloads; feedback
- [ ] Local mode: upload, add line, rename line, delete document, unreadable bill, delete account
- [ ] Service unreachable then retry; expired session
- [ ] Hosted mode: no upload controls, no free-text notes or line editing
- [ ] Keyboard-only pass and a screen reader (not tested)

## Incomplete or limited

- Checklist items cannot be ticked off: the backend has nowhere to store that. It reflects words found when the bill was checked, and editing lines does not recompute it, the policy references or the server's duplicate list.
- Policy matching is keyword overlap on sentences. In the example, only "Room charge" gets references.
- The PDF is English-only, cannot render Hindi text and wraps mid-word (`api.py`, Helvetica).
- Refreshing the browser signs you out (token lives in Streamlit session state, as before). Unsaved edits are lost on refresh, sign-out or expiry.
- No password recovery.
- History is limited to the 30 most recent checks by the store; the home count shows "30+".
- Uploading the same file twice creates two documents.
- `GET /api/summary` returns full recent analyses; fine now, worth trimming if bills grow large.
