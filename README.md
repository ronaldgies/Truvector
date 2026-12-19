# Truvector

Website for truvectorindustries.com, hosted on Cloudflare Pages.

## Layout

| Path | What it is |
|---|---|
| `public/` | The website. Cloudflare publishes only this folder. |
| `public/index.html` | Home page (edited by hand). |
| `public/capex-dashboard.html` | CapEx dashboard. **Generated. Do not edit by hand.** |
| `data/fred.json` | Numbers pulled from FRED. Written by the weekly job. |
| `data/manual.json` | Release figures (ISM PMI, machine tool orders, Beige Book), proposed by the twice-monthly job. Changes only by approved edit. |
| `scripts/` | `update_data.py` (FRED pull), `build_dashboard.py` (page builder), `check_manual.py` (sanity check for release figures), `notify.py` (failure emails). |
| `templates/` | Shared styling for the dashboard. |
| `.github/workflows/update-data.yml` | Runs every Monday, on demand, and whenever `data/manual.json` changes. |
| `.github/workflows/propose-manual-update.yml` | Runs on the 4th and 15th of each month and on demand. Claude looks for newer release figures and opens a pull request for approval. |

## Cloudflare Pages settings

- Production branch: `main`
- Build command: *(leave empty)*
- Build output directory: `public`

## Approving a release figures update

On the 4th and 15th of each month, just after the sources publish, the **Propose CapEx
release figures update** job asks Claude to look for newer
ISM PMI, machine tool order (USMTO) and Beige Book figures. If any are out, it edits
`data/manual.json`, checks the numbers are plausible, and opens a pull request titled
"Approve new CapEx release figures". GitHub emails you when it opens. The pull
request shows each old and new figure with the page it came from.

- **Approve:** open the pull request (the GitHub phone app works) and tap **Merge**.
  The dashboard rebuilds and Cloudflare publishes it in about a minute.
- **Reject:** tap **Close**. Nothing changes.

No new release figure goes live without that merge. If nothing new was published, no pull
request is opened. The page shows a "Review due" notice if the release figures are more
than 45 days old. You can also start the job by hand from the Actions tab (Run workflow).

### One-time setup

1. A repository secret named exactly `ANTHROPIC_API_KEY` holding an Anthropic API key
   (Settings, Secrets and variables, Actions). Each run (24 a year) is billed to that key.
2. Settings, Actions, General, Workflow permissions: tick **Allow GitHub Actions to create
   and approve pull requests**, then Save. Without this the job cannot open the pull request.

## If a scheduled job fails

GitHub emails the repository owner. The job refuses to publish stale, missing or implausible
data and leaves the previous page in place, so a failure never puts bad numbers on the site.
Open the **Actions** tab to read the error. The most common cause is a missing or expired
`FRED_API_KEY` secret.

## Brand mark

`templates/mark.html` holds the shared SVG definitions (detailed Vector mark and hero construction). The dashboard builder embeds it automatically. `public/index.html` carries a pasted copy, so if you change the mark, update both. Page colour is a Machined Silver (#A6ABB1) gradient set in `templates/site.css`.

## Email notifications

`scripts/notify.py` emails a message when a scheduled job fails (`update-data.yml` and
`propose-manual-update.yml`). The recipient is the repository **variable** `NOTIFY_EMAIL`.
To change the address, edit that variable in GitHub (Settings, Secrets and variables,
Actions, Variables). Sending needs four **secrets**: `SMTP_SERVER`, `SMTP_PORT`,
`SMTP_USERNAME`, `SMTP_PASSWORD`. Until they are set, the step skips quietly. GitHub also
emails the repository owner when a scheduled job fails.

Publish notices come from Cloudflare, not GitHub: in the Cloudflare dashboard, open
Notifications, add one for Pages project deployments, and pick the `website` project.
(An earlier GitHub job waited for publish reports that Cloudflare never sends, so it was removed.)
