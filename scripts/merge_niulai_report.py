"""Keep the full PBIX report and add the live full-market page."""
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

home = Path.home()
desktop = home / "Desktop"
live = home / "niulai-da-pack/live-market"
source = desktop / "05 数据看板/牛来上市公司·年行情修正版.pbix"
target = live / "牛来行情同步.pbix"
pages = "Report/definition/pages/"
metadata = pages + "pages.json"

with ZipFile(source) as src, ZipFile(target, "x", ZIP_DEFLATED) as dst:
    order = json.loads(src.read(metadata))
    original = order["pageOrder"]
    assert len(original) == len(set(original)) == 37
    order["pageOrder"] = ["FullMarket", *original]
    order["activePageName"] = "FullMarket"
    for entry in src.infolist():
        if entry.filename == "SecurityBindings":
            continue
        data = src.read(entry)
        if entry.filename == metadata:
            data = json.dumps(order).encode()
        elif entry.filename == "[Content_Types].xml":
            data = data.replace(b'<Override PartName="/SecurityBindings" ContentType="" />', b"")
        elif entry.filename.endswith("/visual.json") and any(
            part in entry.filename for part in ("/MarketPeriod", "/QuoteDashboard")
        ):
            data = data.decode("utf-8").replace("（截至 2026-12-07）", "").encode("utf-8")
        dst.writestr(entry.filename, data)
    folder = live / "Live.Report/definition/pages/FullMarket"
    for path in folder.rglob("*.json"):
        dst.write(path, pages + "FullMarket/" + path.relative_to(folder).as_posix())

with ZipFile(target) as merged:
    assert merged.testzip() is None
    assert all(pages + name + "/page.json" in merged.namelist() for name in order["pageOrder"])
