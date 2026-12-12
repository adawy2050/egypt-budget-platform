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

# --- governorate GDP: totals per governorate-year + activity shares latest year ---
gdp_tot = collections.defaultdict(float); gdp_act = collections.defaultdict(dict)
gov_ar = {}
with open(SRC / "governorate_gdp.csv", newline="", encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        v = fnum(r["value_egp_million"])
        if v is None or r["status"] != "published": continue
        y = int(r["year"][:4]); g = r["governorate_en"]; gov_ar[g] = r["governorate_ar"]
        gdp_tot[(g, y)] += v
        gdp_act[(g, y)][r["activity_ar"]] = round(v, 1)
gdp = {g: sorted([y, round(v, 1)] for (gg, y), v in gdp_tot.items() if gg == g)
       for g in sorted({g for g, _ in gdp_tot})}
latest = max(y for _, y in gdp_tot)
gdp_activity_latest = {g: gdp_act[(g, latest)] for g in gdp if (g, latest) in gdp_act}

# --- governorate investments: totals only (is_total), by status ---
inv = collections.defaultdict(lambda: collections.defaultdict(float))
with open(SRC / "governorate_investments.csv", newline="", encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        v = fnum(r["value_egp_million"])
        if v is None or r["is_total"] != "true" or not r["governorate_en"]: continue
        try: y = int(r["year"][:4])
        except ValueError: continue
        inv[r["governorate_en"]][f"{r['status']}|{y}"] += v
        gov_ar.setdefault(r["governorate_en"], r["governorate_ar"])
investments = {g: sorted([int(k.split("|")[1]), round(v, 1), k.split("|")[0]]
                         for k, v in d.items()) for g, d in sorted(inv.items())}

data = {
  "meta": {"built_from": str(SRC), "core_series_keys": len(core),
           "note_ar": "الموازنة المعتمدة ≠ الفعلي ≠ الختامي؛ قطاع الموازنة ≠ الحكومة العامة؛ كسر تصنيف 2005/06."},
  "labels": labels, "core": dict(core),
  "governorates_ar": gov_ar, "gdp": gdp, "gdp_latest_year": latest,
  "gdp_activity_latest": gdp_activity_latest, "investments": investments,
}
OUT.parent.mkdir(exist_ok=True)
OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"wrote {OUT} {OUT.stat().st_size/1024:.0f} KB core_keys={len(core)} "
      f"gdp_govs={len(gdp)} inv_govs={len(investments)}")
