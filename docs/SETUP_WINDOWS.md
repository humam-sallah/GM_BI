# Phase 1 setup on Windows (step by step)

Do these once. Expect about 30–45 minutes, plus waiting time for the full history download.

## 1. Put the project in a simple folder

Copy the whole `gamagazine-bi` folder to a short path, for example `C:\Projects\gamagazine-bi`.
Avoid OneDrive and Desktop folders: sync tools sometimes lock files.

Open VS Code → **File → Open Folder** → choose `C:\Projects\gamagazine-bi`.
Open a terminal inside VS Code: **Terminal → New Terminal** (it's PowerShell).

## 2. Check Python

```powershell
python --version
```

You need 3.11, 3.12 or newer. If you get an error, install Python 3.12 from python.org and **tick "Add python.exe to PATH"**.

## 3. Create the virtual environment (a private Python just for this project)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell says *"running scripts is disabled on this system"*, run this once, then try again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

When it works, your prompt starts with `(.venv)`. Activate it every time you open a new terminal.

Then install the libraries:

```powershell
pip install -r requirements.txt
```

## 4. Secrets and settings

1. Rename the OAuth JSON you downloaded to `client_secret.json` and move it into the project's `secrets` folder.
2. Create your settings file:
   ```powershell
   copy .env.example .env
   ```
3. Open `.env` in VS Code and set `GCP_PROJECT_ID` to your project **ID**. Find it in Google Cloud on the project picker; it looks like `gamagazine-bi-123456`.

## 5. Google Cloud checks (in the browser)

- **Billing** is enabled on the project. The BigQuery sandbox deletes tables after 60 days and doesn't allow DELETE statements.
- **Budget alert:** Billing → Budgets & alerts → €1.
- **APIs enabled:** YouTube Analytics API, YouTube Data API v3, BigQuery API.
- **OAuth consent screen → Data access:** add the BigQuery scope `https://www.googleapis.com/auth/bigquery` next to your three YouTube scopes. One login then covers YouTube and BigQuery.
- **Test users:** your Google account is listed.

## 5b. BigQuery robot user (service account)

Your channel login reads YouTube, but if Gamagazine is a Brand Account it has no rights in your Cloud project. So BigQuery gets its own identity:

1. Google Cloud → **IAM & Admin → Service Accounts → Create service account**. Name: `gamagazine-bq-loader`.
2. Grant roles: **BigQuery Data Editor** and **BigQuery Job User** → Done.
3. Click the new service account → **Keys → Add key → Create new key → JSON**.
4. Move the downloaded file to `secrets\` and rename it to `bq_service_account.json`.

## 6. First run: the setup check

```powershell
python -m gamagazine_bi.check_setup
```

A browser window opens:

- Choose the Google account that owns Gamagazine. If you are asked to pick a channel or Brand Account, pick **Gamagazine**.
- You'll see *"Google hasn't verified this app"*. That's expected for your own app: click **Advanced → Go to Gamagazine BI Pipeline (unsafe)**. It is your own code.
- Tick all the requested permissions and continue.

You should see four OK lines: login, channel name and stats, last-7-days views and revenue, and the BigQuery dataset.

If step 2 says "No channel": delete `secrets\token.json` and run again, choosing the Gamagazine channel this time.

## 7. Small test load

```powershell
python -m gamagazine_bi.ingest --mode backfill --limit-videos 3
```

Then open **BigQuery in the Google Cloud console** → your project → `raw_youtube`. Click a table → **Preview**. Check that `video_daily` has rows for 3 videos.

Look at the `_load_log` table: every report should be `success`, or `skipped` for `video_impressions_daily` if YouTube refuses those metrics.

## 8. Full history

```powershell
python -m gamagazine_bi.ingest --mode backfill
```

With about 880 videos this makes a few thousand API calls and can take 30–90 minutes. You can leave it running. Re-running is safe: it replaces what it loads and never duplicates.

## 9. After it works

- **OAuth consent screen → Publish app.** In Testing mode the login expires every 7 days, which would break the daily automation in Phase 4.
- **Save your work to GitHub:**
  ```powershell
  git init
  git add .
  git status          # make sure .env and secrets\ are NOT listed
  git commit -m "Phase 1: YouTube to BigQuery ingestion"
  ```
  Then create an empty repository called `gamagazine-bi` on github.com and follow its "push an existing repository" instructions.

## Common errors

| Message | Fix |
|---|---|
| `Missing settings in .env: GCP_PROJECT_ID` | You didn't create `.env` or didn't fill it in |
| `OAuth client file not found` | `client_secret.json` isn't in `secrets\` or has a different name |
| `403 ... has not been used in project ... or it is disabled` | Enable that API in Google Cloud and wait 2 minutes |
| `403 ... insufficient authentication scopes` | Delete `secrets\token.json`, run again, tick all permissions |
| `Billing has not been enabled` / `DML ... not supported in the free tier` | Enable billing on the project (your €1 budget alert protects you) |
| `Dataset ... exists in US` | Dataset was created in another location. Delete it, or set `BQ_LOCATION` to match |
| A video query fails with `!` but others work | Usually a deleted or private video. It is logged in `_load_log` and can be ignored |
