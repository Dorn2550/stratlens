"""Local map reference verification, independent of all match feeds."""
import json
from pathlib import Path
from urllib.request import urlopen

from backend.app.etl.coordinates import project
from backend.scripts.init_db import ROOT

DATA = ROOT.parent / "data"
SOURCE = "https://valorant-api.com/v1/maps"
# Approximate regions read visually on 320px displayIcon previews.
BOXES = {
    "Ascent": {"A": (84, 25, 115, 70), "B": (66, 220, 108, 274),
               "Attacker Side": (225, 155, 305, 200), "Defender Side": (12, 120, 63, 161)},
    "Haven": {"A": (103, 26, 144, 67), "B": (110, 140, 145, 178),
              "C": (99, 247, 154, 293), "Attacker Side": (273, 135, 311, 195),
              "Defender Side": (11, 110, 69, 155)},
}


def matrix(m):
    return [[0, m["yMultiplier"]], [m["xMultiplier"], 0],
            [m["xScalarToAdd"], m["yScalarToAdd"]]]


def check(m):
    boxes = BOXES[m["displayName"]]
    points = {}
    for call in m["callouts"]:
        if call["regionName"] not in ("Site", "Spawn"):
            continue
        label = call["superRegionName"]
        x1, y1, x2, y2 = boxes[label]
        pos = call["location"]
        point = project(matrix(m), pos["x"], pos["y"])
        if point is None:
            raise ValueError("Off-map reference")
        u, v = point
        if not (x1 <= 320*u <= x2 and y1 <= 320*v <= y2):
            raise ValueError(f"Check orientation and map version for {label}")
        points[label] = point
    if points.keys() != boxes.keys():
        raise ValueError("Missing references")
    return points


def main():
    DATA.mkdir(exist_ok=True)
    cache = DATA / "private-maps.json"
    if not cache.exists():
        with urlopen(SOURCE, timeout=30) as response:
            maps = [m for m in json.load(response)["data"] if m["displayName"] in BOXES]
        cache.write_text(json.dumps(maps))
    maps = json.loads(cache.read_text(encoding="utf-8-sig"))
    if {m["displayName"] for m in maps} != set(BOXES):
        raise ValueError("Expected both maps")
    html = ['<meta charset="utf-8"><title>StratLens | Reference checks</title>',
            '<style>body{background:#101826;color:white;font:16px Segoe UI;text-align:center}section{display:inline-block;width:46%;margin:1%}svg{background:#202e42;width:100%}text{fill:white;font-size:8px;stroke:#102030;stroke-width:2;paint-order:stroke}</style>',
            '<h1>StratLens · Map reference checks</h1><p>Local only · Callout positions from Valorant-API · GRID alignment unverified</p>']
    for m in maps:
        name = m["displayName"]
        points = check(m)
        image = DATA / f"{name}-local.png"
        if not image.exists():
            if not m["displayIcon"].startswith("https://media.valorant-api.com/maps/"):
                raise ValueError("Unexpected map host")
            with urlopen(m["displayIcon"], timeout=30) as response:
                image.write_bytes(response.read())
        print(name, len(points), "reference regions passed")
        html.append(f'<section><h2>{name}</h2><svg viewBox="0 0 320 320"><image href="{image.name}" width="320" height="320"/>')
        for label, (u, v) in points.items():
            html.append(f'<circle cx="{320*u}" cy="{320*v}" r="4" fill="#1de9bd"/><text text-anchor="middle" x="{320*u}" y="{320*v+14}">{label}</text>')
        html.append("</svg></section>")
    (DATA / "map-check.html").write_text("\n".join(html), encoding="utf8")


if __name__ == "__main__":
    main()
