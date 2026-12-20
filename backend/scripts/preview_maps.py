"""Render a local SVG diagnostic using synthetic projections only."""
from contextlib import closing
from html import escape
import sqlite3

from backend.app.etl.coordinates import MAPS, calibration
from backend.app.etl.loader import OUTPUT


def render(path=OUTPUT):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 680" '
             'font-family="Segoe UI, sans-serif" fill="#edf3fa">',
             '<rect width="1080" height="680" fill="#0b1120"/>',
             '<text x="40" y="44" font-size="24">StratLens    /    Synthetic calibration check</text>',
             '<text x="40" y="74" fill="#adc0dd">Illustrative zones only   ·   Coral = cast origin   ·   Cyan = plant   ·   Ring = validation point</text>']
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        for i, (name, spec) in enumerate(MAPS.items()):
            _, rmse = calibration(spec)
            parts.append(f'<g transform="translate({40+520*i},144)">')
            parts.append(f'<text y="-18" font-size="20">{escape(name)}</text>')
            for zone, polygon in spec["zones"].items():
                points = " ".join(f"{x*480},{y*480}" for x, y in polygon)
                x, y = [sum(axis)*480/len(polygon) for axis in zip(*polygon)]
                parts.append(f'<polygon points="{points}" fill="#19273e" stroke="#55688a"/>')
                parts.append(f'<text x="{x}" y="{y}" text-anchor="middle">{escape(zone)}</text>')
            for _, _, u, v in spec["validation"]:
                parts.append(f'<circle cx="{480*u}" cy="{480*v}" r="8" fill="none" stroke="white"/>')
            missing = 0
            for kind, u, v, total in db.execute("""
                SELECT e.kind,e.u,e.v,count(*) FROM event_projection e
                JOIN rounds r ON r.id=e.round_id JOIN games g ON g.id=r.game_id
                JOIN matches m ON m.id=g.match_id JOIN datasets d ON d.id=m.dataset_id
                WHERE d.source='synthetic' AND d.id='opening-v1' AND g.map=?
                AND e.kind IN ('utility','plant') GROUP BY e.kind,e.u,e.v
            """, (name,)):
                if u is None or v is None:
                    missing += total
                    continue
                color = "#fb7185" if kind == "utility" else "#38bdf8"
                parts.append(f'<circle cx="{480*u}" cy="{480*v}" r="13" fill="{color}"/>')
                parts.append(f'<text x="{480*u}" y="{480*v+5}" text-anchor="middle" fill="#091124">{total}</text>')
            parts.append(f'<text y="510" fill="#adc0dd">RMSE {rmse:.6f}   ·   Unmapped events {missing}</text></g>')
    return "\n".join(parts + ["</svg>"])


if __name__ == "__main__":
    OUTPUT.with_name("calibration.svg").write_text(render(), encoding="utf-8")
