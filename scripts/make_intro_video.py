#!/usr/bin/env python3
"""Intro video + original Egyptian-style music, generated from platform data.

Glyph safety (author complaint 2026-12-13): Arabic text is drawn with
Noto Kufi/Sans Arabic + raqm shaping, direction='rtl'. Numbers, percent
signs and year ranges are drawn as separate LTR segments so bidi never
reverses them. No decorative symbols (no bullets, arrows, Arabic percent).
Music is an original synthesized track in hijaz mode: oud-like plucks
(Karplus-Strong), qanun arpeggios, ney-like breathy line, doholla/riq
percussion. No copyrighted melody.
"""
import json, math, pathlib, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = json.loads((ROOT / "data/platform.json").read_text(encoding="utf-8"))
W, H, FPS, DUR = 1920, 1080, 30, 32
NAVY, NAVY2, PAPER, GOLD, TEAL, RUST, INK, CREAM = (
    (16,29,51),(13,60,66),(246,241,229),(209,154,31),(14,124,123),
    (199,80,43),(23,35,59),(243,236,217))
FK = "/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf"
FS = "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf"
FSB = "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"
FL = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"  # slash/percent glyphs missing in Noto Arabic
def font(p, s): return ImageFont.truetype(p, s)
def ar(d, x, y, t, f, fill, anchor="ra"):
    d.text((x, y), t, font=f, fill=fill, direction="rtl", language="ar", anchor=anchor)
def ltr(d, x, y, t, f, fill, anchor="la"):
    d.text((x, y), t, font=font(FL, f.size), fill=fill, anchor=anchor)
def bg(top, bot):
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    for i in range(H):
        k = i / H
        d.line([(0, i), (W, i)], fill=tuple(int(top[j]+(bot[j]-top[j])*k) for j in range(3)))
    for x in range(60, W, 90):
        for y in range(50, H, 90):
            d.ellipse([x, y, x+3, y+3], fill=tuple(min(255, c+18) for c in top))
    return im
def ease(k): return 1 - (1-k)**3
def conv(y, v):
    fx = D["usd"]["fx_egp_per_usd"]; cpi = D["usd"]["us_cpi"]
    f = fx[str(y)] if str(y) in fx else fx[max(fx, key=int)]
    c = cpi[str(y)] if str(y) in cpi else cpi[max(cpi, key=int)]
    return v / f * cpi["2024"] / c
def series(code, status="approved_budget"):
    return [(y, conv(y, v)) for y, v in D["core"][f"{status}|budget_sector|{code}"]]

EXP, REV = series("TOT_EXP"), series("TOT_REV")
INT = series("EXP_INTEREST"); TAX = series("TAX_REV")

def scene_title(t):
    im = bg(NAVY, NAVY2); d = ImageDraw.Draw(im)
    k = ease(min(t/1.2, 1))
    ar(d, W-140, 210, "موازنة مصر على المدى الطويل", font(FK, 104), CREAM)
    d.rectangle([W-140-980*k, 365, W-140, 373], fill=GOLD)
    ar(d, W-140, 405, "أرشيف تفاعلي من الوثائق الرسمية", font(FS, 46), (221,211,186))
    ar(d, W-140, 475, "إيرادات ومصروفات وعجز ومحافظات وقطاعات", font(FS, 46), (221,211,186))
    ltr(d, 140, 560, "1969 - 2026/27", font(FSB, 44), GOLD)
    ar(d, W-140, 560, "بالجنيه والدولار الحقيقي المعدل بالتضخم", font(FSB, 40), GOLD)
    pts = [(y, math.log10(v)) for y, v in EXP if v > 0]
    mn, mx = min(v for _, v in pts), max(v for _, v in pts)
    xy = [(140 + i/(len(pts)-1)*(W-280), 950-(v-mn)/(mx-mn)*230) for i, (_, v) in enumerate(pts)]
    n = max(2, int(len(xy)*ease(min(t/2.6, 1))))
    d.polygon(xy[:n] + [(xy[n-1][0], 980), (xy[0][0], 980)], fill=(60,70,45))
    d.line(xy[:n], fill=GOLD, width=6, joint="curve")
    d.ellipse([xy[n-1][0]-11, xy[n-1][1]-11, xy[n-1][0]+11, xy[n-1][1]+11], fill=GOLD)
    return im

