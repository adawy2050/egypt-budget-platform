#!/usr/bin/env python3
"""Pre-aggregate digitised Egypt budget data into small JSON for the browser.
Source (NOT in git): ~/workspace/goals/goal/files/
Output: data/platform.json  (core series + governorate aggregates only;
the ~1.67M-row master never ships to the browser)."""
import csv, json, collections, pathlib, sys

SRC = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else
                   pathlib.Path.home() / "workspace/goals/goal/files")
OUT = pathlib.Path(__file__).resolve().parent.parent / "data/platform.json"

def fnum(x):
    try: return float(x)
    except (TypeError, ValueError): return None

# --- core fiscal series: keep every status/scope/concept, compact points ---
core = collections.defaultdict(list)   # (status,scope,concept) -> [[year,value],...]
labels = {}
with open(SRC / "core_fiscal_series.csv", newline="", encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        v = fnum(r["value_egp_million"]) if r["unit"] != "percent_gdp" else fnum(r["value"])
        if v is None: continue
        key = f"{r['status']}|{r['sector_scope']}|{r['concept']}"
        core[key].append([int(r["fiscal_year_start"]), round(v, 3)])
        labels[r["concept"]] = {"ar": r["concept_label_ar"], "en": r["concept_label_en"],
                                "unit": "percent_gdp" if r["unit"] == "percent_gdp" else "EGP_million"}
for k in core: core[k].sort()

# --- governorate GDP ---
# Source rows contain THREE layers that must never be summed together:
# 20 activities (sum = non-financial corporations), 5 institutional sectors
# (sum = total governorate GDP), and the total row itself. Earlier build
# summed all layers and roughly doubled GDP; fixed 2026-12-13.
ACTIVITIES = ["الزراعة","استخراج البترول","استخراجات اخرى","تكرير البترول",
 "الصناعات التحويلية","الكهرباء والغاز","المياه","الصرف الصحي","اعادة الدوران",
 "التشييد و البناء","تجارة الجملة و التجزئة","الاتصالات","المعلومات",
 "النقل و التخزين","الفنادق والمطاعم","الملكية العقارية","خدمات الاعمال",
 "التعليم","الصحة","خدمات اخرى"]
INSTITUTIONAL = ["المشروعات غير المالية","المشروعات المالية","الحكومة العامة",
 "الهيئات التي لا تهدف للربح","خدم المنازل"]
gdp_tot = {}; gdp_act = collections.defaultdict(lambda: collections.defaultdict(dict))
gdp_inst = collections.defaultdict(lambda: collections.defaultdict(dict))
gov_ar = {}
with open(SRC / "governorate_gdp.csv", newline="", encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        v = fnum(r["value_egp_million"])
        if v is None or r["status"] != "published": continue
        y = int(r["year"][:4]); g = r["governorate_en"]; gov_ar[g] = r["governorate_ar"]
        a = r["activity_ar"]
        if a == "إجمالي ناتج المحافظة": gdp_tot[(g, y)] = v
        elif a in ACTIVITIES: gdp_act[g][y][a] = round(v, 1)
        elif a in INSTITUTIONAL: gdp_inst[g][y][a] = round(v, 1)
gdp = {g: sorted([y, round(v, 1)] for (gg, y), v in gdp_tot.items() if gg == g)
       for g in sorted({g for g, _ in gdp_tot})}
latest = max(y for _, y in gdp_tot)
gdp_activity_latest = {g: gdp_act[g][latest] for g in gdp if latest in gdp_act[g]}
gdp_activity = {g: {str(y): d for y, d in sorted(ys.items())}
                for g, ys in sorted(gdp_act.items())}
gdp_institutional = {g: {str(y): d for y, d in sorted(ys.items())}
                     for g, ys in sorted(gdp_inst.items())}

# --- governorate investments: totals only (is_total), by status ---
inv = collections.defaultdict(lambda: collections.defaultdict(float))
inv_sector = collections.defaultdict(lambda: collections.defaultdict(dict))
gov_chapters = collections.defaultdict(lambda: collections.defaultdict(dict))
CHAPTERS = {"المصروفات - الباب الثالث: الفوائد": "interest",
 "الباب الثامن: سداد القروض المحلية والأجنبية": "debt_repayment",
 "المصروفات - الباب السادس: شراء الأصول غير المالية (الاستثمارات)": "investment_ch6",
 "المصروفات - الباب الأول: الأجور وتعويضات العاملين": "wages",
 "جملة المصروفات": "total_exp", "جملة الإيرادات": "total_rev"}
with open(SRC / "governorate_investments.csv", newline="", encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        v = fnum(r["value_egp_million"])
        if v is None or not r["governorate_en"]: continue
        try: y = int(r["year"][:4])
        except ValueError: continue
        g = {"Faiyum":"Fayoum","Matrouh":"Matruh","Sharkia":"Sharqia",
             "Monufia":"Menoufia","Kafr El Sheikh":"Kafr ElSheikh"}.get(
             r["governorate_en"], r["governorate_en"])
        # citizen-plan investment by sector (plan allocation, 2019/20-2025/26)
        if r["concept"] == "citizen_plan_sector_detail" and r["sector_ar"]:
            inv_sector[g][y][r["sector_ar"]] = round(v, 1)
            gov_ar.setdefault(g, r["governorate_ar"])
        # MoF budget chapters booked to each governorate (approved budget).
        # Interest/debt repayment here are the small amounts booked to
        # governorate entities, NOT governorate debt stocks; national debt
        # service lives in the core series. Dedupe: prefer the explicit
        # governorate-total programme rows over the summary picture.
        if r["concept"].startswith("mof_budget_governorate_allocation") \
           and r["sector_ar"] in CHAPTERS and g != "All governorates":
            key = CHAPTERS[r["sector_ar"]]
            cur = gov_chapters[g][y].get(key)
            pref = 1 if "إجمالي المحافظة" in r["programme_ar"] else 0
            if cur is None or pref > cur[1]:
                gov_chapters[g][y][key] = [round(v, 3), pref]
            gov_ar.setdefault(g, r["governorate_ar"])
        if r["is_total"] != "true": continue
        inv[g][f"{r['status']}|{y}"] += v
        gov_ar.setdefault(g, r["governorate_ar"])
investments = {g: sorted([int(k.split("|")[1]), round(v, 1), k.split("|")[0]]
                         for k, v in d.items()) for g, d in sorted(inv.items())}
investments_sector = {g: {str(y): d for y, d in sorted(ys.items())}
                      for g, ys in sorted(inv_sector.items())}
gov_budget_chapters = {g: {str(y): {k: v[0] for k, v in d.items()}
                           for y, d in sorted(ys.items())}
                       for g, ys in sorted(gov_chapters.items())}

# --- CAPMAS Sixth Economic Census 2022/2023: gross value added by governorate ---
# DIFFERENT CONCEPT from MPED governorate GDP: establishment-based GVA at
# factor cost (production + subsidies - commodity taxes - intermediates),
# total EGP 4.97tn vs national GDP ~EGP 10.2tn in 2022/23. Never splice onto
# the GDP series; the site shows it as a separate labelled snapshot.
census_va={}
with open(OUT.parent/"census_va_2022_23.csv",newline="",encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        census_va[r["governorate_en"]]={"establishments":int(r["establishments"]),
          "production_egp_million":float(r["production_egp_million"]),
          "gross_value_added_egp_million":float(r["gross_value_added_egp_million"])}
assert len(census_va)==27
assert abs(sum(v["gross_value_added_egp_million"] for v in census_va.values())-4970524.468)<0.01

# --- USD conversion series (in git: data/usd_conversion.csv) ---
# fx: Egypt official exchange rate EGP/US$ period average (WB PA.NUS.FCRF);
# cpi: US CPI 2010=100 (WB FP.CPI.TOTL). Real USD = constant 2024 dollars:
# EGP/fx[year] * CPI[2024]/CPI[year]. Years absent from the source stay
# absent (declared gaps, never interpolated).
BASE_YEAR = 2024
fx, cpi, fx_meta = {}, {}, {}
fx_path = OUT.parent / "usd_conversion.csv"
with open(fx_path, newline="", encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        y = int(r["year"])
        if r["egp_per_usd_period_average"]:
            fx[y] = float(r["egp_per_usd_period_average"])
        if r["us_cpi_2010_100"]:
            cpi[y] = float(r["us_cpi_2010_100"])
        fx_meta = {"fx_source": r["fx_source"], "fx_indicator": r["fx_indicator"],
                   "cpi_source": r["cpi_source"], "cpi_indicator": r["cpi_indicator"],
                   "source_last_updated": r["source_last_updated"],
                   "retrieved": r["retrieved"]}
assert BASE_YEAR in cpi, "base-year US CPI missing"
usd = {"base_year": BASE_YEAR,
       "fx_egp_per_usd": {str(y): fx[y] for y in sorted(fx)},
       "us_cpi": {str(y): cpi[y] for y in sorted(cpi)},
       "fx_years": [min(fx), max(fx)], "cpi_years": [min(cpi), max(cpi)],
       **fx_meta,
       "convention_ar": "سنة البيانات هي سنة بداية السنة المالية؛ التحويل بسعر "
                        "الصرف الرسمي المتوسط لتلك السنة الميلادية، والدولار الحقيقي "
                        "معدل بتضخم مؤشر أسعار المستهلك الأمريكي إلى دولارات 2024 الثابتة."}

data = {
  "meta": {"built_from": str(SRC), "core_series_keys": len(core),
           "note_ar": "الموازنة المعتمدة ≠ الفعلي ≠ الختامي؛ قطاع الموازنة ≠ الحكومة العامة؛ كسر تصنيف 2005/06."},
  "labels": labels, "core": dict(core),
  "governorates_ar": gov_ar, "gdp": gdp, "gdp_latest_year": latest,
  "gdp_activity_latest": gdp_activity_latest, "gdp_activity": gdp_activity,
  "gdp_institutional": gdp_institutional, "investments": investments,
  "investments_sector": investments_sector,
  "gov_budget_chapters": gov_budget_chapters,
  "census_va_2022_23": census_va,
  "usd": usd,
}
OUT.parent.mkdir(exist_ok=True)
OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"wrote {OUT} {OUT.stat().st_size/1024:.0f} KB core_keys={len(core)} "
      f"gdp_govs={len(gdp)} inv_govs={len(investments)}")
