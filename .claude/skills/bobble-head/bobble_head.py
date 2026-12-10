# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["numpy", "opencv-python-headless", "pillow", "rembg[cpu]"]
# ///
"""Bobble heads: freeze a snapshot of each head, enlarge it on a neck that tapers
into the body, and lay it over a clip for about a second while the real heads
underneath are painted out frame by frame.

    uv run bobble_head.py sheet  CLIP --start 0 --end 5 --fps 2 --out sheet.png [--crop x,y,w,h]
    uv run bobble_head.py trim   SRC --start 171.5 --dur 5 --out clip.mp4
    uv run bobble_head.py cutout bobble.json   # freeze.png, cut.png, grid.png next to the config
    uv run bobble_head.py still  bobble.json   # still.png, still_zoom.png
    uv run bobble_head.py video  bobble.json   # the clip, plus check.png (every effect frame)

All coordinates in bobble.json are pixels of the full video frame.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

MASK_ON = 76            # rembg mask value (0-255) that counts as "dog"
POP = (0.25, 0.55, 0.85, 1.06, 1.03)   # grow-in curve (share of the enlargement), slight overshoot


# ---------------------------------------------------------------- video I/O
def probe(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                          'stream=width,height,r_frame_rate', '-of', 'json', path],
                         capture_output=True, text=True, check=True).stdout
    s = json.loads(out)['streams'][0]
    n, d = s['r_frame_rate'].split('/')
    return s['width'], s['height'], s['r_frame_rate'], float(n) / float(d)


def read_frames(path, w, h, first=None, count=None):
    vf = ['-vf', f"select='between(n,{first},{first + count - 1})'", '-fps_mode', 'passthrough'] if first is not None else []
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, *vf, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(w * h * 3)
        if len(b) < w * h * 3:
            break
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    p.wait()


# ---------------------------------------------------------------- config
class Cfg:
    def __init__(self, path):
        self.dir = os.path.dirname(os.path.abspath(path))
        c = json.load(open(path))
        self.c = c
        self.clip = self.p(c['clip'])
        self.out = self.p(c.get('out', os.path.splitext(c['clip'])[0] + '_bobble.mp4'))
        self.W, self.H, self.rate, self.fps = probe(self.clip)
        self.k0 = round(c['freeze_at'] * self.fps)
        self.N = round(c.get('seconds', 1.0) * self.fps)
        self.S = c.get('scale', 1.7)
        self.cx, self.cy, self.cw, self.ch = c['crop']
        pad = c.get('work_pad', 150)        # per-frame rembg area: the crop grown by this much
        self.work = (max(self.cx - pad, 0), max(self.cy - pad, 0),
                     min(self.cx + self.cw + pad, self.W), min(self.cy + self.ch + pad, self.H))
        self.heads = c['heads']
        self.tracks = c.get('tracks', {})
        self.clear = c.get('clear', [])
        self.clone = c.get('clone', [])

    def p(self, name):
        return name if os.path.isabs(name) else os.path.join(self.dir, name)


def rembg_mask(img_rgb, sess, alpha=False):
    from rembg import remove
    im = Image.fromarray(np.ascontiguousarray(img_rgb))
    return remove(im, session=sess) if alpha else np.array(remove(im, session=sess, only_mask=True))


def session():
    from rembg import new_session
    return new_session('isnet-general-use')


# ---------------------------------------------------------------- cutout
def cmd_cutout(cfg: Cfg):
    f = next(read_frames(cfg.clip, cfg.W, cfg.H, cfg.k0, 1))
    Image.fromarray(f).save(cfg.p('freeze.png'))
    crop = f[cfg.cy:cfg.cy + cfg.ch, cfg.cx:cfg.cx + cfg.cw]
    cut = rembg_mask(crop, session(), alpha=True)
    cut.save(cfg.p('cut.png'))
    # grid over the cut-out on magenta, 2x, lines every 20 px, labels in frame coords every 100
    bg = Image.new('RGBA', cut.size, (255, 0, 255, 255)); bg.alpha_composite(cut)
    im = bg.convert('RGB').resize((cfg.cw * 2, cfg.ch * 2)); d = ImageDraw.Draw(im)
    for x in range((cfg.cx + 19) // 20 * 20, cfg.cx + cfg.cw, 20):
        X = (x - cfg.cx) * 2; d.line([(X, 0), (X, im.height)], fill=(255, 255, 0) if x % 100 == 0 else (40, 40, 40))
        if x % 100 == 0: d.text((X + 3, 3), str(x), fill=(255, 255, 0))
    for y in range((cfg.cy + 19) // 20 * 20, cfg.cy + cfg.ch, 20):
        Y = (y - cfg.cy) * 2; d.line([(0, Y), (im.width, Y)], fill=(255, 255, 0) if y % 100 == 0 else (40, 40, 40))
        if y % 100 == 0: d.text((3, Y + 3), str(y), fill=(255, 255, 0))
    im.save(cfg.p('grid.png'))
    print('wrote', cfg.p('freeze.png'), cfg.p('cut.png'), cfg.p('grid.png'))


# ---------------------------------------------------------------- head layers
class Heads:
    """Enlarged-head layers built from cut.png (the freeze frame's rembg cut-out)."""

    def __init__(self, cfg: Cfg):
        self.cfg = cfg
        if not os.path.exists(cfg.p('cut.png')):
            cmd_cutout(cfg)
        self.cut = np.array(Image.open(cfg.p('cut.png')).convert('RGBA'), np.float32)
        self.cache = {}

    def layers(self, scale):
        key = round(scale, 3)
        if key not in self.cache:
            self.cache[key] = {h['name']: self._one(h, key) for h in self.cfg.heads}
        return self.cache[key]

    def _one(self, h, scale, fade=30):
        c = self.cfg; H, W = self.cut.shape[:2]
        poly = [(x - c.cx, y - c.cy) for x, y in h['polygon']]
        ax, chin, base = h['anchor_x'] - c.cx, h['chin'] - c.cy, h['base'] - c.cy
        assert 0 < chin < base < H, f"{h['name']}: need crop top < chin < base < crop bottom"
        m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon(poly, fill=255)
        m = np.array(m.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
        src = self.cut.copy(); src[..., 3] *= m
        # row-wise warp: `scale` above the chin, tapering to 1.0 at the neck base, so the neck
        # meets the untouched body; growth is centred on anchor_x
        rows = np.arange(H, dtype=np.float32)
        s = np.where(rows <= chin, scale, np.interp(rows, [chin, base], [scale, 1.0])); s[rows >= base] = 1.0
        Y = base - np.concatenate([[0], np.cumsum(s[::-1])])[::-1][:H]; Y = Y - (Y[base] - base)
        top = int(np.floor(Y[0])) - 2; DW = W * 2; dx0 = int(ax) - W
        Yd = np.arange(top, base + 1, dtype=np.float32)
        v = np.interp(Yd, Y[:base + 1], rows[:base + 1]).astype(np.float32)
        sv = np.interp(v, rows, s).astype(np.float32)
        Xd = np.arange(dx0, dx0 + DW, dtype=np.float32)
        mapx = (ax + (Xd[None, :] - ax) / sv[:, None]).astype(np.float32)
        mapy = np.repeat(v[:, None], DW, 1).astype(np.float32)
        warped = np.clip(cv2.remap(src, mapx, mapy, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=0), 0, 255)
        warped[..., 3] *= np.clip((base - v) / fade, 0, 1)[:, None]          # soft neck bottom
        wgt = ((sv - 1) / max(c.S - 1, 1e-3)).clip(0, 1)[:, None]            # shadow only under the enlarged part
        shadow = cv2.GaussianBlur(warped[..., 3] * wgt * 0.25, (0, 0), 8)
        out = np.zeros((c.H, c.W, 3), np.float32); A = np.zeros((c.H, c.W), np.float32)

        def comp(rgb, a, x, y):
            hh, ww = a.shape; y0, x0 = max(y, 0), max(x, 0); y1, x1 = min(y + hh, c.H), min(x + ww, c.W)
            a = a[y0 - y:y1 - y, x0 - x:x1 - x] / 255; r = rgb[y0 - y:y1 - y, x0 - x:x1 - x]
            out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - a[..., None]) + r * a[..., None]
            A[y0:y1, x0:x1] = A[y0:y1, x0:x1] * (1 - a) + a
        fx, fy = c.cx + dx0, c.cy + top
        comp(np.zeros_like(warped[..., :3]), shadow, fx + 6, fy + 10)
        comp(warped[..., :3], warped[..., 3], fx, fy)
        return out, A          # premultiplied rgb, alpha


# ---------------------------------------------------------------- tracking
def shift(img, dx, dy, W, H):
    return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H))


