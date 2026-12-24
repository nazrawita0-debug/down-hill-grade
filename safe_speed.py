"""Safe speed from a GPS track.  Run: python safe_speed.py track.gpx --car "Small car" """
import argparse, bisect, csv, math, xml.etree.ElementTree as ET
from datetime import datetime

# braking deceleration (m/s^2), long-descent cap (km/h); assumed values
CARS = {"Small car": (7, 45), "SUV or pickup": (6.5, 40), "Minibus": (5.5, 35), "Truck or bus": (4.5, 25)}
N = 100

def read_gpx(text):
    pts = []
    for el in ET.fromstring(text).iter():
        if el.tag.split('}')[-1] != 'trkpt':
            continue
        kids = {c.tag.split('}')[-1]: c.text for c in el}
        if 'ele' not in kids:
            raise ValueError("This GPS track has no elevation data.")
        t = kids.get('time')
        t = datetime.fromisoformat(t.strip().replace('Z', '+00:00')).timestamp() if t else None
        pts.append((float(el.get('lon')), float(el.get('lat')), float(kids['ele']), t))
    if len(pts) < 2:
        raise ValueError("This file has no track points.")
    return pts

def distance(a, b):
    x = math.radians(b[0] - a[0]) * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot(x, math.radians(b[1] - a[1])) * 6371000

def zone(g, limit):
    f = .4 if g < -.12 else .5 if g < -.09 else .7 if g < -.05 else .85 if g < -.02 else 1
    return max(10, math.floor(limit * f / 5) * 5)

def safe_speed(g, car, mu, limit):
    dec, cap = CARS[car]
    a = max(.5, min(dec, mu * 9.81) + 9.81 * g)
    v = a * (-1.5 + math.sqrt(1.5 ** 2 + 2 * 60 / a)) * 3.6   # stop within 60 m
    if g < -.06:
        v = min(v, cap)
    return max(5, math.floor(min(v, zone(g, limit)) / 5) * 5)

def analyze(text, car="Small car", mu=0.7, limit=50):
    pts = read_gpx(text)
    s = [0]
    for a, b in zip(pts, pts[1:]):
        s.append(s[-1] + distance(a, b))
    L = s[-1]
    if L < 100:
        raise ValueError("The track is too short.")
    timed = all(p[3] is not None for p in pts)
    out = []
    for i in range(N):
        d = L * i / (N - 1)
        j = min(max(bisect.bisect_left(s, d), 1), len(s) - 1)
        f = (d - s[j - 1]) / ((s[j] - s[j - 1]) or 1)
        out.append([u + (v - u) * f if u is not None and v is not None else None
                    for u, v in zip(pts[j - 1], pts[j])])
    raw = [p[2] for p in out]
    h = [sum(raw[max(0, i - 2):i + 3]) / len(raw[max(0, i - 2):i + 3]) for i in range(N)]
    ds = L / (N - 1)
    g = [(h[min(N - 1, i + 1)] - h[max(0, i - 1)]) / ((min(N - 1, i + 1) - max(0, i - 1)) * ds) for i in range(N)]
    rec = [None] * N
    if timed:
        for i in range(N):
            a, b = max(0, i - 1), min(N - 1, i + 1)
            dt = out[b][3] - out[a][3]
            if dt > 0:
                rec[i] = (b - a) * ds / dt * 3.6
    return {"p": [p[:2] for p in out], "h": h, "g": g, "L": L, "ds": ds, "rec": rec,
            "safe": [safe_speed(x, car, mu, limit) for x in g]}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("gpx")
    ap.add_argument("--car", choices=CARS, default="Small car")
    ap.add_argument("--mu", type=float, default=0.7)
    ap.add_argument("--limit", type=float, default=50)
    o = ap.parse_args()
    r = analyze(open(o.gpx, encoding="utf-8").read(), o.car, o.mu, o.limit)
    with open("safe_speeds.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["km", "lat", "lon", "elevation_m", "slope_percent", "safe_kmh", "recorded_kmh"])
        for i in range(N):
            w.writerow([round(i * r["ds"] / 1000, 3), r["p"][i][1], r["p"][i][0], round(r["h"][i], 1),
                        round(r["g"][i] * 100, 1), r["safe"][i], round(r["rec"][i], 1) if r["rec"][i] else ""])
    print("Saved safe_speeds.csv")
