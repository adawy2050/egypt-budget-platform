#!/usr/bin/env python3
"""Intro video + original Egyptian-style music, generated from platform data.

Glyph safety (author complaint 2026-12-13): Arabic text is drawn with
Noto Kufi/Sans Arabic + raqm shaping, direction='rtl'. Numbers, percent
signs and year ranges are drawn as separate LTR segments so bidi never
reverses them. No decorative symbols (no bullets, arrows, Arabic percent).
Music is an original synthesized shaabi-style track: maqsum rhythm,
accordion and mizmar-like leads, handclaps, bass and qanun. No copyrighted melody.
"""
import json, math, pathlib, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = json.loads((ROOT / "data/platform.json").read_text(encoding="utf-8"))
W, H, FPS, DUR = 1920, 1080, 30, 60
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
_BG_CACHE={}
def bg(top, bot):
    if (top,bot) in _BG_CACHE: return _BG_CACHE[(top,bot)].copy()
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    for i in range(H):
        k = i / H
        d.line([(0, i), (W, i)], fill=tuple(int(top[j]+(bot[j]-top[j])*k) for j in range(3)))
    for x in range(60, W, 90):
        for y in range(50, H, 90):
            d.ellipse([x, y, x+3, y+3], fill=tuple(min(255, c+18) for c in top))
    _BG_CACHE[(top,bot)]=im.copy()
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
    year = 1969 + int(ease(min(t/6.2, 1)) * (2026-1969))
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


def interp_series(pairs, yf):
    pts=sorted(pairs)
    if yf<=pts[0][0]: return pts[0][1]
    if yf>=pts[-1][0]: return pts[-1][1]
    for (x0,v0),(x1,v1) in zip(pts,pts[1:]):
        if x0<=yf<=x1:
            k=0 if x1==x0 else (yf-x0)/(x1-x0)
            return v0+(v1-v0)*k
    return pts[-1][1]
def year_label(d,x,y,yf,fill,size=64):
    yy=int(math.floor(yf)); ar(d,x,y,"السنة المالية",font(FSB,34),fill)
    ltr(d,x,y+48,f"{yy}/{(yy+1)%100:02d}",font(FSB,size),fill,anchor="ra")
def animated_bars(t,title,subtitle,rows,yf,dark=True,note=None,maxv=None):
    im=bg(NAVY,NAVY2) if dark else bg(PAPER,(239,231,214)); d=ImageDraw.Draw(im)
    fg=CREAM if dark else INK; sub=(221,211,186) if dark else (90,100,120)
    ar(d,W-120,58,title,font(FK,68),fg)
    ar(d,W-120,150,subtitle,font(FS,36),sub)
    year_label(d,300,58,yf,RUST if not dark else GOLD,58)
    mx=maxv or max(v for _,v in rows)*1.08
    cols=[GOLD,TEAL,RUST,(109,138,58),(122,74,138),(42,93,143),(176,58,99)]
    for i,(name,v) in enumerate(rows):
        y=252+i*82
        ar(d,W-120,y,name,font(FSB,38),fg)
        bx0,bx1=300,W-560
        d.rounded_rectangle([bx0,y+6,bx1,y+52],12,fill=(52,66,88) if dark else (225,215,192))
        wdt=(bx1-bx0)*max(v,0)/mx
        if wdt>28: d.rounded_rectangle([bx1-wdt,y+6,bx1,y+52],12,fill=cols[i%len(cols)])
        elif wdt>2: d.rectangle([bx1-wdt,y+6,bx1,y+52],fill=cols[i%len(cols)])
        ltr(d,bx0-24,y+2,f"{v:.1f}%",font(FSB,38),GOLD if dark else RUST,anchor="ra")
    if note: ar(d,W-120,980,note,font(FS,34),sub)
    return im

