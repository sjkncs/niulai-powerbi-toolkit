"""Download editable Microsoft sample reports from a fixed upstream revision."""
import argparse
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen
from zipfile import ZipFile
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor

REVISION = "f05addc98a31804e7a81328cd8bfca8f88a1785f"
UPSTREAM = f"https://raw.githubusercontent.com/microsoft/powerbi-desktop-samples/{REVISION}/"
SAMPLES = {
    name: f"2026 Power BI Samples Revamp/{name}.pbix"
    for name in (
        "Competitive Marketing Analysis", "Corporate Spend", "Employee Hiring and History",
        "Regional Sales Sample", "Revenue Opportunities", "Store Sales",
    )
}
SAMPLES["AdventureWorks Sales"] = "AdventureWorks Sales Sample/AdventureWorks Sales.pbix"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("samples", nargs="*", metavar="SAMPLE")
    args = parser.parse_args()
    names = args.samples or list(SAMPLES)
    if any(name not in SAMPLES for name in names):
        parser.error("Available samples: " + ", ".join(SAMPLES))
    args.folder.mkdir(parents=True, exist_ok=True)
    def download(name):
        path = args.folder / (name + ".pbix")
        if path.exists():
            with ZipFile(path) as report:
                if "DataModel" not in report.namelist() or report.testzip() is not None:
                    raise ValueError(f"Invalid existing PBIX: {path}")
            print(f"Exists: {path}")
            return
        with urlopen(UPSTREAM + quote(SAMPLES[name]), timeout=60) as response:
            data = response.read()
        with ZipFile(BytesIO(data)) as report:
            if "DataModel" not in report.namelist() or report.testzip() is not None:
                raise ValueError(f"Invalid PBIX: {name}")
        with path.open("xb") as output:
            output.write(data)
        print(path)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(download, dict.fromkeys(names)))


if __name__ == "__main__":
    main()
