# /// script
# requires-python = ">=3.10"
# dependencies = ["requests", "pillow", "numpy", "networkx"]
# ///
"""Animate a cartoon sprite riding along real streets on a drawn map.

    uv run map_ride.py sprite --sheet SHEET.jpeg --cell 0 --out sprite.png
    uv run map_ride.py fetch  --place "Hyde Park, London" --out area.json
    uv run map_ride.py render --area area.json --sprite sprite.png --out ride.mp4 \
        [--gpx ride.gpx] [--seed 7] [--seconds 20]

Without --gpx, `render` picks a random loop through the street network.
Map data is OpenStreetMap (Overpass + Nominatim); the map is drawn locally,
so no tile servers are hit.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import networkx as nx
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

UA = {"User-Agent": "map-ride/0.1 (personal video tool)"}
FONT = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"

# ---------------------------------------------------------------- palette
# land is kept clearly darker than the white streets, or open ground between
# building rows reads as a street and the trail looks like it cuts through blocks
BG = (226, 219, 203)
BUILDING = (209, 198, 178)
BUILDING_EDGE = (190, 178, 156)
PARK = (178, 216, 150)
SAND = (240, 226, 186)
WATER = (168, 212, 238)
ROAD_CASING = (172, 160, 138)
ROAD = {  # class -> (width in metres, fill); listed top-down = drawn last-first
    "motorway": (26, (247, 170, 96)),
    "trunk": (22, (250, 190, 108)),
    "motorway_link": (10, (247, 170, 96)),
    "trunk_link": (10, (250, 190, 108)),
    "primary": (16, (255, 214, 120)),
    "primary_link": (9, (255, 214, 120)),
    "secondary": (13, (255, 232, 160)),
    "tertiary": (13, (255, 255, 255)),
    "residential": (11, (255, 255, 255)),
    "unclassified": (10, (255, 255, 255)),
    "living_street": (9, (255, 255, 255)),
    "service": (5, (246, 242, 234)),
    "pedestrian": (5, (240, 232, 236)),
    "footway": (2.5, (240, 233, 222)),
    "cycleway": (3, (214, 236, 210)),
    "path": (2.5, (240, 233, 222)),
}
RIDEABLE = {"primary", "secondary", "tertiary", "residential", "unclassified",
            "living_street", "service", "cycleway", "pedestrian", "path"}
TRAIL = (233, 84, 62)


# ---------------------------------------------------------------- sprite
def cmd_sprite(a):
    sheet = Image.open(a.sheet).convert("RGB")
    w, h = sheet.size
    cols, rows = a.cols, a.rows
    c, r = a.cell % cols, a.cell // cols
    box = (c * w // cols, r * h // rows, (c + 1) * w // cols, (r + 1) * h // rows)
    img = sheet.crop(box)
    arr = np.asarray(img).astype(np.int16)
    # near-white pixels connected to the border become transparent
    white = (arr.min(axis=2) > 236)
    mask = np.zeros(white.shape, bool)
    stack = [(y, x) for y in (0, white.shape[0] - 1) for x in range(white.shape[1])]
    stack += [(y, x) for x in (0, white.shape[1] - 1) for y in range(white.shape[0])]
    while stack:
        y, x = stack.pop()
        if mask[y, x] or not white[y, x]:
            continue
        mask[y, x] = True
        if y > 0: stack.append((y - 1, x))
        if y < mask.shape[0] - 1: stack.append((y + 1, x))
        if x > 0: stack.append((y, x - 1))
        if x < mask.shape[1] - 1: stack.append((y, x + 1))
    alpha = Image.fromarray(np.where(mask, 0, 255).astype(np.uint8))
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    out = img.convert("RGBA")
    out.putalpha(alpha)
    # a grid cell can catch a neighbour's edge: keep the tallest band of opaque rows
    rows = (np.asarray(out)[:, :, 3] > 0).any(axis=1)
    bands, start, gap = [], None, 0
    for y, on in enumerate(rows):
        if on:
            start = y if start is None else start
            gap = 0
        elif start is not None:
            gap += 1
            if gap >= 20:
                bands.append((start, y - gap + 1)); start = None; gap = 0
    if start is not None:
        bands.append((start, len(rows) - gap))
    top, bot = max(bands, key=lambda b: b[1] - b[0])
    out = out.crop((0, top, out.width, bot))
    out = out.crop(out.getbbox())
    out.save(a.out)
    print(f"sprite {out.size} -> {a.out}")


# ---------------------------------------------------------------- fetch
def cmd_fetch(a):
    if a.bbox:
        s, w, n, e = [float(v) for v in a.bbox.split(",")]
    else:
        r = requests.get("https://nominatim.openstreetmap.org/search",
                         params={"q": a.place, "format": "json", "limit": 1},
                         headers=UA, timeout=30)
        r.raise_for_status()
        hit = r.json()[0]
        lat, lon = float(hit["lat"]), float(hit["lon"])
        dlat = a.radius / 111_320
        dlon = a.radius / (111_320 * math.cos(math.radians(lat)))
        s, w, n, e = lat - dlat, lon - dlon, lat + dlat, lon + dlon
    q = f"""[out:json][timeout:90];