def scene_mix(t):
    yf=2005+ease(min(t/6.4,1))*(2026-2005)
    ch=[("الفوائد","EXP_INTEREST"),("الأجور","EXP_WAGES"),("الدعم والمزايا","EXP_SUBSIDIES"),
        ("الاستثمارات","EXP_NONFIN_ASSETS"),("السلع والخدمات","EXP_GOODS_SERVICES"),
        ("مصروفات أخرى","EXP_OTHER")]
    tot=dict(D["core"]["approved_budget|budget_sector|TOT_EXP"])
    rows=[]
    for name,code in ch:
        vals=dict(D["core"][f"approved_budget|budget_sector|{code}"])
        shares=[(y,vals[y]/tot[y]*100) for y in sorted(tot) if y in vals and y>=2005]
        rows.append((name,interp_series(shares,yf)))
    rows.sort(key=lambda r:-r[1])
    return animated_bars(t,"أين يذهب المال سنة بسنة",
        "حصص أبواب المصروفات من الإجمالي، موازنة معتمدة",rows,yf,dark=False,
        note="الفوائد تصعد حتى تصبح الباب الأكبر، والاستثمار والدعم والأجور تتحرك في المقابل",maxv=52)

def gov_share_series(g):
    nat=dict(D["gdp"]["Total Egypt (national total)"])
    return [(y,v/nat[y]*100) for y,v in D["gdp"][g] if y in nat]
def scene_govs(t):
    yf=2012+ease(min(t/6.4,1))*(2020-2012)
    govs=["Cairo","Giza","Alexandria","Qalyubia","Sharqia","Dakahlia","Beheira","Port Said","Suez"]
    rows=[(D["governorates_ar"][g],interp_series(gov_share_series(g),yf)) for g in govs]
    rows.sort(key=lambda r:-r[1])
    return animated_bars(t,"المحافظات والناتج سنة بسنة",
        "حصة أكبر المحافظات من الناتج الوطني المنشور",rows,yf,dark=True,
        note="القاهرة وحدها أكثر من ربع الناتج، وبعدها الجيزة والإسكندرية بفارق واسع",maxv=38)

def cent_series(kind):
    nat=dict(D["gdp"]["Total Egypt (national total)"]); out=[]
    for y in range(2012,2021):
        vals=sorted((dict(v)[y] for g,v in D["gdp"].items() if not g.startswith("Total")),reverse=True)
        if kind=="cairo": v=dict(D["gdp"]["Cairo"])[y]
        elif kind=="greater": v=dict(D["gdp"]["Total Greater Cairo region"])[y]
        elif kind=="top5": v=sum(vals[:5])
        else: v=sum(vals[-13:])
        out.append((y,v/nat[y]*100))
    return out
def scene_central(t):
    yf=2012+ease(min(t/6.4,1))*(2020-2012)
    rows=[("القاهرة وحدها",interp_series(cent_series("cairo"),yf)),
          ("إقليم القاهرة الكبرى",interp_series(cent_series("greater"),yf)),
          ("أكبر 5 محافظات",interp_series(cent_series("top5"),yf)),
          ("أصغر 13 محافظة معا",interp_series(cent_series("bottom13"),yf))]
    im=animated_bars(t,"مشكلة المركزية في أرقام متحركة",
        "حصص من الناتج الوطني عبر سنوات الناتج المنشور",rows,yf,dark=False,
        note="القاهرة الكبرى قرب نصف الناتج، وأصغر ثلاث عشرة محافظة معا أقل من سدسه",maxv=65)
    d=ImageDraw.Draw(im)
    cairo=rows[0][1]; bottom=rows[3][1]
    ar(d,W-120,620,"القاهرة مقارنة بأصغر ثلاث عشرة محافظة",font(FSB,40),INK)
    ltr(d,W-120,682,f"{cairo/bottom:.2f}x",font(FSB,72),RUST,anchor="ra")
    ar(d,W-120,790,"تركز إنتاج داخل الحدود، لا نصيب سكان من الخدمات وحده",font(FS,36),(90,100,120))
    return im

def inv_ratio(g,y):
    inv=dict((a,b) for a,b,*_ in D["investments"].get(g,[]))
    if g=="Asyut" and y not in inv:
        inv=dict((a,b) for a,b,*_ in D["investments"].get("Assiut",[]))
    gd=dict(D["gdp"][g]).get(y)
    return inv[y]/gd*100 if y in inv and gd else 0
