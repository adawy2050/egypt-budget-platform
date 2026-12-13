import json, pathlib
D = json.loads((pathlib.Path(__file__).parent.parent/"data/platform.json").read_text(encoding="utf-8"))
def test_core_headline_series():
    for c in ["TOT_REV","TOT_EXP","CASH_DEFICIT"]:
        assert any(k.endswith("|"+c) and len(v)>20 for k,v in D["core"].items()), c
def test_no_master_in_browser_payload():
    assert len(json.dumps(D)) < 2_000_000
def test_governorates():
    assert len(D["gdp"]) >= 27 and len(D["investments"]) >= 20
    assert all(v>0 for pts in D["gdp"].values() for _,v in pts)
def test_years_sorted_unique():
    for pts in D["core"].values():
        ys=[p[0] for p in pts]; assert ys==sorted(ys)

def test_usd_conversion_series_documented():
    u=D["usd"]; assert u["base_year"]==2024
    assert u["fx_indicator"]=="PA.NUS.FCRF" and u["cpi_indicator"]=="FP.CPI.TOTL"
    assert u["fx_years"]==[1960,2025] and u["cpi_years"]==[1960,2024]
    assert abs(u["fx_egp_per_usd"]["2024"]-45.29926)<1e-6
    assert all(v>0 for v in u["fx_egp_per_usd"].values())
    assert all(v>0 for v in u["us_cpi"].values())
    # gaps declared by absence, never interpolated
    assert "2026" not in u["fx_egp_per_usd"] and "2025" not in u["us_cpi"]
def test_real_usd_formula_same_year_then_cpi():
    u=D["usd"]; egp=1_000_000  # EGP million in 2000
    nominal=egp/u["fx_egp_per_usd"]["2000"]
    real=nominal*u["us_cpi"]["2024"]/u["us_cpi"]["2000"]
    assert real>nominal  # 2000 dollars worth more than 2024 dollars
    # in base year real == nominal
    assert abs(egp/u["fx_egp_per_usd"]["2024"]-
               egp/u["fx_egp_per_usd"]["2024"]*u["us_cpi"]["2024"]/u["us_cpi"]["2024"])<1e-9
def test_ui_currency_toggle_real_default():
    root=pathlib.Path(__file__).parent.parent
    for name in ("index.html","app/index.html"):
        html=(root/name).read_text(encoding="utf-8")
        assert 'data-cur="usd_real" class="on"' in html, name
        assert 'data-cur="usd_nominal"' in html and 'data-cur="egp"' in html, name
        assert "دولار حقيقي" in html and "PA.NUS.FCRF" in html, name
        assert "FP.CPI.TOTL" in html, name

def test_ui_data_rich_sections():
    html=(pathlib.Path(__file__).parent.parent/"index.html").read_text(encoding="utf-8")
    for marker in ("coreChips","mixYear","shareBox","gdpChips","govA","govB",
                   "rankBars","actBars","dlCsv","كسر تصنيف 2005/06"):
        assert marker in html, marker
    # no external CDN / fonts: fully self-contained
    assert "http://" not in html.replace("https://github.com","")
    assert "cdn" not in html.lower()

if __name__=="__main__":
    for n,f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok",n)

def test_gdp_not_double_counted():
    cairo=dict(D["gdp"]["Cairo"])[2020]
    nat=dict(D["gdp"]["Total Egypt (national total)"])[2020]
    assert abs(cairo-1876649.8)<1 and abs(cairo/nat-0.2832)<0.001
    inst=sum(D["gdp_institutional"]["Cairo"]["2020"].values())
    act=sum(D["gdp_activity"]["Cairo"]["2020"].values())
    assert abs(inst-cairo)<2  # institutional sectors sum to total
    assert abs(act-D["gdp_institutional"]["Cairo"]["2020"]["المشروعات غير المالية"])<2
def test_linked_sections_data():
    assert len(D["investments_sector"])>=27
    assert D["gov_budget_chapters"]["Cairo"]["2017"]["interest"]>0
    html=(pathlib.Path(__file__).parent.parent/"index.html").read_text(encoding="utf-8")
    for m in ("invTrendBox","invTopBars","govDebtBars","instStack","actAllBars","28.3%"):
        assert m in html, m
    for bad in ("▶","⏸","٪"):
        assert bad not in html, bad