(
  way["highway"]({s},{w},{n},{e});
  way["building"]({s},{w},{n},{e});
  way["leisure"~"park|garden|playground|pitch"]({s},{w},{n},{e});
  way["landuse"~"grass|recreation_ground|village_green"]({s},{w},{n},{e});
  way["natural"~"water|wood|coastline|beach|sand"]({s},{w},{n},{e});
  way["waterway"]({s},{w},{n},{e});
);
out geom;"""
    r = requests.post("https://overpass-api.de/api/interpreter", data={"data": q},
                      headers=UA, timeout=120)
    r.raise_for_status()
    data = r.json()
    data["bbox"] = [s, w, n, e]
    data["place"] = a.place
    Path(a.out).write_text(json.dumps(data))
    print(f"{len(data['elements'])} ways -> {a.out}")


# ---------------------------------------------------------------- geometry
class Proj:
    """Equirectangular projection to pixels, north up."""

    def __init__(self, bbox, ppm):
        s, w, n, e = bbox
        self.n, self.w, self.ppm = n, w, ppm
        self.mx = 111_320 * math.cos(math.radians((s + n) / 2))
        self.my = 110_540
        self.W = int((e - w) * self.mx * ppm)
        self.H = int((n - s) * self.my * ppm)

    def __call__(self, lat, lon):
        return ((lon - self.w) * self.mx * self.ppm, (self.n - lat) * self.my * self.ppm)


def draw_map(data, proj, ss=2):
    big = Image.new("RGB", (proj.W * ss, proj.H * ss), BG)
    d = ImageDraw.Draw(big)
    m = proj.ppm * ss

    def pts(el):
        return [(x * ss, y * ss) for x, y in (proj(p["lat"], p["lon"]) for p in el["geometry"])]

    els = [e for e in data["elements"] if e.get("geometry")]
    draw_sea(d, els, pts, big.size)
    for e in els:
        if e.get("tags", {}).get("natural") in ("beach", "sand") and len(e["geometry"]) > 2:
            d.polygon(pts(e), fill=SAND)
    for e in els:
        t = e.get("tags", {})
        if t.get("leisure") or t.get("landuse") or t.get("natural") == "wood":
            if len(e["geometry"]) > 2:
                d.polygon(pts(e), fill=PARK)
        if t.get("natural") == "water" and len(e["geometry"]) > 2:
            d.polygon(pts(e), fill=WATER)
    for e in els:
        if "waterway" in e.get("tags", {}):
            d.line(pts(e), fill=WATER, width=int(6 * m), joint="curve")
    for e in els:
        if "building" in e.get("tags", {}) and len(e["geometry"]) > 2:
            d.polygon(pts(e), fill=BUILDING, outline=BUILDING_EDGE, width=max(1, int(0.6 * m)))
    roads = [e for e in els if e.get("tags", {}).get("highway") in ROAD]
    order = list(ROAD)[::-1]
    roads.sort(key=lambda e: order.index(e["tags"]["highway"]))
    for e in roads:  # casings first, then fills, so junctions merge cleanly
        wd, _ = ROAD[e["tags"]["highway"]]
        if wd >= 5:
            p = pts(e)
            d.line(p, fill=ROAD_CASING, width=int((wd + 2.5) * m), joint="curve")
            for q in (p[0], p[-1]):
                r = (wd + 2.5) * m / 2
                d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=ROAD_CASING)
    for e in roads:
        wd, fill = ROAD[e["tags"]["highway"]]
        p = pts(e)
        d.line(p, fill=fill, width=int(wd * m), joint="curve")
        r = wd * m / 2
        for q in (p[0], p[-1]):
            d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=fill)
    img = big.resize((proj.W, proj.H), Image.LANCZOS)
    label_streets(img, roads, proj)
    return img


def draw_sea(d, els, pts, size):
    """OSM has no sea polygon: coastline ways run with land on the left and sea
    on the right. Chain them, then close each open chain far out on its right."""
    ways = [e for e in els if e.get("tags", {}).get("natural") == "coastline" and "nodes" in e]
    by_start = {e["nodes"][0]: e for e in ways}
    starts_of_chain = [e for e in ways if e["nodes"][0] not in {w["nodes"][-1] for w in ways}]
    islands = []
    for e in ways:
        if e["nodes"][0] == e["nodes"][-1]:
            islands.append(pts(e))
    for e in starts_of_chain:
        line, seen = [], set()
        while e and e["id"] not in seen:
            seen.add(e["id"])
            line += pts(e)
            e = by_start.get(e["nodes"][-1])
        (ax, ay), (bx, by) = line[0], line[-1]
        dx, dy = bx - ax, by - ay
        n = math.hypot(dx, dy) or 1
        R = 4 * max(size)
        rx, ry = -dy / n * R, dx / n * R  # right-hand normal (y points down)
        ex, ey = dx / n * R, dy / n * R   # and stretch past both ends
        poly = [(ax - ex, ay - ey)] + line + [(bx + ex, by + ey), (bx + ex + rx, by + ey + ry),
                                              (ax - ex + rx, ay - ey + ry)]
        d.polygon(poly, fill=WATER)
    for ring in islands:
        d.polygon(ring, fill=BG)


def label_streets(img, roads, proj):
    """One label per named street, rotated along its longest straight run."""
    best = {}
    for e in roads:
        name = e["tags"].get("name")
        if not name or e["tags"]["highway"] in ("footway", "path", "service", "cycleway"):
            continue
        p = [proj(g["lat"], g["lon"]) for g in e["geometry"]]
        for a, b in zip(p, p[1:]):
            L = math.dist(a, b)
            if L > best.get(name, (0,))[0]:
                best[name] = (L, a, b, e["tags"]["highway"])
    font = ImageFont.truetype(FONT, int(7 * proj.ppm))
    for name, (L, a, b, cls) in best.items():
        tw = font.getlength(name)
        if L < tw * 1.1:
            continue
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        if ang > 90: ang -= 180
        if ang < -90: ang += 180
        pad = 8
        tile = Image.new("RGBA", (int(tw) + 2 * pad, font.size + 2 * pad), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile)
        td.text((pad, pad), name, font=font, fill=(110, 96, 80),
                stroke_width=max(2, font.size // 6), stroke_fill=(255, 255, 255))
        tile = tile.rotate(-ang, expand=True, resample=Image.BICUBIC)
        cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        img.paste(tile, (int(cx - tile.width / 2), int(cy - tile.height / 2)), tile)


# ---------------------------------------------------------------- route
# routing cost per metre: prefer streets, allow paths (park connectors, underpasses)
PATH_COST = {"footway": 1.4, "path": 1.4, "pedestrian": 1.2, "cycleway": 1.0, "service": 1.5}


def street_graph(data, paths=False):
    ok = RIDEABLE | ({"footway"} if paths else set())
    g = nx.Graph()
    for e in data["elements"]:
        h = e.get("tags", {}).get("highway")
        if h not in ok or "nodes" not in e:
            continue
        cost = PATH_COST.get(h, 1.0) if paths else 1.0
        geo = e["geometry"]
        for (n1, p1), (n2, p2) in zip(zip(e["nodes"], geo), zip(e["nodes"][1:], geo[1:])):
            g.add_node(n1, lat=p1["lat"], lon=p1["lon"])
            g.add_node(n2, lat=p2["lat"], lon=p2["lon"])
            dist = math.dist((p1["lat"] * 110_540, p1["lon"] * 110_000),
                             (p2["lat"] * 110_540, p2["lon"] * 110_000))
            g.add_edge(n1, n2, length=dist * cost)
            if h not in PATH_COST:
                g.nodes[n1]["street"] = g.nodes[n2]["street"] = True
    return g.subgraph(max(nx.connected_components(g), key=len)).copy()


def parse_via(text):
    """"lat,lon[:label][@secs];..." -> [(lat, lon, label or None, secs or None)]

    @secs pins the stop to that many seconds into the footage clip."""
    out = []
    for part in text.split(";"):
        coords, _, rest = part.strip().partition(":")
        if "@" in coords:
            coords, _, secs = coords.partition("@")
            rest = rest + "@" + secs
        label, _, secs = rest.partition("@")
        la, lo = (float(v) for v in coords.split(","))
        out.append((la, lo, label.strip() or None, float(secs) if secs.strip() else None))
    return out


def via_route(g, points):
    """Shortest street/path route through each point in order (snapped to the network)."""
    def nearest(p, ids):
        arr = np.array([(g.nodes[n]["lat"], g.nodes[n]["lon"]) for n in ids])
        return ids[int(np.argmin(((arr - np.array(p)) ** 2).sum(axis=1)))]

    # the start is where you set off, so it goes on a real street; a building's
    # point (a mall) otherwise lands on a car-park lane and the ride loops round it.
    # Later stops snap to anything, so a tunnel or park path can be a stop.
    streets = [n for n, v in g.nodes(data=True) if v.get("street")]
    snap = [nearest(points[0], streets)] + [nearest(p, list(g.nodes)) for p in points[1:]]
    path = [snap[0]]
    for a_, b_ in zip(snap, snap[1:]):
        path += nx.shortest_path(g, a_, b_, weight="length")[1:]
    return [(g.nodes[n]["lat"], g.nodes[n]["lon"]) for n in path]


def random_loop(g, proj, seed, stops=5):
    rng = random.Random(seed)
    # keep waypoints off the map edges so the camera never runs out of map
    inner = [n for n, v in g.nodes(data=True)
             if 0.2 * proj.W < proj(v["lat"], v["lon"])[0] < 0.8 * proj.W
             and 0.2 * proj.H < proj(v["lat"], v["lon"])[1] < 0.8 * proj.H]
    way = rng.sample(inner, stops)
    way.append(way[0])
    path = [way[0]]
    for a, b in zip(way, way[1:]):
        path += nx.shortest_path(g, a, b, weight="length")[1:]
    return [(g.nodes[n]["lat"], g.nodes[n]["lon"]) for n in path]


def read_gpx(path):
    root = ET.parse(path).getroot()
    return [(float(p.get("lat")), float(p.get("lon"))) for p in root.iter() if p.tag.endswith("trkpt")]


def resample(pts, step):
    """Polyline in pixels -> points every `step` px, plus cumulative distance."""
    out = [pts[0]]
    carry = 0.0
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        t = step - carry
        while t <= L:
            out.append((a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L))
            t += step
        carry = L - (t - step)
    return np.array(out)


# ---------------------------------------------------------------- render
def ease(t):
    return t * t * (3 - 2 * t)


def cmd_render(a):
    data = json.loads(Path(a.area).read_text())
    proj = Proj(data["bbox"], a.ppm)
    print(f"map {proj.W}x{proj.H}px, drawing...")
    base = draw_map(data, proj)
    if a.save_map:
        base.save(a.save_map)

    stops = parse_via(a.via) if a.via else []
    if a.gpx:
        latlon = read_gpx(a.gpx)
    elif stops:
        latlon = via_route(street_graph(data, paths=True), [s_[:2] for s_ in stops])
    else:
        latlon = random_loop(street_graph(data), proj, a.seed)
    route = resample([proj(la, lo) for la, lo in latlon], 0.5)
    route_m = len(route) * 0.5 / a.ppm
    # smooth heading so the sprite doesn't flicker on tiny zig-zags
    k = max(3, int(12 * a.ppm))
    sm = np.array([np.convolve(route[:, i], np.ones(k) / k, mode="same") for i in (0, 1)]).T
    pins = [(np.array(proj(la, lo)), name) for la, lo, name, _ in stops if name]
    pins += [(np.array(proj(la, lo)), name) for la, lo, name, _ in parse_via(a.pins) if name] if a.pins else []

    W, H, fps = a.width, a.height, a.fps
    sprite = Image.open(a.sprite).convert("RGBA")
    sw = int(W * a.sprite_scale)
    sprite = sprite.resize((sw, int(sprite.height * sw / sprite.width)), Image.LANCZOS)
    # the sheet's wagons face left (hitch on the left). Flipping for rightward travel
    # mirrors the "K&N" lettering, so it is opt-in.
    sprite_r = sprite.transpose(Image.FLIP_LEFT_RIGHT) if a.flip else sprite
    # padded canvas so the blurred shadow never hits the image edge (hard line)
    shadow = Image.new("RGBA", (sprite.width, int(sprite.height * 1.12)), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse((sw * 0.1, sprite.height * 0.86, sw * 0.95, sprite.height * 1.0),
                                   fill=(60, 40, 20, 80))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))

    title_font = ImageFont.truetype(FONT, int(W * 0.062))
    small_font = ImageFont.truetype(FONT, int(W * 0.04))
    pin_font = ImageFont.truetype(FONT, int(W * 0.034))
    credit_font = ImageFont.truetype(FONT, 22)

    # ---- timeline. Without footage: intro, ride, outro. With footage: intro, ride
    # to the footage stop full screen, then the map shrinks into the corner and the
    # rest of the route plays out over the clip.
    intro = a.intro
    footage = None
    if a.footage:
        clip_s = float(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.footage]))
        stop_i = a.footage_at if a.footage_at is not None else len(stops) - 2
        def route_index(la, lo, after=0):
            return after + int(np.argmin(((route[after:] - np.array(proj(la, lo))) ** 2).sum(axis=1)))

        split = route_index(*stops[stop_i][:2])
        # leg B keyframes (clip seconds, route index): clip start, any @timed
        # stops, then the end of the route `hold` seconds before the clip ends
        keys = [(0.0, split)]
        for la, lo, _, secs in stops[stop_i + 1:]:
            if secs is not None:
                keys.append((secs, route_index(la, lo, keys[-1][1])))
        keys.append((max(clip_s - a.hold, keys[-1][0] + 0.1), len(route) - 1))
        leg_a = a.seconds
        clip_start = intro + leg_a
        total = int((clip_start + clip_s) * fps)
        footage = subprocess.Popen(
            ["ffmpeg", "-loglevel", "error", "-i", a.footage, "-vf",
             f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps}",
             "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    else:
        split = len(route) - 1
        leg_a, clip_start, clip_s = a.seconds, None, 0
        total = int((intro + leg_a + a.outro) * fps)

    box = a.inset_size
    box_xy = (W - box - a.inset_margin, H - box - int(a.inset_margin * 1.6))
    mask = Image.new("L", (box, box), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, box - 1, box - 1), radius=int(box * 0.09), fill=255)
    lo, hi = route.min(axis=0), route.max(axis=0)
    fit_zoom = min(W / (hi[0] - lo[0] + 300), H / (hi[1] - lo[1] + 300), 1.0)
    overview_c = (lo + hi) / 2

    tmp_out = a.out + ".video.mp4" if footage else a.out
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-preset", "medium", "-movflags", "+faststart", tmp_out],
        stdin=subprocess.PIPE)
    facing_right = False
    cam_c = overview_c.copy()
    clip_frame = None
    for f in range(total):
        t = f / fps
        # route progress: leg A over the ride seconds, leg B over the clip
        if t < intro + leg_a:
            p = min(max((t - intro) / leg_a, 0), 1)
            idx = int(p * split)
        elif footage:
            idx = int(np.interp(t - clip_start, [k_[0] for k_ in keys], [k_[1] for k_ in keys]))
        else:
            idx = len(route) - 1
        pos = route[idx]
        moving = intro < t and idx < len(route) - 1
        ins = ease(min(max((t - clip_start) / a.shrink, 0), 1)) if footage else 0.0

        # camera: overview -> follow (-> closer follow in the inset) -> overview
        if t < intro:
            z_mix = ease(max(0, (t - intro * 0.4) / (intro * 0.6)))
        elif not footage and t > intro + leg_a:
            z_mix = 1 - ease(min((t - intro - leg_a) / (a.outro * 0.6), 1))
        else:
            z_mix = 1
        zoom = fit_zoom + (a.zoom - fit_zoom) * z_mix
        zoom = zoom + (a.inset_zoom - zoom) * ins
        target = overview_c + (pos - overview_c) * z_mix
        cam_c = target if f == 0 else cam_c + (target - cam_c) * 0.25
        cw, ch = W / zoom, H / zoom
        x0, y0 = cam_c[0] - cw / 2, cam_c[1] - ch / 2
        frame = Image.new("RGB", (int(cw), int(ch)), BG)
        frame.paste(base, (int(-x0), int(-y0)))
        frame = frame.resize((W, H), Image.BILINEAR if zoom < 1 else Image.LANCZOS)
        d = ImageDraw.Draw(frame, "RGBA")

        def to_px(p):
            return ((p[0] - x0) * zoom, (p[1] - y0) * zoom)

        # things drawn on the map grow as the map shrinks, so they stay legible
        grow = 1 + (W / box - 1) * ins * 0.55
        step = max(1, int(4 / zoom))
        ghost = [to_px(p) for p in route[::step]]
        d.line(ghost, fill=(*TRAIL, 45), width=int(max(3, 5 * zoom) * grow), joint="curve")
        tw_ = int(16 * min(zoom, 1.3) * grow)
        if idx > 1:
            trail = [to_px(p) for p in route[: idx + 1 : step]] + [to_px(pos)]
            d.line(trail, fill=(255, 255, 255, 255), width=tw_ + 6, joint="curve")
            d.line(trail, fill=(*TRAIL, 255), width=tw_, joint="curve")
        for pp, name in pins:
            px, py = to_px(pp)
            r = 12 * grow
            d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 255, 255), outline=(60, 48, 36),
                      width=int(5 * grow))
            pf = pin_font if grow < 1.2 else ImageFont.truetype(FONT, int(pin_font.size * grow * 0.8))
            d.text((px + r + 8, py), name, font=pf, fill=(60, 48, 36), anchor="lm",
                   stroke_width=int(6 * grow), stroke_fill=(255, 255, 255))
        sx, sy = to_px(pos)

        # sprite: face direction of travel, small bounce while moving
        j = min(idx + k, len(sm) - 1)
        dx = sm[j][0] - sm[max(idx - k, 0)][0]
        if abs(dx) > 2:
            facing_right = dx > 0
        spr = sprite_r if facing_right else sprite
        bob = abs(math.sin(t * 9)) * W * 0.008 * grow if moving else 0
        tilt = math.sin(t * 9) * 2.5 if moving else 0
        sp = spr.rotate(tilt, resample=Image.BICUBIC, expand=False)
        scale = (0.55 + 0.45 * z_mix) * grow  # smaller in the overview, bigger in the inset
        if abs(scale - 1) > 0.001:
            sp = sp.resize((int(sp.width * scale), int(sp.height * scale)), Image.LANCZOS)
            sh = shadow.resize((sp.width, int(shadow.height * scale)), Image.LANCZOS)
        else:
            sh = shadow
        ax, ay = int(sx - sp.width / 2), int(sy - sp.height * 0.92)
        frame.paste(sh, (ax, ay + 6), sh)
        frame.paste(sp, (ax, int(ay - bob)), sp)

        # header card, faded out as the map shrinks away
        if ins < 0.99:
            card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            cd = ImageDraw.Draw(card)
            title = a.title or data.get("place", "").split(",")[0]
            tw = title_font.getlength(title)
            cx = W / 2
            cd.rounded_rectangle((cx - tw / 2 - 40, H * 0.06, cx + tw / 2 + 40, H * 0.06 + title_font.size + 50),
                                 radius=40, fill=(255, 255, 255, 230))
            cd.text((cx, H * 0.06 + 25), title, font=title_font, fill=(60, 48, 36), anchor="mt")
            km = route_m * (idx / max(len(route) - 1, 1)) / 1000
            cd.text((cx, H * 0.06 + title_font.size + 75), f"{km:.2f} km", font=small_font,
                    fill=(60, 48, 36), anchor="mt", stroke_width=6, stroke_fill=(255, 255, 255))
            if ins > 0:
                card.putalpha(card.getchannel("A").point(lambda v: int(v * (1 - ins))))
            frame.paste(card, (0, 0), card)

        if footage and t >= clip_start:
            raw = footage.stdout.read(W * H * 3)
            if len(raw) == W * H * 3:
                clip_frame = Image.frombytes("RGB", (W, H), raw)
        if clip_frame is not None and ins > 0:
            # crop rectangle: whole frame -> centred square; on screen: full -> corner box
            sy0 = (H - W) / 2 * ins
            src = frame.crop((0, int(sy0), W, int(H - sy0)))
            bw = int(W + (box - W) * ins)
            bh = int(H + (box - H) * ins)
            bx = int(box_xy[0] * ins)
            by = int(box_xy[1] * ins)
            src = src.resize((bw, bh), Image.LANCZOS)
            m = Image.new("L", (bw, bh), 0)
            rad = int(box * 0.09 * ins)
            ImageDraw.Draw(m).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=rad, fill=255)
            out = clip_frame.copy()
            od = ImageDraw.Draw(out, "RGBA")
            for s_, al in ((14, 40), (8, 60)):  # soft drop shadow
                od.rounded_rectangle((bx - s_ + 6, by - s_ + 10, bx + bw + s_ + 6, by + bh + s_ + 10),
                                     radius=rad + s_, fill=(0, 0, 0, al))
            od.rounded_rectangle((bx - 6, by - 6, bx + bw + 6, by + bh + 6), radius=rad + 6,
                                 fill=(255, 255, 255))
            out.paste(src, (bx, by), m)
            od.text((bx + bw, by + bh + 12), "© OpenStreetMap contributors", font=credit_font,
                    fill=(255, 255, 255), anchor="rt", stroke_width=2, stroke_fill=(0, 0, 0))
            frame = out
        else:
            d = ImageDraw.Draw(frame)
            d.text((W - 20, H - 20), "© OpenStreetMap contributors", font=credit_font,
                   fill=(120, 110, 100), anchor="rd")
        ff.stdin.write(frame.tobytes())
        if f % (fps * 2) == 0:
            print(f"  frame {f}/{total}", file=sys.stderr)
    ff.stdin.close()
    ff.wait()
    if footage:
        footage.stdout.close()
        footage.wait()
        # the clip's own sound, starting when the clip does
        ms = int(clip_start * 1000)
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", tmp_out, "-i", a.footage,
             "-filter_complex", f"[1:a]adelay={ms}:all=1,apad[a]", "-map", "0:v", "-map", "[a]",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out],
            check=True)
        Path(tmp_out).unlink()
    print(f"route {route_m/1000:.2f} km, {total} frames -> {a.out}")


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sprite")
    s.add_argument("--sheet", required=True)
    s.add_argument("--cell", type=int, default=0)
    s.add_argument("--cols", type=int, default=2)
    s.add_argument("--rows", type=int, default=3)
    s.add_argument("--out", required=True)
    s = sub.add_parser("fetch")
    s.add_argument("--place", default="Hyde Park, London")
    s.add_argument("--radius", type=float, default=800, help="metres around the place")
    s.add_argument("--bbox", help="s,w,n,e instead of --place lookup")
    s.add_argument("--out", required=True)
    s = sub.add_parser("render")
    s.add_argument("--area", required=True)
    s.add_argument("--sprite", required=True)
    s.add_argument("--gpx")
    s.add_argument("--via", help='"lat,lon:Label;lat,lon;..." route through these in order')
    s.add_argument("--pins", help='"lat,lon:Label;..." landmarks to mark that are not stops')
    s.add_argument("--footage", help="clip to play full screen with the map in the corner")
    s.add_argument("--footage-at", type=int, help="--via stop where the clip starts (default: second to last)")
    s.add_argument("--shrink", type=float, default=1.0, help="seconds for the map to shrink into the corner")
    s.add_argument("--hold", type=float, default=3.0, help="seconds parked at the end of the clip")
    s.add_argument("--inset-size", type=int, default=420)
    s.add_argument("--inset-margin", type=int, default=40)
    s.add_argument("--inset-zoom", type=float, default=1.8)
    s.add_argument("--seed", type=int, default=1)
    s.add_argument("--title")
    s.add_argument("--ppm", type=float, default=2.0, help="map pixels per metre")
    s.add_argument("--zoom", type=float, default=1.0)
    s.add_argument("--seconds", type=float, default=20)
    s.add_argument("--intro", type=float, default=2.0)
    s.add_argument("--outro", type=float, default=2.5)
    s.add_argument("--ease-ride", action="store_true")
    s.add_argument("--flip", action="store_true", help="mirror sprite when heading right")
    s.add_argument("--sprite-scale", type=float, default=0.13)
    s.add_argument("--width", type=int, default=1080)
    s.add_argument("--height", type=int, default=1920)
    s.add_argument("--fps", type=int, default=30)
    s.add_argument("--save-map")
    s.add_argument("--out", required=True)
    a = p.parse_args()
    {"sprite": cmd_sprite, "fetch": cmd_fetch, "render": cmd_render}[a.cmd](a)


if __name__ == "__main__":
    main()
