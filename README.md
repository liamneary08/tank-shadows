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

`app/everyday.js` holds the gas pages, trip cost, Tank of the day and the teacher kit.

## Gas prices

`23_gas.py` forecasts next Monday's average pump price for 28 areas from recent pump and wholesale prices, both from the EIA. An area gets a call only if, since 2023, its forecast beat "no change" by at least 10% and got the direction right at least 70% of the time. Every call is saved in `app/calls.csv` as first published. Local events shown on **Why prices moved** are added by hand in `app/notes.json`.

## Tank of the day

113 USDA aerial photos of tanks at Cushing, Oklahoma, from 2021 and 2025. Each answer compares the shadow inside the tank with the one on the ground, measured from the photo and checked by eye.

## Percent full

`percent_fix.py` corrects the satellite percentages, which ran too high until December 31, 2026. The file explains how.

## Optional

- **Weekly email:** the Thursday run posts a release, and GitHub emails it to people who chose **Watch > Custom > Releases**. `app/feed.xml` carries the same text.
- **Visitor counter:** create a free site at goatcounter.com, then put its code in the `counter` meta tag in `app/index.html`.
- **Your own address:** buy a domain, then add it under **Settings > Pages > Custom domain**. Update the address in `24_weekly.py`, `alerts.py` and the `og:` tags in `app/index.html` too.

## Email alerts

When a check on the watch list turns unusual, `alerts.py` opens an issue here, once per reading. To get those by email, choose **Watch > Custom > Issues** at the top of this repository. `python alerts.py --dry-run` prints what it would post.

## Limits

- Every tank is assumed to be 14.6 m tall.
- Only Cushing has its own official weekly figure. Accuracy elsewhere is unknown.
- The radar method was chosen after trying about 25 versions on 2023 to 2026 data.
- It does not predict oil prices. The pump price forecast is a separate method that doesn't use satellites, and it covers one week ahead.

## Data

U.S. Energy Information Administration; modified Copernicus Sentinel data, via Earth Search and Microsoft Planetary Computer; aerial photos from the USDA National Agriculture Imagery Program; tank outlines © OpenStreetMap contributors, available under the Open Database License.
