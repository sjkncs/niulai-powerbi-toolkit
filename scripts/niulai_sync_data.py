import csv
import hashlib
import json
import os
import sys
import time
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

pack = Path.home() / "niulai-da-pack"
store = pack / "live-market"
store.mkdir(exist_ok=True)
archive = store / "daily"
archive.mkdir(exist_ok=True)
history = store / "history"
history.mkdir(exist_ok=True)
sys.path.insert(0, str(pack / "scripts"))
import fetch_niulai_snapshot as api


def write(path, value):
    staged = path.with_suffix(".tmp")
    staged.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    os.replace(staged, path)


def csv_out(path, fields, records):
    staged = path.with_suffix(".tmp")
    with staged.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields)
        writer.writerows(records)
    if not path.exists() or staged.read_bytes() != path.read_bytes():
        os.replace(staged, path)
    else:
        staged.unlink()


def sync(fetch, snapshot_only=False):
    legacy = Path.home() / "Desktop/牛来模板预览"
    initial = json.loads((legacy / "牛来逐证券快照.json").read_text(encoding="utf-8-sig"))
    first = archive / (initial["fetched_at"][:10]+".json")
    if not first.exists():
        write(first,initial)
    for src in (legacy/"周期日线").glob("*.json"):
        if not (history/src.name).exists():
            write(history/src.name,json.loads(src.read_text(encoding="utf-8")))
    if fetch:
        opener = api.build_opener(pack/"data/rpa_out/.niulai_cookies.txt")
        api.bootstrap_session(opener,api.DEFAULT_BASE,api.DEFAULT_SHARECODE)
        def get(route):
            data = api.http_get_json(opener,api.DEFAULT_BASE+route,referer=api.DEFAULT_BASE+"/?sharecode="+api.DEFAULT_SHARECODE,timeout=25)
            if not data.get("ok") or not data.get("rows"):
                raise RuntimeError(route+" returned no records")
            return data
        snapshot = get("/api/market")
        rows = snapshot["rows"]
        codes = {r["c"] for r in rows}
        if len(codes)!=len(rows) or len(rows)<len(initial["rows"])*0.9:
            raise ValueError("Incomplete market response")
        stamp = api.now_shanghai().isoformat()
        write(archive/(stamp[:10]+".json"),{"fetched_at":stamp,"rows":[{k:r.get(k) for k in initial["rows"][0]} for r in rows]})
        errors=[]
        for existing in ([] if snapshot_only else sorted(history.glob("*.json"))):
            try:
                series=get("/api/kline?code="+existing.stem)
                old=json.loads(existing.read_text(encoding="utf-8"))
                # Reconcile older observations if the upstream adjustment basis changed.
                previous={r["date"]:r for r in old["rows"]}
                new=sorted(series["rows"],key=lambda r:r["date"])
                if new[0]["date"] in previous and new[0]["close"] != previous[new[0]["date"]]["close"]:
                    previous={}
                previous.update({r["date"]:r for r in new})
                series["rows"]=[previous[k] for k in sorted(previous)]
                write(existing,series)
            except Exception as exc:
                errors.append((existing.stem,type(exc).__name__))
            time.sleep(0.7)
        if not snapshot_only:
            write(store/"history-status.json",{"updated":stamp,"errors":errors})
    profiles={}
    market=[]
    for path in sorted(archive.glob("*.json")):
        snap=json.loads(path.read_text(encoding="utf-8"))
        for r in snap["rows"]:
            profiles[r["c"]]=r
            market.append([snap["fetched_at"][:10],r["boardZh"],r["c"],r["n"],r.get("price"),r.get("pct")/100 if r.get("pct") is not None else None,r.get("amt")])
    csv_out(store/"全市场快照.csv",["采集日","板块","代码","证券","价格","当日涨跌幅","成交额"],market)
    if snapshot_only:
        return {"market_rows": len(market), "snapshot_time": stamp}
    records=[]
    for path in sorted(history.glob("*.json")):
        profile=profiles[path.stem]
        bars=sorted(json.loads(path.read_text(encoding="utf-8"))["rows"],key=lambda r:r["date"])
        for freq in ["周","月","季度","年"]:
            groups=defaultdict(list)
            for i,r in enumerate(bars):
                day=date.fromisoformat(r["date"])
                if day.year<2026:
                    continue
                key={"周":str(day-timedelta(days=day.weekday())),"月":str(day)[:7],"季度":f"{day.year}Q{(day.month-1)//3+1}","年":str(day.year)}[freq]
                groups[key].append(i)
            for key,indices in groups.items():
                i,j=indices[0],indices[-1]
                prior=bars[i-1]["close"] if i else None
                records.append([profile["boardZh"],profile["n"],path.stem,freq,key,bars[i]["date"],bars[j]["date"],len(indices),bars[j]["close"],bars[j]["close"]/prior-1 if prior else None])
    csv_out(store/"周期行情.csv",["板块","证券","代码","频率","周期","首日","截至","交易天数","期末收盘","区间涨跌幅"],records)
    return {"market_rows": len(market), "period_rows": len(records),
            "last_bar": max(r[6] for r in records)}


if __name__=="__main__":
    import traceback
    try:
        result = sync("--fetch" in sys.argv, snapshot_only="--snapshot-only" in sys.argv)
    except Exception:
        write(store/("intraday-status.json" if "--snapshot-only" in sys.argv else "last-run.json"), {"finished": api.now_shanghai().isoformat(),
                                      "error": traceback.format_exc()})
        raise
    write(store/("intraday-status.json" if "--snapshot-only" in sys.argv else "last-run.json"), {"finished": api.now_shanghai().isoformat(), **result})