def scene_lines(t):
    im = bg(PAPER, (239,231,214)); d = ImageDraw.Draw(im)
    ar(d, W-120, 70, "المالية العامة سنة بسنة", font(FK, 76), INK)
    ar(d, W-120, 175, "دولار حقيقي بدولارات 2024، مقياس لوغاريتمي", font(FS, 38), (90,100,120))
    year = 1969 + int(ease(min(t/4.4, 1)) * (2026-1969))
    ltr(d, 120, 80, str(year), font(FK, 92), RUST)
    sets = [("المصروفات", EXP, TEAL), ("الإيرادات", REV, RUST),
            ("الضرائب", TAX, GOLD), ("الفوائد", INT, (122,74,138))]
    x0, x1, y0, y1 = 180, W-160, 330, 900
    lo, hi = math.log10(8000), math.log10(160000)
    X = lambda y: x0 + (y-1969)/(2026-1969)*(x1-x0)
    Y = lambda v: y1 - (math.log10(max(v,1))-lo)/(hi-lo)*(y1-y0)
    for gv in (10000, 30000, 100000):
        d.line([(x0, Y(gv)), (x1, Y(gv))], fill=(216,205,180), width=2)
        ltr(d, x1+8, Y(gv)-16, f"{gv//1000}", font(FS, 30), (106,114,133))
    ar(d, x1+8, Y(100000)-58, "مليار دولار", font(FS, 28), (106,114,133))
    for yy in range(1970, 2027, 10):
        ltr(d, X(yy)-28, y1+18, str(yy), font(FS, 32), (106,114,133))
    d.line([(X(2005), y0), (X(2005), y1)], fill=RUST, width=2)
    ar(d, X(2005)-16, y0+6, "كسر تصنيف", font(FSB, 32), RUST)
    ltr(d, X(2005)-150, y0+52, "2005/06", font(FSB, 32), RUST, anchor="ra")
    for i, (name, s, c) in enumerate(sets):
        lx = W-140-i*330
        d.ellipse([lx-26, 252, lx, 278], fill=c)
        ar(d, lx-40, 240, name, font(FSB, 40), INK)
        pts = [(X(y), Y(v)) for y, v in s if y <= year and v > 0]
        if len(pts) > 1:
            d.line(pts, fill=c, width=6, joint="curve")
            d.ellipse([pts[-1][0]-9, pts[-1][1]-9, pts[-1][0]+9, pts[-1][1]+9], fill=c)
    ar(d, W-120, 990, "أحدث سنة بسعر صرف السنة السابقة، موسومة في الموقع", font(FS, 34), (90,100,120))
    return im

def bars_scene(t, title, subtitle, rows, dark=True, suffix="%"):
    im = bg(NAVY, NAVY2) if dark else bg(PAPER, (239,231,214))
    d = ImageDraw.Draw(im)
    fg = CREAM if dark else INK; sub = (221,211,186) if dark else (90,100,120)
    ar(d, W-120, 64, title, font(FK, 72), fg)
    ar(d, W-120, 162, subtitle, font(FS, 38), sub)
    mx = max(v for _, v in rows)
    for i, (name, v) in enumerate(rows):
        y = 258 + i*82
        k = ease(max(0, min((t-0.25*i)/0.9, 1)))
        ar(d, W-120, y, name, font(FSB, 38), fg)
        bx0, bx1 = 300, W-520
        d.rounded_rectangle([bx0, y+6, bx1, y+52], 12, fill=(52,66,88) if dark else (225,215,192))
        wdt = (bx1-bx0) * (v/mx) * k
        d.rounded_rectangle([bx1-wdt, y+6, bx1, y+52], 12,
                            fill=GOLD if i == 0 else TEAL)
        ltr(d, bx0-24, y+2, f"{v:.1f}{suffix}", font(FSB, 38), GOLD, anchor="ra")
    return im

