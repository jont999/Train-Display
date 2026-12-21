# Oxted Train Display

Static page for a Seeed reTerminal E1001 (800 x 480). Shows Oxted arrivals and departures.
The page is 800 x 380 and sits under the native Seeedash weather header.

- `build_data.py` fetches National Rail boards from the Rail Data Marketplace and writes `site/data.json`.
- `site/index.html` reads `data.json` and shows it. It warns when data is older than 20 minutes.
- `.github/workflows/pages.yml` refreshes and publishes the site to GitHub Pages every 5 minutes.

## Rail data setup

1. Register at https://raildata.org.uk and subscribe to **Live Arrival and Departure Boards** (the public one, not the Staff Version).
2. Copy the consumer key from the product page.
3. In GitHub: Settings > Secrets and variables > Actions > New repository secret. Name it `RDM_API_KEY`.
4. Compare the URL on the product's Specification tab with `BASE` in `build_data.py`. If it differs, add an Actions **variable** (not a secret) named `RDM_BASE_URL`, ending at `/api/20220120`.

Never commit the key. This repository is public.

## Pickup settings

Add options to the page address in the Seeedash HTML widget:

`https://jont999.github.io/Train-Display/?drive=15&buffer=5&pickup=17:19`

- `drive`: minutes to drive to the station (default 15).
- `buffer`: extra minutes to allow (default 5).
- `pickup`: scheduled arrival time of the train to collect, for example `17:19`. If left out, the page picks the next arrival you can still reach in time.

The top bar shows `LEAVE BY hh:mm` and the chosen row is outlined. The time is worked out when the screen refreshes, so it is only as current as the last device refresh.

## Keeping the schedule alive

GitHub pauses scheduled workflows after 60 days with no repository activity. If the display shows the STALE banner for a long time, open the Actions tab and re-enable the workflow, or push any small commit. Workflow runs themselves do not count as activity.