def test_animated_governorate_circles():
    for name in ("index.html","app/index.html"):
        html=(pathlib.Path(__file__).parent.parent/name).read_text(encoding="utf-8")
        for marker in ("bubbleBox","bubbleMetric","bubblePlay","bubbleRange",
                       "GOV_MAP","renderBubbles","دوائر تتحرك مع السنين",
                       "2012/13–2020/21","2019/20–2025/26"):
            assert marker in html,(name,marker)
    govs=[g for g in D["gdp"] if not g.startswith("Total")]
    assert len(govs)==27
    assert all(len(D["gdp"][g])==9 for g in govs)  # 2012..2020 published GDP
    assert all(any(p[0]==2025 for p in D["investments"][g]) for g in govs)

def test_centralization_analysis_section():
    for name in ("index.html","app/index.html"):
        html=(pathlib.Path(__file__).parent.parent/name).read_text(encoding="utf-8")
        for marker in ("central","centRange","centPlay","lorenzBox","centInvTable",
                       "invConcBox","natSectorYears","المركزية","الاستثمار الحكومي المخطط مقابل ناتج المحافظة",
                       "ماذا يشمل ناتج المحافظة","خطة المواطن حسب القطاعات"):
            assert marker in html,(name,marker)
    nat=dict(D["gdp"]["Total Egypt (national total)"])[2020]
    vals=sorted((dict(v)[2020] for g,v in D["gdp"].items() if not g.startswith("Total")),reverse=True)
    assert abs(sum(vals[:5])/nat-0.582)<0.002
    assert abs(sum(vals[-13:])/nat-0.156)<0.002
    assert abs(dict(D["gdp"]["Total Greater Cairo region"])[2020]/nat-0.451)<0.002


def test_real_governorate_map_and_polish():
    for name in ("index.html","app/index.html"):
        html=(pathlib.Path(__file__).parent.parent/name).read_text(encoding="utf-8")
        assert html.count('"d":"M')==27, name  # 27 real governorate paths
        for marker in ("Natural Earth 1:10m","ملكية عامة","gov-path",
                       "mix-blend-mode:multiply","bubble-leader",
                       "IBM Plex Sans Arabic","--font-head","bubble-layout"):
            assert marker in html,(name,marker)
        assert "موضعها التقريبي" not in html and "خريطة دوائر تقريبية" not in html

def test_investment_values_over_time():
    for name in ("index.html","app/index.html"):
        html=(pathlib.Path(__file__).parent.parent/name).read_text(encoding="utf-8")
        assert "scatterBox" not in html and "حصة المحافظة من الناتج الوطني مقابل" not in html
        for m in ("invTrendBox","invTopBars","قيمة الاستثمار في المحافظات عبر السنين"):
            assert m in html,(name,m)

def test_census_va_separate_concept():
    c=D["census_va_2022_23"]; assert len(c)==27
    tot=sum(v["gross_value_added_egp_million"] for v in c.values())
    assert abs(tot-4970524.468)<0.01
    assert abs(c["Cairo"]["gross_value_added_egp_million"]-1156116.799)<0.01
    # GDP series still ends 2020: census never spliced onto it
    assert max(p[0] for v in D["gdp"].values() for p in v)==2020
    for name in ("index.html","app/index.html"):
        html=(pathlib.Path(__file__).parent.parent/name).read_text(encoding="utf-8")
        for m in ("censusBars","ليست ناتجاً محلياً للمحافظات","جدول 2-23","renderCensus"):
            assert m in html,(name,m)

def test_cbe_debt_section():
    db=D["debt"]; s=db["external_series"]
    assert s[-1]["label"]=="يونيو 2026" and abs(s[-1]["total"]-166.75)<0.01
    assert abs(s[-1]["long"]+s[-1]["short"]-s[-1]["total"])<0.02
    assert abs(sum(v for _,v in db["external_borrower_jun2026"])-166.74)<0.02
    assert db["projected_service"][0]["year"]==2026
    assert abs(db["budget_sector"]["jun2026"]["domestic_gdp_pct"]-64.6)<0.01
    for name in ("index.html","app/index.html"):
        html=(pathlib.Path(__file__).parent.parent/name).read_text(encoding="utf-8")
        for m in ("debtRange","debtPlay","extDebtBox","projServiceBox","instrBars",
                   "البنك المركزي المصري","renderDebt","38.2%"):
            assert m in html,(name,m)
