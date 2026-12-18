# Oxted Train Display

Static page for a Seeed reTerminal E1001 (800 x 480). Shows Oxted arrivals and departures.
The page is 800 x 380 and sits under the native Seeedash weather header.

- `build_data.py` fetches the public railinfo.uk boards and writes `site/data.json`.
- `site/index.html` reads `data.json` and shows it. It warns when data is older than 20 minutes.
- `.github/workflows/pages.yml` refreshes and publishes the site to GitHub Pages every 5 minutes.

The arrivals feed names the origin `destination` and the arrival time `public_dep`. This was checked against National Rail.

No keys, passwords or personal data are used. Do not add any to this repository.
