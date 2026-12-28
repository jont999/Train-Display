# Oxted Train Display

Static page for a Seeed reTerminal E1001 (800 x 480). Shows Oxted arrivals and departures.
The page is 800 x 380 and sits under the native Seeedash weather header.

- `build_data.py` fetches the National Rail boards from raildata.org.uk and writes `site/data.json`. If that fails, it uses the public railinfo.uk boards.
- `site/index.html` reads `data.json` and shows it. It warns when data is older than 20 minutes.
- `.github/workflows/pages.yml` refreshes and publishes the site to GitHub Pages every 5 minutes.

The railinfo.uk arrivals feed names the origin `destination` and the arrival time `public_dep`. This was checked against National Rail.

## Rail data key

Set these in GitHub under Settings > Secrets and variables > Actions:

- Secret `RAILDATA_API_KEY`: the Consumer key for the Live Arrival and Departure Boards product on raildata.org.uk.
- Variable `RAILDATA_URL` (optional): the endpoint from the product's Specification tab, if it differs from the default in `build_data.py`.

`source` in `data.json` shows which feed was used. If the fallback was used, the workflow run shows a warning.

This repository is public. Do not put keys, passwords or personal data in it.

## Pickup settings

Add options to the page address in the Seeedash HTML widget:

`https://jont999.github.io/Train-Display/?drive=15&buffer=5&pickup=17:19`

- `drive`: minutes to drive to the station (default 15).
- `buffer`: extra minutes to allow (default 5).
- `pickup`: scheduled departure time of the train she is on, from where it started, for example `17:02`. If left out, the page picks the next arrival you can still reach in time.

The top bar shows `LEAVE BY hh:mm` and the chosen row is outlined. The time is worked out when the screen refreshes, so it is only as current as the last device refresh.

## Battery life

The battery is used mostly by the device waking up, not by this site. Set a long refresh interval in Seeedash (for example 6 hours) and press the green button when you want current trains.

The screen is a snapshot, so the bottom bar shows `Correct at <day> <time>`. This is the time of the rail data, not the time the button was pressed. The STALE banner is worked out when the screen refreshes and does not appear between refreshes.

## Keeping the schedule alive

GitHub pauses scheduled workflows after 60 days with no repository activity. If the display shows the STALE banner for a long time, open the Actions tab and re-enable the workflow, or push any small commit. Workflow runs themselves do not count as activity.
