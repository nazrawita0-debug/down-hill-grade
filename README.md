# Downhill: route slope, safe speed and brake planner
Enter a start and destination (or a .gpx track) and a car type to see a 3D slope model, suggested safe speeds and a brake pad estimate.

## Put it on GitHub Pages
1. Create a public repository and upload these files to its top level.
2. Settings → Pages → Deploy from a branch → `main`, `/ (root)` → Save.

## Python
`safe_speed.py` calculates safe speeds from a .gpx track. The website runs it in the browser. On a computer: `python safe_speed.py track.gpx` writes `safe_speeds.csv`.

## Data
OpenStreetMap (Nominatim), OSRM and Open-Meteo. These are free public services with usage limits.

## Limits
Estimates for study only. Pad life, speed caps and wear factor are assumptions. Curves and traffic are ignored.
