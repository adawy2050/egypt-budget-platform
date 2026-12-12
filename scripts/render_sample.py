#!/usr/bin/env python3
"""Render a sample image of the platform in real-USD mode (for chat/docs).
Local PIL render of the same data and conversion the web UI uses."""
import json, math, pathlib
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = json.loads((ROOT / "data/platform.json").read_text(encoding="utf-8"))
OUT = pathlib.Path.home() / "workspace/your_files/platform_samples/egypt_usd_real.png"
W, H = 1400, 940
img = Image.new("RGB", (W, H), (246, 247, 249)); d = ImageDraw.Draw(img)
def F(s, b=False):
    return ImageFont.truetype(
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf" if b else
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf", s)
def rtl(x, y, t, font, fill=(22, 32, 42)):
    d.text((x, y), t, font=font, fill=fill, direction="rtl", language="ar", anchor="ra")

d.rectangle([0, 0, W, 110], fill=(11, 61, 92))
rtl(W-30, 18, "منصة موازنة مصر طويلة المدى", F(34, True), (255, 255, 255))
rtl(W-30, 66, "تحليل تفاعلي للموازنة العامة والمحافظات، بيانات مرقمنة من مصادر رسمية",
    F(20), (220, 235, 245))
d.rounded_rectangle([30, 130, W-30, H-30], 14, fill=(255, 255, 255))
rtl(W-55, 148, "المالية العامة طويلة المدى", F(28, True))
controls = [("الحالة", "موازنة معتمدة"), ("النطاق", "قطاع الموازنة"),
            ("من سنة", "1969"), ("إلى سنة", "2026"),
            ("العملة", "دولار حقيقي، دولارات 2024 الثابتة"), ("المقياس", "لوغاريتمي")]
x = W - 55
for lab, val in controls:
    w = 340 if lab == "العملة" else 160
    rtl(x, 198, lab, F(17), (68, 85, 102))
    d.rounded_rectangle([x-w, 228, x, 272], 8, outline=(150, 170, 185), width=2,
                        fill=(232, 244, 250) if lab == "العملة" else (255, 255, 255))
    rtl(x-12, 237, val, F(17, lab == "العملة"))
    x -= w + 16

HEAD = ["TOT_REV", "TOT_EXP", "CASH_DEFICIT", "OVERALL_DEFICIT", "TAX_REV", "EXP_INTEREST"]
COLS = [(11, 110, 153), (192, 57, 43), (30, 132, 73), (125, 60, 152),
        (183, 149, 11), (97, 106, 107)]
def conv(y, v):
    fx = D["usd"]["fx_egp_per_usd"].get(str(y)); cpi = D["usd"]["us_cpi"].get(str(y))
    return None if not fx or not cpi else v / fx * D["usd"]["us_cpi"]["2024"] / cpi
series = []
for k in HEAD:
    pts = [(p[0], conv(p[0], p[1]))
           for p in D["core"].get(f"approved_budget|budget_sector|{k}", [])]
    pts = [p for p in pts if p[1] and p[1] > 0 and 1969 <= p[0] <= 2026]
    if len(pts) > 1:
        name = D["labels"][k]["ar"].split("(")[0].strip()
        series.append((name, pts))
for row in range(2):
    x = W - 55
    for (name, pts), c in list(zip(series, COLS))[row*3:(row+1)*3]:
        d.rounded_rectangle([x-16, 292+row*34, x, 308+row*34], 3, fill=c)
        rtl(x-24, 288+row*34, f"{name}، {len(pts)} سنة", F(17))
        x -= 440
x0, x1 = 1969, 2024
ys = [math.log10(v) for _, pts in series for _, v in pts]; y0, y1 = min(ys), max(ys)
L, R, T, B = 90, W-190, 375, H-160
for i in range(5):
    yv = y0 + (y1-y0)*i/4; py = B - (yv-y0)/(y1-y0)*(B-T)
    d.line([L, py, R, py], fill=(221, 227, 232), width=1)
    v = 10**yv
    lab = f"{v/1e3:.0f} مليار دولار 2024" if v >= 1e3 else f"{v:.0f} مليون دولار 2024"
    rtl(W-55, py-11, lab, F(16), (102, 119, 136))
for yr in range(1970, 2025, 10):
    px = L + (yr-x0)/(x1-x0)*(R-L)
    d.text((px-18, B+12), str(yr), font=F(16), fill=(102, 119, 136))
for (name, pts), c in zip(series, COLS):
    xy = [(L+(yr-x0)/(x1-x0)*(R-L), B-(math.log10(v)-y0)/(y1-y0)*(B-T))
          for yr, v in pts]
    d.line(xy, fill=c, width=4)
rtl(W-55, H-112, "القيم بمليون دولار حقيقي بدولارات 2024 الثابتة: تحويل بسعر الصرف الرسمي لنفس السنة، البنك الدولي",
    F(18), (85, 85, 85))
rtl(W-55, H-78, "ثم تعديل بتضخم مؤشر أسعار المستهلك الأمريكي إلى 2024. سنوات بلا سعر أو مؤشر محذوفة ومعلنة، لا مقدرة.",
    F(18), (85, 85, 85))
OUT.parent.mkdir(parents=True, exist_ok=True)
img.save(OUT)
print(OUT, [(n, len(p)) for n, p in series])
