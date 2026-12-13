#!/usr/bin/env python3
"""Debt data: CBE external debt + budget-sector domestic/external debt.

Sources (official only):
- Central Bank of Egypt, External Position of the Egyptian Economy,
  July/Dec 2025/2026, Vol. 92: Appendix I Tables 5, 6, 7 and
  Appendix II Tables 1, 2, 10, 11 (stock end-Dec 2021-2025 by type,
  indicators, debtor, creditor, currency, projected service).
- Central Bank of Egypt, Monthly Statistical Bulletin No. 354
  (Sep 2026 label, updated 19 Nov 2026), Tables 33-34: external debt
  end-Jun 2026, ratio to GDP, borrower split, FY2025/26 debt service.
- Ministry of Finance Debt Management Unit, Budget Sector Statistical
  Debt Bulletin, June 2026 (tables sourced "Ministry of Finance and
  Central Bank of Egypt"): budget-sector domestic/external debt,
  instruments as % of GDP, average time to maturity, issuance tenors,
  external budget-sector debt by creditor type and bond coupons.
Domestic budget-sector debt is issued by the MoF; the CBE does not
publish a competing domestic stock series, so that block is labelled
MoF/CBE in the UI and never presented as CBE-only.
"""
import csv, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent

DEBT = {
 "sources": {
  "external": "البنك المركزي المصري، تقرير الوضع الخارجي للاقتصاد المصري، يوليو/ديسمبر 2025/2026، المجلد 92، جداول الملحقين الأول والثاني؛ والنشرة الإحصائية الشهرية رقم 354 (جدولا 33 و34) لأرصدة نهاية يونيو 2026 وخدمة الدين 2025/26",
  "budget": "وزارة المالية، وحدة إدارة الدين، نشرة دين أجهزة الموازنة الإحصائية، يونيو 2026، وجداولها منسوبة لوزارة المالية والبنك المركزي المصري",
 },
 # CBE Table 5 (end-Dec, US$ bn) + Table 6 indicators + Jun-2026 bulletin
 "external_series": [
  {"label":"ديسمبر 2021","total":145.53,"long":132.69,"short":12.84,"gdp_pct":30.5,"short_pct":8.8,"short_nir_pct":31.4,"service_exports_pct":37.3},
  {"label":"ديسمبر 2022","total":162.93,"long":132.68,"short":30.25,"gdp_pct":40.0,"short_pct":18.6,"short_nir_pct":89.0,"service_exports_pct":32.1},
  {"label":"ديسمبر 2023","total":168.03,"long":138.55,"short":29.48,"gdp_pct":42.6,"short_pct":17.5,"short_nir_pct":83.7,"service_exports_pct":42.6},
  {"label":"ديسمبر 2024","total":155.09,"long":124.10,"short":31.00,"gdp_pct":42.5,"short_pct":20.0,"short_nir_pct":65.8,"service_exports_pct":60.0},
  {"label":"يونيو 2025","total":161.23,"long":130.32,"short":30.91,"gdp_pct":44.2,"short_pct":19.2,"short_nir_pct":63.5,"service_exports_pct":53.6},
  {"label":"ديسمبر 2025","total":163.91,"long":129.49,"short":34.42,"gdp_pct":40.3,"short_pct":21.0,"short_nir_pct":66.9,"service_exports_pct":43.7},
  {"label":"مارس 2026","total":164.78,"long":134.25,"short":30.53,"gdp_pct":38.9,"short_pct":18.5,"short_nir_pct":None,"service_exports_pct":48.1},
  {"label":"يونيو 2026","total":166.75,"long":137.41,"short":29.33,"gdp_pct":38.2,"short_pct":17.6,"short_nir_pct":53.3,"service_exports_pct":None},
 ],
 "residual_maturity": [  # short-term by residual maturity (due within 1y)
  {"label":"يونيو 2025","usd_bn":54.5,"pct_total":33.8,"pct_nir":112.0},
  {"label":"ديسمبر 2025","usd_bn":63.8,"pct_total":38.9,"pct_nir":123.9},
  {"label":"مارس 2026","usd_bn":55.8,"pct_total":33.9,"pct_nir":105.7},
 ],
 "external_types_dec2025": [  # CBE Table 5, US$ bn
  ["مؤسسات دولية (متعددة الأطراف)",43.17],["سندات وصكوك مطروحة بالخارج",28.80],
  ["قروض ثنائية أخرى (نادي باريس وغيره)",20.26],["ائتمان مشترين وموردين",18.88],
  ["ودائع عربية طويلة الأجل بالمركزي",9.30],["اتفاقيات إعادة شراء (ريبو)",6.51],
  ["قطاع خاص غير مضمون",2.27],["دين معاد جدولته",0.30],
  ["قصير الأجل: عملة وودائع",16.61],["قصير الأجل: قروض وائتمان تجاري",17.81],
 ],
 "external_borrower_jun2026": [  # CBE bulletin 354, US$ bn
  ["الحكومة (طويل الأجل كله)",82.71],["البنك المركزي",36.85],
  ["البنوك",23.79],["قطاعات أخرى",23.39],
 ],
 "external_currency_dec2025": [  # CBE Appendix II Table 10, US$ bn
  ["دولار أمريكي",113.69],["يورو",20.17],["حقوق سحب خاصة",13.08],
  ["يوان صيني",5.91],["دينار كويتي",3.63],["ين ياباني",3.53],["عملات أخرى",3.90],
 ],
 "external_creditors_dec2025": [  # CBE text + Appendix II Table 2, US$ bn
  ["مؤسسات دولية",45.5],["دول عربية (السعودية والإمارات والكويت أساساً)",38.9],
  ["سندات وصكوك",28.8],["نادي باريس (روسيا وأمريكا واليابان وفرنسا وألمانيا وبريطانيا)",21.4],
  ["الصين",9.9],
 ],
 "external_service_fy": [  # CBE bulletin 354, US$ bn, year to June
  {"label":"2024/25","principal":30.3,"interest":8.5,"total":38.7},
  {"label":"2025/26","principal":30.4,"interest":7.8,"total":38.2},
 ],
 # CBE Appendix II Table 11: projected MLT public & publicly guaranteed
 # service as of 1 Jan 2026, annual sums of half-years, US$ bn
 "projected_service": [
  {"year":2026,"principal":28.76,"interest":5.87},{"year":2027,"principal":14.94,"interest":4.67},
  {"year":2028,"principal":11.14,"interest":3.79},{"year":2029,"principal":6.93,"interest":3.33},
  {"year":2030,"principal":6.63,"interest":3.03},{"year":2031,"principal":6.25,"interest":2.73},
  {"year":2032,"principal":6.71,"interest":2.38},{"year":2033,"principal":4.97,"interest":2.07},
  {"year":2034,"principal":3.00,"interest":1.85},{"year":2035,"principal":2.51,"interest":1.75},
 ],
 # MoF/CBE debt bulletin June 2026: budget-sector debt
 "budget_sector": {
  "jun2025": {"total_egp_bn":14964.3,"domestic_egp_bn":11072.3,"external_usd_bn":78.6,
              "total_gdp_pct":82.5,"domestic_gdp_pct":61.1,"external_gdp_pct":21.5},
  "jun2026": {"total_egp_bn":17633.9,"domestic_egp_bn":13890.4,"external_usd_bn":76.148,
              "external_egp_bn":3743.5,"total_gdp_pct":81.95,"domestic_gdp_pct":64.6,
              "external_gdp_pct":17.4,"domestic_share_pct":78.8,"external_share_pct":21.2},
  "instruments_gdp_pct": [  # [name, Jun-25, Jun-26]
   ["أذون خزانة بالجنيه (حتى سنة)",24.2,29.9],["سندات خزانة بالجنيه (سنتان فأكثر)",23.6,23.8],
   ["أذون بالعملة الأجنبية مصدرة محلياً",3.7,3.0],["أذون وسندات وزارة المالية الأخرى",4.1,3.3],
   ["يوروبوند بحوزة مقيمين",1.3,1.3],["سحب على المكشوف لدى المركزي",0.7,0.8],
   ["بنود محلية أخرى",3.3,2.5],
   ["خارجي: قروض مؤسسات دولية",10.8,8.9],["خارجي: سندات دولية",7.8,6.3],
   ["خارجي: قروض ثنائية",2.7,2.2],["خارجي: نادي باريس",0.1,0.03],
  ],
  "external_by_creditor_jun2026": [  # US$ bn, MoF/CBE bulletin
   ["مؤسسات دولية",38.918],["سندات دولية",27.597],["قروض ثنائية",9.632],["نادي باريس",0.144],
  ],
  "atm_new_domestic_years": [  # average time to maturity of new issuance
   {"label":"يوليو–سبتمبر 2025","years":0.84},{"label":"أبريل–يونيو 2026","years":1.1},
   {"label":"يوليو–سبتمبر 2026","years":1.1},
  ],
  "issuance_q4_fy2526": [  # accepted primary issuance shares, Apr-Jun 2026
   ["أذون 91 يوماً",22.22],["أذون 182 يوماً",32.31],["أذون 273 يوماً",22.34],
   ["أذون 364 يوماً",12.41],["سندات سنتان",0.15],["سندات 3 سنوات ثابتة",6.41],
   ["صكوك 3 سنوات",0.12],["سندات 3 سنوات متغيرة",0.11],["سندات 5 سنوات ثابتة",0.31],
   ["سندات 10 سنوات متغيرة",3.63],
  ],
  "eurobond_avg_coupon_pct": {"mar2026":7.26,"jun2026":7.34},
  "new_external_issues_2026": [
   ["سند اجتماعي 8 سنوات، مايو 2026، مليار دولار","7.625%"],
   ["ساموراي 5 سنوات، يونيو 2026، 56 مليار ين","2.96%"],
   ["ساموراي 10 سنوات، يونيو 2026، 24 مليار ين","3.76%"],
  ],
 },
}

def main():
    p = ROOT / "data/platform.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["debt"] = DEBT
    p.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    with open(ROOT / "data/debt_cbe.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["series", "label", "value", "unit", "source"])
        for r in DEBT["external_series"]:
            for k in ("total", "long", "short"):
                w.writerow([f"external_debt_{k}", r["label"], r[k], "USD bn", "CBE"])
            w.writerow(["external_debt_gdp_pct", r["label"], r["gdp_pct"], "% GDP", "CBE"])
        for r in DEBT["projected_service"]:
            w.writerow(["projected_service_principal", r["year"], r["principal"], "USD bn", "CBE T11"])
            w.writerow(["projected_service_interest", r["year"], r["interest"], "USD bn", "CBE T11"])
    print("debt merged into platform.json; csv written")

if __name__ == "__main__":
    main()
