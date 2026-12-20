"""Henter alle Vinmonopolet-butikker i Norge fra OpenStreetMap (Overpass) og lagrer dem som JSON."""
import json, sys, time, urllib.parse, urllib.request

ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]
QUERY = """[out:json][timeout:120];
area["ISO3166-1"="NO"][admin_level=2]->.no;
(nwr["shop"="alcohol"]["brand"="Vinmonopolet"](area.no);
 nwr["shop"="alcohol"]["name"~"Vinmonopolet",i](area.no););
out center tags;"""

def fetch():
    body = urllib.parse.urlencode({"data": QUERY}).encode()
    for attempt in range(3):
        for url in ENDPOINTS:
            try:
                req = urllib.request.Request(url, data=body, headers={"User-Agent": "polfarer-store-list"})
                with urllib.request.urlopen(req, timeout=180) as r:
                    return json.load(r)
            except Exception as e:
                print(f"{url}: {e}", file=sys.stderr)
        time.sleep(30)
    raise SystemExit("Fikk ikke svar fra Overpass")

def main(out):
    stores, seen = [], set()
    for el in fetch()["elements"]:
        t = el.get("tags", {})
        lat = el.get("lat", el.get("center", {}).get("lat"))
        lon = el.get("lon", el.get("center", {}).get("lon"))
        sid = f'{el["type"]}{el["id"]}'
        if lat is None or sid in seen:
            continue
        seen.add(sid)
        name = (t.get("name") or "").strip()
        if name.lower().startswith("vinmonopolet"):
            name = name[12:].strip(" -,")
        street = " ".join(x for x in [t.get("addr:street"), t.get("addr:housenumber")] if x)
        addr = ", ".join(x for x in [street, t.get("addr:city")] if x)
        stores.append({"id": sid, "lat": round(lat, 6), "lon": round(lon, 6),
                       "name": name or t.get("addr:city") or "Vinmonopolet",
                       "addr": addr, "hours": t.get("opening_hours", "")})
    if len(stores) < 100:
        raise SystemExit(f"Bare {len(stores)} butikker funnet, lagrer ikke")
    stores.sort(key=lambda s: s["id"])
    with open(out, "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join(json.dumps(s, ensure_ascii=False) for s in stores) + "\n]\n")
    print(f"Lagret {len(stores)} butikker")

main(sys.argv[1])
