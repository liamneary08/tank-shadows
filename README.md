# Tank Shadows

How full are the world's oil tanks? This site estimates it at 12 hubs and refineries from free satellite photos (roof shadows) and radar (wall echoes), checks Cushing, OK against official U.S. figures, and shows how often it is wrong.

A student research project, not investment advice.

## Put it online

1. Create a **public** repository on GitHub named `tank-shadows` and upload everything in this folder, including `.github`.
2. In the repository, open **Settings > Pages** and set **Source** to **GitHub Actions**.
3. Open **Actions > Refresh and publish > Run workflow**.

The site appears at `https://YOUR-NAME.github.io/tank-shadows/`. It then refreshes every Thursday on its own. If a refresh fails, the last good version stays up and GitHub shows the failed run under **Actions**.

## How it works

`refresh.sh` runs every step in order. It downloads only new images and measures them, then rebuilds `app/`, which is the whole website. Past measurements live in `data/history`, so the images themselves aren't stored. To preview: `python -m http.server -d app`.

Keep `data/radar_model_cushing_34.json` as it is. The Cushing radar model was locked on December 31, 2026, so 2027 is its first fair test. Never edit `app/archive.csv`, which records every number as first published.

`app/index.html` holds the pages, `app/style.css` the design, and `app/features.js` the page switching, list tester, games, comparison and 2027 scorecard.

## Email alerts

When a check on the watch list turns unusual, `alerts.py` opens an issue here, once per reading. To get those by email, choose **Watch > Custom > Issues** at the top of this repository. `python alerts.py --dry-run` prints what it would post.

## Limits

- Every tank is assumed to be 14.6 m tall.
- Only Cushing has its own official weekly figure. Accuracy elsewhere is unknown.
- The radar method was chosen after trying about 25 versions on 2023 to 2026 data.
- It does not predict oil prices.

## Data

U.S. Energy Information Administration; modified Copernicus Sentinel data, via Earth Search and Microsoft Planetary Computer; tank outlines © OpenStreetMap contributors, available under the Open Database License.