def smooth(xy, raw=None, k=7, jump=12, min_score=0.5):
    xy = xy.copy()
    if raw is not None:   # replace low-score or jumpy samples by the local median
        for j in range(len(xy)):
            lo, hi = max(0, j - 4), min(len(xy), j + 5); med = np.median(raw[lo:hi, :2], 0)
            if raw[j, 2] < min_score or np.abs(raw[j, :2] - med).max() > jump:
                xy[j] = med
    ker = np.ones(k) / k
    return np.stack([np.convolve(np.pad(xy[:, c], k // 2, mode='edge'), ker, 'valid') for c in (0, 1)], 1)


def window_track(frames, win, R=90):
    """Template-match a frame window (x0,y0,x1,y1) of the first frame through the others."""
    x0, y0, x1, y1 = win; Hf, Wf = frames[0].shape[:2]
    g = lambda f, a, b, c_, d: cv2.cvtColor(np.ascontiguousarray(f[b:d, a:c_]), cv2.COLOR_RGB2GRAY)
    T = g(frames[0], x0, y0, x1, y1)
    sx0, sy0, sx1, sy1 = max(x0 - R, 0), max(y0 - R, 0), min(x1 + R, Wf), min(y1 + R, Hf)
    raw = []
    for f in frames:
        r = cv2.matchTemplate(g(f, sx0, sy0, sx1, sy1), T, cv2.TM_CCOEFF_NORMED)
        _, mx, _, (px, py) = cv2.minMaxLoc(r)
        raw.append((px + sx0 - x0, py + sy0 - y0, mx))
    raw = np.array(raw, np.float32)
    print(f'  window {win}: lowest match {raw[:, 2].min():.2f}')
    return smooth(raw[:, :2], raw)


def poly_mask(poly, W, H):
    z = Image.new('L', (W, H), 0); ImageDraw.Draw(z).polygon([tuple(p) for p in poly], fill=255)
    return np.array(z)


def compute_tracks(cfg, frames, masks):
    """Every track is an (N,2) array of (dx,dy) from the freeze frame. Window tracks first,
    then mask-centroid tracks, which may move their region with a window track."""
    tr = {'none': np.zeros((len(frames), 2))}
    for name, t in cfg.tracks.items():
        if 'window' in t:
            tr[name] = window_track(frames, t['window'])
    for name, t in cfg.tracks.items():
        if 'mask_centroid' in t:
            mc = t['mask_centroid']; base = tr[mc.get('move_with', 'none')]
            reg = poly_mask(mc['region'], cfg.W, cfg.H)
            wx0, wy0, wx1, wy1 = cfg.work; pts = []
            for j in range(len(frames)):
                r = shift(reg, *base[j], cfg.W, cfg.H)[wy0:wy1, wx0:wx1] > 0
                ys, xs = np.nonzero(r & (masks[j] > MASK_ON))
                pts.append((xs.mean(), ys.mean()) if len(xs) else (np.nan, np.nan))
            pts = np.array(pts)
            for j in range(1, len(pts)):          # carry over frames with no pixels
                if np.isnan(pts[j]).any(): pts[j] = pts[j - 1]
            tr[name] = smooth(pts - pts[0])
    for name, a in tr.items():
        if name != 'none':
            print(f'  track {name}: ' + ' '.join(f'({x:.0f},{y:.0f})' for x, y in a[::max(len(a) // 6, 1)]))
    return tr


# ---------------------------------------------------------------- one frame
class Painter:
    def __init__(self, cfg: Cfg):
        self.cfg = cfg; c = cfg
        self.heads = Heads(cfg)
        # zone where each real head can be: polygon above its chin, grown 60 px
        self.zones = {}
        for h in c.heads:
            z = poly_mask(h['polygon'], c.W, c.H); z[h['chin'] + 12:] = 0
            self.zones[h['name']] = cv2.dilate(z, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (121, 121)))
        self.clears = [(poly_mask(z['polygon'], c.W, c.H), z.get('track', 'none')) for z in c.clear]

    def frame(self, f, mask, sh, scale):
        """f: frame; mask: rembg mask of the work area; sh: {track: (dx,dy)}; scale: head scale."""
        c = self.cfg; wx0, wy0, wx1, wy1 = c.work
        yy = np.arange(wy0, wy1)[:, None]
        dog = mask > MASK_ON
        disk = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        hole = np.zeros((wy1 - wy0, wx1 - wx0), np.uint8)
        for h in c.heads:      # real head: dog pixels in its zone above its (tracked) clear line
            dx, dy = sh[h.get('track', 'none')]
            z = (shift(self.zones[h['name']], dx, dy, c.W, c.H)[wy0:wy1, wx0:wx1] > 0) & (yy < h.get('clear_to', h['chin'] + 10) + dy)
            hole |= cv2.dilate((dog & z).astype(np.uint8) * 255, disk(8)) & (z.astype(np.uint8) * 255)
            if h.get('grow'):  # rembg can drop a hanging tongue: widen the paint-out below the chin only
                below = z & (yy >= h['chin'] + dy)
                hole |= cv2.dilate((dog & z).astype(np.uint8) * 255, disk(h['grow'])) & (below.astype(np.uint8) * 255)
        for z, t in self.clears:
            hole |= cv2.dilate((dog & (shift(z, *sh[t], c.W, c.H)[wy0:wy1, wx0:wx1] > 0)).astype(np.uint8) * 255, disk(8))
        g = f.copy()
        bgr = cv2.cvtColor(np.ascontiguousarray(f[wy0:wy1, wx0:wx1]), cv2.COLOR_RGB2BGR)
        g[wy0:wy1, wx0:wx1] = cv2.cvtColor(cv2.inpaint(bgr, hole, 7, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB)
        out = g.astype(np.float32)
        if c.clone:            # rebuild straight things (a wagon post) inpainting smudges
            soft = np.zeros((c.H, c.W), np.float32)
            soft[wy0:wy1, wx0:wx1] = cv2.GaussianBlur(hole.astype(np.float32) / 255, (0, 0), 4)
            for cl in c.clone:
                dx, dy = (int(round(v)) for v in sh[cl.get('track', 'none')])
                x0, y0, x1, y1 = cl['box']; x0 += dx; x1 += dx; y0 += dy; y1 += dy
                fx, fy = cl['from']
                src = f[y0 + fy:y1 + fy, x0 + fx:x1 + fx].astype(np.float32)
                w = soft[y0:y1, x0:x1, None]
                out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - w) + src * w
        L = self.heads.layers(scale)
        for h in c.heads:      # listed order = back to front
            rgb, A = L[h['name']]; dx, dy = sh[h.get('track', 'none')]
            out = out * (1 - shift(A, dx, dy, c.W, c.H)[..., None]) + shift(rgb, dx, dy, c.W, c.H)
        return out.clip(0, 255).astype(np.uint8)


def scale_at(i, N, S):
    if i < len(POP): return 1 + (S - 1) * POP[i]
    j = N - 1 - i
    if j < len(POP) - 1: return 1 + (S - 1) * (j + 1) / len(POP)
    return S


# ---------------------------------------------------------------- commands
def cmd_still(cfg: Cfg):
    f = next(read_frames(cfg.clip, cfg.W, cfg.H, cfg.k0, 1))
    wx0, wy0, wx1, wy1 = cfg.work
    mask = rembg_mask(f[wy0:wy1, wx0:wx1], session())
    sh = {k: (0.0, 0.0) for k in ['none', *cfg.tracks]}
    o = Painter(cfg).frame(f, mask, sh, cfg.S)
    Image.fromarray(o).save(cfg.p('still.png'))
    Image.fromarray(o[max(cfg.cy - 120, 0):cfg.cy + cfg.ch + 80, max(cfg.cx - 80, 0):cfg.cx + cfg.cw + 80]).save(cfg.p('still_zoom.png'))
    print('wrote', cfg.p('still.png'), cfg.p('still_zoom.png'))


def cmd_video(cfg: Cfg):
    c = cfg
    print(f'freeze frame {c.k0}, {c.N} effect frames, scale {c.S}')
    eff = list(read_frames(c.clip, c.W, c.H, c.k0, c.N))
    wx0, wy0, wx1, wy1 = c.work
    sess = session()
    print('  rembg on every effect frame...')
    masks = [rembg_mask(f[wy0:wy1, wx0:wx1], sess) for f in eff]
    tr = compute_tracks(c, eff, masks)
    painter = Painter(c)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{c.W}x{c.H}',
                            '-r', c.rate, '-i', '-', '-i', c.clip, '-map', '0:v', '-map', '1:a?', '-c:v', 'libx264',
                            '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'copy',
                            '-movflags', '+faststart', c.out], stdin=subprocess.PIPE)
    for i, f in enumerate(read_frames(c.clip, c.W, c.H)):
        j = i - c.k0
        if 0 <= j < c.N:
            f = painter.frame(eff[j], masks[j], {k: tuple(v[j]) for k, v in tr.items()}, scale_at(j, c.N, c.S))
        enc.stdin.write(np.ascontiguousarray(f).tobytes())
    enc.stdin.close(); enc.wait()
    # every effect frame plus 4 either side, frame numbers burned in
    a, b = max(c.k0 - 4, 0), c.k0 + c.N + 3
    rows = -(-(b - a + 1) // 10)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', c.out, '-vf',
                    f"select='between(n,{a},{b})',crop={wx1 - wx0}:{wy1 - wy0}:{wx0}:{wy0},scale=260:-1,"
                    f"drawtext=text='%{{n}}':x=4:y=4:fontsize=18:fontcolor=yellow:box=1:boxcolor=black,tile=10x{rows}",
                    '-frames:v', '1', '-fps_mode', 'passthrough', c.p('check.png')], check=True)
    print('wrote', c.out, c.p('check.png'))


def cmd_sheet(a):
    W, H, rate, fps = probe(a.clip)
    vf = [f'fps={a.fps}']
    if a.crop:
        x, y, w, h = a.crop.split(','); vf.append(f'crop={w}:{h}:{x}:{y}')
    n = int(round((a.end - a.start) * a.fps)); cols = min(n, 8); rows = -(-n // cols)
    vf += ['scale=320:-1', f"drawtext=text='%{{pts\\:hms\\:{a.start}}}':x=4:y=4:fontsize=16:fontcolor=yellow:box=1:boxcolor=black",
           f'tile={cols}x{rows}']
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(a.start), '-t', str(a.end - a.start), '-i', a.clip,
                    '-vf', ','.join(vf), '-frames:v', '1', a.out], check=True)
    print('wrote', a.out)


def cmd_trim(a):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(a.start), '-i', a.src, '-t', str(a.dur),
                    '-map', '0:v:0', '-map', '0:a:0?', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium',
                    '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', a.out], check=True)
    print('wrote', a.out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    s = sp.add_parser('sheet'); s.add_argument('clip'); s.add_argument('--start', type=float, default=0)
    s.add_argument('--end', type=float, required=True); s.add_argument('--fps', type=float, default=2)
    s.add_argument('--crop'); s.add_argument('--out', required=True)
    t = sp.add_parser('trim'); t.add_argument('src'); t.add_argument('--start', type=float, required=True)
    t.add_argument('--dur', type=float, default=5); t.add_argument('--out', required=True)
    for name in ('cutout', 'still', 'video'):
        sp.add_parser(name).add_argument('config')
    a = ap.parse_args()
    if a.cmd == 'sheet': cmd_sheet(a)
    elif a.cmd == 'trim': cmd_trim(a)
    else: {'cutout': cmd_cutout, 'still': cmd_still, 'video': cmd_video}[a.cmd](Cfg(a.config))


if __name__ == '__main__':
    main()