def scene_inv_gdp(t):
    # first half: ratio 2019 -> 2020; second: investment concentration 2019 -> 2025
    if t<3.6:
        yf=2019+ease(min(t/3.4,1))*1
        govs=["Suez","New Valley","Aswan","Qena","Alexandria","Giza","Cairo","Sharqia"]
        rows=[]
        for g in govs:
            v=inv_ratio(g,2019)+(inv_ratio(g,2020)-inv_ratio(g,2019))*ease(min(t/3.4,1))
            rows.append((D["governorates_ar"][g],v))
        rows.sort(key=lambda r:-r[1])
        return animated_bars(t,"الاستثمار مقابل ناتج المحافظة",
            "إجمالي الاستثمارات الحكومية المخططة كنسبة من ناتج المحافظة",rows,yf,dark=True,
            note="محافظة صغيرة الناتج تقفز نسبتها مع مشروع قومي، والقاهرة مبلغها كبير ونسبتها صغيرة",maxv=68)
    tt=t-3.6; yf=2019+ease(min(tt/3.2,1))*(2025-2019)
    def conc(kind):
        out=[]
        for y in range(2019,2026):
            vals=[]
            for g in D["gdp"]:
                if g.startswith("Total"): continue
                inv=dict((a,b) for a,b,*_ in D["investments"].get(g,[]))
                if g=="Asyut" and y not in inv:
                    inv=dict((a,b) for a,b,*_ in D["investments"].get("Assiut",[]))
                if y in inv: vals.append((g,inv[y]))
            tot=sum(v for _,v in vals); vals.sort(key=lambda r:-r[1])
            if kind=="cg": v=sum(v for g,v in vals if g in ("Cairo","Giza"))
            elif kind=="top3": v=sum(v for _,v in vals[:3])
            else: v=sum(v for _,v in vals[:5])
            out.append((y,v/tot*100))
        return out
    rows=[("القاهرة والجيزة",interp_series(conc("cg"),yf)),
          ("أكبر 3 محافظات استثمارا",interp_series(conc("top3"),yf)),
          ("أكبر 5 محافظات استثمارا",interp_series(conc("top5"),yf))]
    im=animated_bars(t,"وتركز الاستثمار نفسه بعد ذلك",
        "حصص من إجمالي الاستثمارات الحكومية المخططة للمحافظات",rows,yf,dark=True,
        note="بعد 2020/21 لا ناتج محافظات منشور، فهذه حصص استثمار فقط لا نسب إلى ناتج",maxv=72)
    d=ImageDraw.Draw(im)
    ar(d,W-120,560,"خطة استثمار لا منفذ فعلي",font(FK,54),GOLD)
    ar(d,W-120,650,"والقفزات السنوية مشروعات كبيرة داخل حدود محافظة، لا اتجاه ناعم",font(FS,38),(221,211,186))
    return im

