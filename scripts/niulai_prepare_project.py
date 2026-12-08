"""Prepare a local editable PBIP from the report archive and its exported model."""
import argparse
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    model = json.loads(args.model.read_text(encoding="utf-8-sig"))
    tables = {table["name"] for table in model["model"]["tables"]}
    if not {"牛来周期行情", "全市场快照"} <= tables:
        raise ValueError("Model must include both live tables")

    with ZipFile(args.report) as source:
        root = "Report/definition/pages/"
        pages = json.loads(source.read(root + "pages.json"))["pageOrder"]
        if len(pages) != 38 or len(set(pages)) != 38 or "FullMarket" not in pages:
            raise ValueError("Expected full 38-page report")
        for page in pages:
            json.loads(source.read(root + page + "/page.json"))
        args.output.mkdir()
        report = args.output / "Market.Report"
        report.mkdir()
        for name in source.namelist():
            path = PurePosixPath(name)
            if len(path.parts) < 2 or path.parts[0] != "Report" or ".." in path.parts:
                continue
            relative = path.parts[1:]
            if relative[0] == "CustomVisuals":
                relative = ("CustomVisuals", *relative[1:])
            elif relative[0] != "definition":
                continue
            if name.endswith("/"):
                continue
            dest = report.joinpath(*relative)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(source.read(name))
    semantic = args.output / "Market.SemanticModel"
    semantic.mkdir()
    (semantic / "model.bim").write_text(json.dumps(model, ensure_ascii=False, indent=2), encoding="utf-8")
    (semantic / "definition.pbism").write_text('{"version":"1.0","settings":{}}', encoding="utf-8")
    (report / "definition.pbir").write_text(
        '{"version":"4.0","datasetReference":{"byPath":{"path":"../Market.SemanticModel"}}}',
        encoding="utf-8",
    )
    (args.output / "牛来行情完整版.pbip").write_text(
        '{"version":"1.0","artifacts":[{"report":{"path":"Market.Report"}}],"settings":{}}',
        encoding="utf-8",
    )
    print(f"{len(pages)} pages, {len(tables)} model tables")


if __name__ == "__main__":
    main()