def scene_mix(t):
    y = 2024
    tot = dict(D["core"]["approved_budget|budget_sector|TOT_EXP"])[y]
    ch = [("الفوائد","EXP_INTEREST"),("الأجور","EXP_WAGES"),("الدعم والمزايا","EXP_SUBSIDIES"),
          ("الاستثمارات","EXP_NONFIN_ASSETS"),("السلع والخدمات","EXP_GOODS_SERVICES"),
          ("مصروفات أخرى","EXP_OTHER")]
    rows = [(n, dict(D["core"][f"approved_budget|budget_sector|{c}"])[y]/tot*100) for n, c in ch]
    rows.sort(key=lambda r: -r[1])
    return bars_scene(t, "أين يذهب المال", "حصص أبواب المصروفات من الإجمالي، موازنة معتمدة 2024", rows, dark=False)

def scene_govs(t):
    y = 2020; nat = dict(D["gdp"]["Total Egypt (national total)"])[y]
    rows = sorted(((D["governorates_ar"][g], dict(v)[y]/nat*100)
                   for g, v in D["gdp"].items() if not g.startswith("Total")),
                  key=lambda r: -r[1])[:9]
    return bars_scene(t, "المحافظات والناتج والاستثمار",
                      "حصة أكبر المحافظات من الناتج الوطني 2020، بعد تصحيح مجاميع الناتج", rows)

def scene_sectors(t):
    act = D["gdp_activity"]["Total Egypt (national total)"]["2020"]
    tot = sum(act.values())
    rows = sorted(((k, v/tot*100) for k, v in act.items()), key=lambda r: -r[1])[:9]
    return bars_scene(t, "الناتج حسب القطاعات",
                      "أكبر الأنشطة من قطاع المشروعات غير المالية 2020، والاستثمار والدين مربوطان بالمحافظات في الموقع",
                      rows, dark=False)

