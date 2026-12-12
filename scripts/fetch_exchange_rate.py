#!/usr/bin/env python3
"""Fetch the series behind the platform's USD conversion options.

Two documented World Bank WDI series, stored with provenance in git:
1. PA.NUS.FCRF  Egypt official exchange rate (EGP per US$, period average).
   WDI source: IMF International Financial Statistics.
2. FP.CPI.TOTL  United States consumer price index (2010 = 100).
   WDI source: IMF International Financial Statistics.

Conversion offered in the platform:
- Nominal USD (same year):  EGP / fx[year]
- Real USD, constant 2024 dollars (primary):
      EGP / fx[year] * CPI_US[2024] / CPI_US[year]
  i.e. converted at that year's official rate, then inflation-adjusted
  with US CPI to 2024 dollars. No rate or index is invented or
  interpolated: years the source does not publish are absent and the
  platform declares them as gaps (e.g. fiscal 2026/27 has no rate yet).

Output: data/usd_conversion.csv
"""
import csv, json, pathlib, time, urllib.request, datetime

BASE_YEAR = 2024
OUT = pathlib.Path(__file__).resolve().parent.parent / "data/usd_conversion.csv"
SERIES = {
    "egp_per_usd": "https://api.worldbank.org/v2/country/EGY/indicator/PA.NUS.FCRF"
                   "?format=json&per_page=200&date=1960:2026",
    "us_cpi": "https://api.worldbank.org/v2/country/USA/indicator/FP.CPI.TOTL"
              "?format=json&per_page=200&date=1960:2026",
}

def fetch(url):
    last = None
    for attempt in range(8):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "egypt-budget-platform"})
            with urllib.request.urlopen(req, timeout=60) as fh:
                meta, rows = json.load(fh)
            return meta, {int(r["date"]): r["value"] for r in rows if r["value"] is not None}
        except Exception as e:  # World Bank API is intermittently 502
            last = e
            time.sleep(4 * (attempt + 1))
    raise last

data, metas = {}, {}
for name, url in SERIES.items():
    metas[name], data[name] = fetch(url)
    print(name, min(data[name]), max(data[name]), len(data[name]),
          "lastupdated", metas[name].get("lastupdated"))

retrieved = datetime.date.today().isoformat()
years = sorted(set(data["egp_per_usd"]) | set(data["us_cpi"]))
with open(OUT, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["year", "egp_per_usd_period_average", "us_cpi_2010_100",
                "fx_source", "fx_indicator", "cpi_source", "cpi_indicator",
                "source_last_updated", "retrieved", "base_year_constant_usd"])
    for y in years:
        w.writerow([y, data["egp_per_usd"].get(y, ""), data["us_cpi"].get(y, ""),
                    "World Bank WDI (IMF IFS)", "PA.NUS.FCRF",
                    "World Bank WDI (IMF IFS)", "FP.CPI.TOTL",
                    metas["egp_per_usd"].get("lastupdated", ""), retrieved, BASE_YEAR])
print(f"wrote {OUT} years {years[0]}-{years[-1]} base_year={BASE_YEAR} "
      f"CPI[{BASE_YEAR}]={data['us_cpi'].get(BASE_YEAR)}")
