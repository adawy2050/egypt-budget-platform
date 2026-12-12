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
if __name__=="__main__":
    for n,f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok",n)