def scene_close(t):
    im = bg(NAVY, NAVY2); d = ImageDraw.Draw(im)
    ar(d, W//2, 300, "كل رقم من وثيقة رسمية", font(FK, 92), CREAM, anchor="ma")
    ar(d, W//2, 450, "وكل فجوة معلنة، لا مقدرة", font(FS, 52), (221,211,186), anchor="ma")
    ltr(d, W//2, 620, "adawy2050.github.io/egypt-budget-platform",
        font(FSB, 46), GOLD, anchor="ma")
    ar(d, W//2, 730, "موسيقى أصلية مولدة لهذا الفيديو بروح مصرية", font(FS, 36),
       (180,170,145), anchor="ma")
    return im

SCENES = [(0, 6, scene_title), (6, 13, scene_lines), (13, 18.5, scene_mix),
          (18.5, 24, scene_govs), (24, 29, scene_sectors), (29, 32, scene_close)]
def frame(t):
    for a, b, fn in SCENES:
        if a <= t < b:
            im = fn(t-a)
            if t-a < 0.45 and a > 0:  # crossfade in
                pa, pb, pf = [(aa, bb, f) for aa, bb, f in SCENES if bb == a][0]
                prev = pf(pb-pa-0.01)
                im = Image.blend(prev, im, (t-a)/0.45)
            return im
    return scene_close(3)

# ---------------- original Egyptian-style music ----------------
SR = 44100
def pluck(freq, dur, amp, bright=0.996):
    n = int(SR*dur); buf = np.random.default_rng(int(freq*10)).uniform(-1, 1, int(SR/freq)+2)
    out = np.zeros(n); idx = 0
    for i in range(n):
        cur = buf[idx]; nxt = buf[(idx+1) % len(buf)]
        buf[idx] = bright*0.5*(cur+nxt); out[i] = cur*amp; idx = (idx+1) % len(buf)
    return out*np.exp(-np.linspace(0, 2.2, n))
def ney(freq, dur, amp):
    tt = np.arange(int(SR*dur))/SR
    vib = 1 + 0.006*np.sin(2*np.pi*5.2*tt)
    ph = 2*np.pi*freq*np.cumsum(vib)/SR
    tone = np.sin(ph) + 0.18*np.sin(2*ph) + 0.05*np.sin(3*ph)
    breath = np.random.default_rng(7).normal(0, 0.05, len(tt))
    env = np.minimum(tt/0.12, 1)*np.minimum((dur-tt)/0.18, 1)
    return (tone+breath)*amp*np.clip(env, 0, 1)
def dum(amp=0.9):
    tt = np.arange(int(SR*0.28))/SR
    f = 130*np.exp(-tt*7)+62
    return np.sin(2*np.pi*np.cumsum(f)/SR)*amp*np.exp(-tt*11)
def tak(amp=0.35):
    n = int(SR*0.09); x = np.random.default_rng(3).normal(0, 1, n)
    return np.diff(np.concatenate([[0], x]))*amp*np.exp(-np.linspace(0, 5, n))
def music():
    # hijaz on D: D Eb F# G A Bb C
    base = 146.83
    scale = [0, 1, 4, 5, 7, 8, 10, 12, 13, 16, 17]
    f = lambda s: base*2**(scale[s]/12)
    # original melody (scale degrees, beats), composed for this video
    melody = [(7,1),(8,0.5),(7,0.5),(9,1),(8,1),(7,0.5),(6,0.5),(5,1),(4,1),
              (5,0.5),(6,0.5),(7,2),(6,1),(5,0.5),(4,0.5),(3,1),(4,1),(2,2),
              (3,1),(4,0.5),(5,0.5),(7,1),(8,1),(9,0.5),(8,0.5),(7,1),(6,1),
              (5,2),(4,1),(3,0.5),(2,0.5),(1,1),(0,3)]
    beat = 0.62; total = DUR
    L = np.zeros(int(SR*total)); R = np.zeros_like(L)
    def add(sig, at, pan=0.0):
        i = int(at*SR); j = min(len(L), i+len(sig))
        if j > i:
            L[i:j] += sig[:j-i]*math.sqrt((1-pan)/2*2)*0.8
            R[i:j] += sig[:j-i]*math.sqrt((1+pan)/2*2)*0.8
    t = 0.4
    for deg, b in melody:
        add(ney(f(deg)*2, b*beat*0.98, 0.16), t, pan=-0.25)
        add(pluck(f(deg), b*beat+0.7, 0.30), t, pan=0.3)
        t += b*beat
        if t > total-3: break
    # qanun arpeggio ostinato
    arp = [0, 4, 7, 9, 7, 4, 5, 4]
    t = 0.4; i = 0
    while t < total-1.2:
        add(pluck(f(arp[i % len(arp)])*2, 0.5, 0.10, bright=0.992), t, pan=0.45)
        t += beat/2; i += 1
    # wahda rhythm: dum tak tak dum tak
    t = 0.4
    while t < total-1.0:
        for off, kind in [(0, dum), (1, tak), (2, tak), (3, dum), (4, tak)]:
            add(kind(0.55 if kind is dum else 0.22), t+off*beat/2, pan=0)
        t += beat*2.5
    # drone D + A
    tt = np.arange(len(L))/SR
    drone = 0.05*np.sin(2*np.pi*base/2*tt) + 0.03*np.sin(2*np.pi*base*1.5*tt)
    L += drone; R += drone
    fade = np.minimum(tt/0.8, 1)*np.minimum((total-tt)/2.0, 1)
    x = np.stack([L, R], 1)*np.clip(fade, 0, 1)[:, None]
    x = x/max(1e-9, np.abs(x).max())*0.82
    return (x*32767).astype(np.int16)

def main():
    wav = ROOT/"media/intro_music.wav"
    with wave.open(str(wav), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(music().tobytes())
    out = ROOT/"media/intro.mp4"
    proc = subprocess.Popen(
        ["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24",
         "-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(wav),
         "-c:v","libx264","-pix_fmt","yuv420p","-crf","19","-preset","medium",
         "-c:a","aac","-b:a","160k","-shortest",str(out)], stdin=subprocess.PIPE)
    for i in range(FPS*DUR):
        proc.stdin.write(frame(i/FPS).tobytes())
    proc.stdin.close(); proc.wait()
    assert proc.returncode == 0
    print("wrote", out, out.stat().st_size//1024, "KB and", wav.name)

if __name__ == "__main__":
    main()
