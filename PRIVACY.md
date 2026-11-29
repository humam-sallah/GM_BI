# Privacy policy

_Last updated: 29 November 2026_

This policy covers the "YouTube content analytics" data pipeline in this repository (Google Cloud project `gamagazine-bi`). It is a personal analytics project run by its owner for the owner's own YouTube channel.

## What the app accesses

The app signs in with Google OAuth and requests **read-only** access to:

- **YouTube Analytics API** (`yt-analytics.readonly`, `yt-analytics-monetary.readonly`): views, watch time, subscribers, traffic sources and estimated revenue of the owner's channel.
- **YouTube Data API** (`youtube.readonly`): the channel's video list, titles, durations and playlists.

The app cannot upload, change or delete anything on YouTube.

## Who uses it

Only the channel owner signs in. The app does not ask other people to sign in and does not collect data about individual viewers; YouTube only provides aggregated statistics.

## Where data goes

- Data is loaded into Google BigQuery inside the owner's own Google Cloud project. The app does not sell data, give it to third parties or use it for advertising.
- The owner may publish aggregated results of the owner's own channel (for example totals per game) in a public dashboard and in this repository's documentation. This is the owner's own choice about the owner's own data, not data passed on by the app.
- The OAuth token is stored only on the owner's computer (or as an encrypted secret for scheduled runs) and is never committed to this repository.

## Retention and removal

Data stays in the owner's BigQuery project until the owner deletes it. Access can be revoked at any time in the Google Account under **Security → Third-party apps with account access**.

## Contact

Questions about this policy: open an issue in this repository.

## Google API Services User Data Policy

The app's use of information received from Google APIs adheres to the [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy), including the Limited Use requirements.
