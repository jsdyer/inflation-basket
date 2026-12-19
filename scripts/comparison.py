"""Build the common all-items window whenever either national series changes."""
from datetime import datetime
from html import escape
import json

import inegi
from search_metadata import add_search_metadata


def shared_series(snapshot, retrieved, inpc, health):
    values = inpc["values"]
    try:
        inegi.validate(values)
    except inegi.Issue as error:
        raise ValueError(error.reason) from None
    if (inpc["indicator"] != inegi.ID or inpc["start"] != min(values)
            or inpc["end"] != max(values)):
        raise ValueError("Unexpected Mexican coverage or series")
    check, = health
    if (check["key"] != inegi.KEY or check["lastSuccessAt"] != inpc["checkedAt"]
            or check["status"] not in {"ok", "missing", "invalid", "upstream", "quota", "rejected"}
            or check["checkedAt"] < check["lastSuccessAt"]
            or (check["status"] == "ok" and check["checkedAt"] != check["lastSuccessAt"])):
        raise ValueError("Unmatched INEGI check and series")
    for stamp in (check["checkedAt"], check["lastSuccessAt"]):
        datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
    canada = snapshot["series"]["Canada"]
    index = snapshot["categories"].index("All-items")
    rows = [[month, canada[month][index], values[month]]
            for month in snapshot["months"] if month in values]
    if len(rows) < 121 or rows[-1][0] != min(snapshot["months"][-1], inpc["end"]):
        raise ValueError("Insufficient common monthly coverage")
    return {"caRetrieved": retrieved, "mxRetrieved": inpc["checkedAt"],
            "caThrough": snapshot["months"][-1], "mxThrough": inpc["end"],
            "check": {"status": check["status"], "checkedAt": check["checkedAt"]}, "rows": rows}


def build_comparison(stage, snapshot, tool):
    data = stage / "data"
    shared = shared_series(snapshot, json.loads((data / "status.json").read_text())["retrieved"],
                           json.loads((data / "inpc.json").read_text()),
                           json.loads((stage / "api-health.json").read_text()))
    target = stage / "mexico"
    (target / "shared.json").write_text(json.dumps(shared, allow_nan=False, separators=(",", ":")) + "\n")
    comparison = {**tool, "title": "Canada and Mexico inflation comparison", "url": tool["url"] + "mexico/",
                  "description": "Compare Canadian CPI and Mexican INPC over the same months since 2002. Chart cumulative price changes and download both monthly series."}
    index = target / "index.html"
    page = index.read_text(encoding="utf-8").replace("{{DESCRIPTION}}", escape(comparison["description"]))
    index.write_text(add_search_metadata(page, comparison), encoding="utf-8")
