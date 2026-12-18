# Oxted Front Door Display — local working prototype

This is a **local preview on Zeph**, not a deployed SenseCraft Seeedash dashboard. It is designed at **800 × 480** to match the Seeed reTerminal E1001.

## Open the preview on Zeph

- Open **http://127.0.0.1:8765/** in a browser while the local test server is running.
- Local server: [local_api.py](local_api.py), which binds to **127.0.0.1 only** (not externally accessible).
- Dashboard file: [Oxted Live Trains.html](Oxted%20Live%20Trains.html).
- Screenshot: ![[Oxted Live Trains - Preview.png]] (image is an example/snapshot only).

### Restart after reboot or logout
From PowerShell:
```powershell
cd 'C:\Users\cwrwm\Documents\Obsidian\Projects\FrontDoorDisplay'
python .\local_api.py
```
Keep the terminal window open; stop with Ctrl+C. This is not installed as a Windows service.

## Data status (17 December 2026)

- Weather: **working** via Open-Meteo, live 2.4 GHz Wi-Fi connection is already configured on E1001.
- Departures: **working in local preview** from `https://api.railinfo.uk/boards/OXT/departures` via local-only server (no browser CORS). Times are extracted from four-digit HHMM values, delays/cancellations use explicit provider fields.
- Arrivals: **blocked pending reliable data mapping**. `railinfo.uk` returns `kind: arrivals` but a list named `departures`, with `public_dep` and `destination` rather than unambiguous arrival time and origin. The preview deliberately refuses to pass these off as confirmed arrival details.
- The live provider is **unofficial**; validate any journey with National Rail before relying on the screen.

## Why this is not on the E1001 yet

- Seeedash's HTML Widget supports **File Upload** of a local HTML file, but it is not yet established whether uploaded JavaScript is executed and refreshed.
- The local server runs on **Zeph only**. `127.0.0.1` on the E1001 or in Seeedash would mean *that device*, not Zeph.
- Direct in-browser fetch of `api.railinfo.uk` fails due to missing `Access-Control-Allow-Origin`; the local proxy is deliberately bound to loopback.
- To push a design into the signed-in Seeedash workspace, the current ChatGPT chat has no authenticated browser-control channel. Use **ChatGPT Work with Cloud Browser**, or upload this file manually in Seeedash's HTML Widget, taking care not to assume the uploaded file will load rail rows.

## Next build decisions

1. Verify railway arrival origin and station-time semantics using a trusted source (e.g. National Rail), then adjust the parser.
2. Decide whether to expose a *properly secured, public HTTPS read-only JSON endpoint* with caching (not the current localhost server) or use Seeedash native Data Source for supported public APIs.
3. Confirm how HTML Widget handles scripts, browser access and periodic updates on E1001.
4. Test one simple Seeedash weather widget deployment before attempting the complete rail display.
5. Tune E1001 refresh periods based on actual battery life; do not assume 3–5-minute refresh is practical.

## Tested

- Open-Meteo returned Oxted weather to Zeph.
- Both railinfo board endpoints returned HTTP 200 via localhost proxy.
- Google Chrome headless successfully rendered the dashboard with live weather and railway data; screenshot created.
- No firmware change made by these tests.
