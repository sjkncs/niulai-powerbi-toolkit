"""Install three editable market overviews in the local full PBIP."""
import copy
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "local/完整版"
pages = root / "Market.Report/definition/pages"
model_path = root / "Market.SemanticModel/model.bim"
table_name = "全市场快照"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


model = read(model_path)
table = next(t for t in model["model"]["tables"] if t["name"] == table_name)
for name, aggregate, fmt in [
    ("成交额亿元", "SUM('全市场快照'[成交额])/100000000", "#,0.00"),
    ("平均涨跌幅", "AVERAGE('全市场快照'[当日涨跌幅])", "0.00%"),
    ("上涨家数", "CALCULATE(DISTINCTCOUNT('全市场快照'[代码]),'全市场快照'[当日涨跌幅]>0)", "#,0"),
]:
    measure = {"name": name, "formatString": fmt, "expression":
               "VAR d = MAX('全市场快照'[采集日]) RETURN CALCULATE(" + aggregate + ",'全市场快照'[采集日]=d)"}
    table["measures"] = [m for m in table["measures"] if m["name"] != name] + [measure]
save(model_path, model)

base = pages / "FullMarket"
chart = read(base / "visuals/coverage/visual.json")
details = read(base / "visuals/details/visual.json")
specs = [
    ("MarketingMarket", "竞品营销布局｜市场份额", "donutChart", "成交额亿元", "平均涨跌幅"),
    ("RegionalMarket", "区域销售布局｜板块对比", "clusteredBarChart", "上涨家数", "成交额亿元"),
    ("AdventureMarket", "AdventureWorks 布局｜行情趋势", "areaChart", "成交额亿元", "平均涨跌幅"),
]
for key, title, kind, metric, other in specs:
    dest = pages / key
    page = read(base / "page.json")
    page.update(name=key, displayName=title)
    save(dest / "page.json", page)
    for idx, (typ, category, value, box) in enumerate([
        (kind, "采集日" if kind == "areaChart" else "板块", metric, (20,20,610,290)),
        ("clusteredBarChart", "板块", other, (650,20,610,290)),
        ("lineChart", "采集日", metric, (20,330,610,350)),
    ]):
        viz = copy.deepcopy(chart)
        viz["name"] = f"chart{idx}"
        viz["position"].update(zip(("x","y","width","height"),box))
        v = viz["visual"]
        v["visualType"] = typ
        state = v["query"]["queryState"]
        for role, field_type, prop in [("Category","Column",category),("Y","Measure",value)]:
            proj = state[role]["projections"][0]
            proj["field"][field_type]["Property"] = prop
            proj["queryRef"] = table_name + "." + prop
        v["visualContainerObjects"]["title"][0]["properties"]["text"]["expr"]["Literal"]["Value"] = f"'{category} · {value}'"
        save(dest / "visuals" / viz["name"] / "visual.json", viz)
    tab = copy.deepcopy(details)
    tab["position"].update(x=650,y=330,width=610,height=350)
    save(dest / "visuals/details/visual.json", tab)
order = read(pages / "pages.json")
keys = [s[0] for s in specs]
order["pageOrder"] = keys + [p for p in order["pageOrder"] if p not in keys]
order["activePageName"] = keys[0]
save(pages / "pages.json", order)
print(len(order["pageOrder"]), "pages")