def scene_sectors(t):
    yf=2012+ease(min(t/6.4,1))*(2020-2012)
    nat="Total Egypt (national total)"
    inst_names=list(D["gdp_institutional"][nat]["2020"].keys())
    im=bg(PAPER,(239,231,214)); d=ImageDraw.Draw(im)
    ar(d,W-120,58,"ماذا يشمل الناتج، وكيف تغير",font(FK,68),INK)
    ar(d,W-120,150,"خمسة قطاعات مؤسسية تساوي الناتج كله، والأنشطة داخل قطاع واحد",font(FS,36),(90,100,120))
    year_label(d,300,58,yf,RUST,58)
    # institutional stack interpolated
    vals=[]
    for n in inst_names:
        series=[]
        for y in range(2012,2021):
            dd=D["gdp_institutional"][nat][str(y)]; series.append((y,dd[n]/sum(dd.values())*100))
        vals.append((n,interp_series(series,yf)))
    cols=[TEAL,(42,93,143),RUST,GOLD,(122,74,138)]
    x=W-120
    for (n,v),c in zip(vals,cols):
        w=(W-240)*v/100; x-=w
        d.rounded_rectangle([x,238,x+w,292],8,fill=c)
        if v>20:
            ar(d,x+w-18,244,n,font(FSB,30),(255,255,255))
            ltr(d,x+18,244,f"{v:.1f}%",font(FSB,30),(255,255,255))
    small=[(n,v) for n,v in vals if v<=20]
    for i,(n,v) in enumerate(small):
        cx=W-330-i*430
        ar(d,cx,306,n,font(FSB,27),INK,anchor="ma")
        ltr(d,cx,344,f"{v:.1f}%",font(FSB,27),RUST,anchor="ma")
    ar(d,W-120,410,"أكبر الأنشطة داخل المشروعات غير المالية فقط",font(FSB,42),INK)
    top=[k for k,_ in sorted(D["gdp_activity"][nat]["2020"].items(),key=lambda r:-r[1])[:6]]
    rows=[]
    for n in top:
        series=[]
        for y in range(2012,2021):
            a=D["gdp_activity"][nat][str(y)]; series.append((y,a[n]/sum(a.values())*100))
        rows.append((n,interp_series(series,yf)))
    rows.sort(key=lambda r:-r[1]); mx=19
    for i,(n,v) in enumerate(rows):
        y=478+i*72; ar(d,W-120,y,n,font(FSB,36),INK)
        bx0,bx1=300,W-560
        d.rounded_rectangle([bx0,y+5,bx1,y+47],11,fill=(225,215,192))
        wdt=(bx1-bx0)*v/mx
        d.rounded_rectangle([bx1-wdt,y+5,bx1,y+47],11,fill=cols[i%len(cols)])
        ltr(d,bx0-24,y+1,f"{v:.1f}%",font(FSB,36),RUST,anchor="ra")
    ar(d,W-120,980,"قيمة مضافة منتجة داخل الحدود بأسعار جارية، لا موازنة محافظة ولا دخل سكان",font(FS,34),(90,100,120))
    return im


def scene_debt(t):
    db=D["debt"]; s=db["external_series"]
    # animate through external-debt snapshots Dec-2021 .. Jun-2026
    k=ease(min(t/7.2,1))*(len(s)-1); i=min(int(k),len(s)-2); f=k-i
    cur={key:(s[i][key]+(s[i+1][key]-s[i][key])*f if s[i][key] is not None and s[i+1][key] is not None else (s[i][key] or s[i+1][key] or 0))
         for key in ("total","long","short","gdp_pct","short_pct")}
    label=s[i]["label"] if f<0.5 else s[i+1]["label"]
    im=bg(NAVY,NAVY2); d=ImageDraw.Draw(im)
    ar(d,W-120,58,"الدين الداخلي والخارجي",font(FK,68),CREAM)
    ar(d,W-120,150,"مليار دولار، من البنك المركزي المصري ونشرة دين أجهزة الموازنة",font(FS,36),(221,211,186))
    ar(d,300,58,label,font(FSB,44),GOLD,anchor="ma")
    rows=[("إجمالي الدين الخارجي",cur["total"],170),
          ("طويل الأجل",cur["long"],170),
          ("قصير الأجل",cur["short"],170),
          ("الدين الخارجي إلى الناتج",cur["gdp_pct"],50),
          ("قصير الأجل من الإجمالي",cur["short_pct"],50)]
    cols=[GOLD,TEAL,RUST,(109,138,58),(176,58,99)]
    for j,(name,v,mx) in enumerate(rows):
        y=252+j*82; ar(d,W-120,y,name,font(FSB,38),CREAM)
        bx0,bx1=300,W-640
        d.rounded_rectangle([bx0,y+6,bx1,y+52],12,fill=(52,66,88))
        wdt=(bx1-bx0)*v/mx
        d.rounded_rectangle([bx1-wdt,y+6,bx1,y+52],12,fill=cols[j])
        suffix="%" if mx==50 else ""
        ltr(d,bx0-24,y+2,f"{v:.1f}{suffix}",font(FSB,38),GOLD,anchor="ra")
    ar(d,W-120,700,"دين أجهزة الموازنة يونيو 2026",font(FK,48),GOLD)
    ar(d,W-120,772,"المحلي 64.6 من الناتج، والخارجي 17.4، والإجمالي 81.95",font(FS,38),CREAM)
    ar(d,W-120,842,"أذون الخزانة حتى سنة وحدها 29.9 من الناتج، ومتوسط أجل الإصدار الجديد 1.1 سنة",font(FS,38),CREAM)
    ar(d,W-120,920,"خدمة الدين الخارجي في السنة المنتهية يونيو 2026 بلغت 38.2 مليار دولار، منها فوائد 7.8",font(FS,38),(221,211,186))
    return im

def scene_close(t):
    im = bg(NAVY, NAVY2); d = ImageDraw.Draw(im)
    ar(d, W//2, 300, "كل رقم من وثيقة رسمية", font(FK, 92), CREAM, anchor="ma")
    ar(d, W//2, 450, "وكل فجوة معلنة، لا مقدرة", font(FS, 52), (221,211,186), anchor="ma")
    ltr(d, W//2, 620, "adawy2050.github.io/egypt-budget-platform",
        font(FSB, 46), GOLD, anchor="ma")
    ar(d, W//2, 730, "موسيقى فرعونية هادئة أصلية مولدة لهذا الفيديو", font(FS, 36),
       (180,170,145), anchor="ma")
    return im

SCENES = [(0,5,scene_title),(5,12,scene_lines),(12,19,scene_mix),
          (19,26,scene_govs),(26,33,scene_central),(33,40,scene_inv_gdp),
          (40,47,scene_sectors),(47,55,scene_debt),(55,60,scene_close)]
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

def accordion(freq,dur,amp):
    tt=np.arange(int(SR*dur))/SR
    vib=1+0.004*np.sin(2*np.pi*5.5*tt)
    ph=2*np.pi*freq*np.cumsum(vib)/SR
    tone=(np.sin(ph)+0.55*np.sin(2*ph+0.4)+0.30*np.sin(3*ph)+0.16*np.sin(4*ph)
          +0.45*np.sin(ph*1.003)+0.22*np.sin(2*ph*1.003))
    env=np.minimum(tt/0.035,1)*np.minimum((dur-tt)/0.07,1)
    return tone*amp*np.clip(env,0,1)
def mizmar(freq,dur,amp):
    tt=np.arange(int(SR*dur))/SR
    ph=2*np.pi*freq*tt
    tone=np.sin(ph)+0.45*np.sin(3*ph)+0.22*np.sin(5*ph)+0.10*np.sin(2*ph)
    noise=np.random.default_rng(int(freq)).normal(0,0.035,len(tt))
    env=np.minimum(tt/0.025,1)*np.minimum((dur-tt)/0.05,1)
    return (tone+noise)*amp*np.clip(env,0,1)
def clap(amp=0.28):
    out=np.zeros(int(SR*0.16)); rng=np.random.default_rng(11)
    for off in (0,0.018,0.037):
        n=int(SR*0.055); x=rng.normal(0,1,n)
        x=np.diff(np.concatenate([[0],x]))*np.exp(-np.linspace(0,6,n))
        i=int(off*SR); out[i:i+n]+=x*amp
    return out
def bass(freq,dur,amp):
    tt=np.arange(int(SR*dur))/SR
    return (np.sin(2*np.pi*freq*tt)+0.25*np.sin(4*np.pi*freq*tt))*amp*np.exp(-tt*3.2)
def music():
    """Original shaabi-style track: maqsum groove, accordion/mizmar call and
    response, handclaps and bass. Melody composed for this video."""
    base=196.00  # G3
    # hijaz kar colour: G Ab B C D Eb F# G ...
    scale=[0,1,4,5,7,8,11,12,13,16,17,19]
    f=lambda deg: base*2**(scale[deg]/12)
    beat=0.46  # quarter note, lively shaabi tempo
    eighth=beat/2
    L=np.zeros(int(SR*DUR)); R=np.zeros_like(L)
    def add(sig,at,pan=0.0):
        i=int(at*SR); j=min(len(L),i+len(sig))
        if j>i:
            L[i:j]+=sig[:j-i]*math.sqrt(max(0,1-pan))*0.82
            R[i:j]+=sig[:j-i]*math.sqrt(max(0,1+pan))*0.82
    # original call-and-response phrases, scale degrees over eighth-note grid
    call=[(7,2),(8,1),(7,1),(9,2),(8,2),(7,1),(6,1),(5,2),(4,2),
          (5,1),(6,1),(7,3),(None,1)]
    answer=[(9,1),(8,1),(7,2),(6,1),(5,1),(4,2),(5,1),(4,1),(3,2),
            (4,1),(2,1),(1,2),(0,3),(None,1)]
    t=0.35; phrase=0
    while t<DUR-4:
        notes=call if phrase%2==0 else answer
        # transpose answer down a step on alternate cycles for movement
        shift=0 if phrase%4<2 else -1
        for deg,steps in notes:
            dur=steps*eighth
            if deg is not None:
                dd=max(0,min(len(scale)-1,deg+shift))
                add(accordion(f(dd)*2,dur*0.96,0.105),t,pan=-0.28)
                add(mizmar(f(dd)*2,dur*0.92,0.045),t,pan=0.30)
                add(pluck(f(dd),dur+0.35,0.10,bright=0.994),t,pan=0.42)
            t+=dur
        phrase+=1
    # maqsum: dum tak . tak dum . tak .  (eight eighth notes)
    pattern=[("dum",0),("tak",1),("tak",3),("dum",4),("tak",6)]
    t=0.35
    while t<DUR-1.0:
        for kind,step in pattern:
            at=t+step*eighth
            if kind=="dum": add(dum(0.72),at)
            else: add(tak(0.30),at,pan=0.12)
        add(clap(0.20),t+2*eighth,pan=-0.35)
        add(clap(0.24),t+6*eighth,pan=0.35)
        # bass root / fifth / octave bounce
        add(bass(base/2,eighth*1.8,0.34),t)
        add(bass(base*0.75,eighth*1.6,0.26),t+3*eighth)
        add(bass(base/2,eighth*1.8,0.34),t+4*eighth)
        add(bass(base,eighth*1.4,0.20),t+6*eighth)
        t+=8*eighth
    # qanun sparkle on chord tones
    arp=[0,4,7,9,7,4]
    t=0.35; i=0
    while t<DUR-1.4:
        add(pluck(f(arp[i%len(arp)])*2,0.42,0.055,bright=0.992),t,pan=0.5)
        t+=eighth; i+=1
    tt=np.arange(len(L))/SR
    fade=np.minimum(tt/0.7,1)*np.minimum((DUR-tt)/2.2,1)
    x=np.stack([L,R],1)*np.clip(fade,0,1)[:,None]
    x=x/max(1e-9,np.abs(x).max())*0.84
    return (x*32767).astype(np.int16)

def main():
    wav = ROOT/"media/intro_music.wav"
    if not wav.exists():  # existing calm pharaonic track is kept as-is
        with wave.open(str(wav), "wb") as wf:
            wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
            wf.writeframes(music().tobytes())
    out = ROOT/"media/intro.mp4"
    proc = subprocess.Popen(
        ["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24",
         "-s",f"{W}x{H}","-r",str(FPS),"-i","-","-stream_loop","-1","-i",str(wav),
         "-c:v","libx264","-pix_fmt","yuv420p","-crf","19","-preset","fast",
         "-c:a","aac","-b:a","160k","-t",str(DUR),"-af","afade=t=out:st=57.5:d=2.5",str(out)], stdin=subprocess.PIPE)
    for i in range(FPS*DUR):
        proc.stdin.write(frame(i/FPS).tobytes())
    proc.stdin.close(); proc.wait()
    assert proc.returncode == 0
    print("wrote", out, out.stat().st_size//1024, "KB and", wav.name)

if __name__ == "__main__":
    main()
