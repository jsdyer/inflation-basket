"""Fetch INEGI's national monthly all-items index in Actions. Never log a request."""
from datetime import datetime, timezone
from http.client import HTTPException
import json
import math
import os
from pathlib import Path
import re
import time
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import build_opener, HTTPRedirectHandler, Request

WEB = Path(__file__).resolve().parents[1] / "web"
KEY = "INEGI_API_TOKEN"
ID = "910392"
START = "2002-01"
# Monthly levels in the official INPC release of 9 December 2026.
# A rebase or revision calls for a manual review before replacing any data.
ANCHORS = {"2026-09": 146.075, "2026-10": 147.026, "2026-11": 148.176}
LIMIT = 2_000_000


class Issue(Exception):
    def __init__(self, status, reason):
        self.status, self.reason = status, reason


def require(condition, reason):
    if not condition:
        raise Issue("invalid", reason)


class NoRedirects(HTTPRedirectHandler):
    # This provider places the credential in the request path.
    def redirect_request(self, *args):
        raise Issue("upstream", "Unexpected redirect blocked")


def credential(raw):
    # Accept ordinary copy/paste wrappers. Never extract a credential from
    # arbitrary prose, a URL or multiple independent values.
    token = re.sub(r"^(?:INEGI_API_TOKEN|API[ _-]?KEY|(?:API )?TOKEN|BEARER)\s*[:=]?\s+",
                   "", raw.strip(), count=1, flags=re.I).strip()
    if len(token) > 1 and token[0] in "\"'" and token[0] == token[-1]:
        token = token[1:-1].strip()
    if any(c.isspace() for c in token):
        compact = "".join(token.split())
        if re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", compact, re.I):
            token = compact
        else:
            raise Issue("invalid", "Use one raw Banco de Indicadores API token")
    return token


def fetch(token):
    if not token:
        raise Issue("missing", "Set the repository secret")
    base = "https://www.inegi.org.mx/app/api/indicadores/desarrolladores/jsonxml/INDICATOR/"
    request = Request(base + ID + "/es/00/false/BIE-BISE/2.0/" + quote(token, safe="") + "?type=json",
                      headers={"Accept": "application/json", "User-Agent": "CoolCode Inflation Basket (https://coolcode.ca/inflation-basket/)"})
    client = build_opener(NoRedirects())
    for delay in (0, 5, 15):
        if delay:
            time.sleep(delay)
        try:
            with client.open(request, timeout=30) as response:
                require(response.status == 200, "Unexpected HTTP response")
                raw = response.read(LIMIT + 1)
            require(len(raw) <= LIMIT, "Oversize response")
            body = raw.decode("utf-8-sig", errors="replace")
            if '"OBSERVATIONS"' not in body and re.search(r"\b(token|credencial|unauthorized|autorizado)\b", body, re.I):
                raise Issue("rejected", "Provider reported a credential error")
            require(token not in body, "Reflected credential")
            try:
                return json.loads(body)
            except ValueError:
                raise Issue("invalid", "Expected JSON") from None
        except HTTPError as error:
            if error.code in (401, 403):
                raise Issue("rejected", "Provider refused access") from None
            if error.code == 429:
                raise Issue("quota", "Provider rate limit") from None
            if error.code < 500:
                raise Issue("invalid", "Provider refused request format") from None
        except (OSError, HTTPException):
            pass
    raise Issue("upstream", "Could not reach INEGI after retries")


def month_number(month):
    return int(month[:4]) * 12 + int(month[5:])


def validate(values):
    require(isinstance(values, dict) and bool(values), "Empty series")
    months = sorted(values)
    require(months[0] == START, "Missing January 2002 baseline")
    for i, month in enumerate(months):
        require(re.fullmatch(r"\d{4}-(0[1-9]|1[012])", month), "Expected calendar months")
        require(month_number(month) == month_number(START) + i, "Gap in monthly series")
        v = values[month]
        require(type(v) in (int, float) and math.isfinite(v) and v > 0, "Invalid index level")
    for month, anchor in ANCHORS.items():
        require(abs(values.get(month, 0) - anchor) < 0.0005, "Mismatch against INEGI's 2026 bulletin")


def edition(payload, at, previous):
    require(isinstance(payload, dict) and isinstance(payload.get("Series"), list)
            and len(payload["Series"]) == 1, "Expected a single series")
    series = payload["Series"][0]
    require(str(series.get("INDICADOR")) == ID, "Unexpected INPC identifier")
    values = {}
    for row in series["OBSERVATIONS"]:
        period = str(row["TIME_PERIOD"]).replace("/", "-")
        require(re.fullmatch(r"\d{4}-(?:0[1-9]|1[012])", period), "Expected monthly dates")
        if period < START:
            continue
        require(period not in values, "Duplicate month")
        require(period < at[:7], "Unexpected current or future month")
        require(type(row["OBS_VALUE"]) in (str, float, int), "Missing observation")
        values[period] = float(row["OBS_VALUE"])
    validate(values)
    end = max(values)
    require(end >= previous.get("end", ""), "Series moved backwards")
    require(month_number(at[:7]) - month_number(end) <= 2, "Series lags more than two months")
    return {"indicator": ID, "start": START, "end": end, "checkedAt": at,
            "values": dict(sorted(values.items()))}


def save(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def refresh(web=WEB, now=None):
    at = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    target = web / "data/inpc.json"
    previous = json.loads(target.read_text()) if target.exists() else {}
    try:
        current = edition(fetch(credential(os.environ.get(KEY, ""))), at, previous)
        save(target, current)
        status, reason = "ok", "Validated monthly levels against the INPC bulletin"
    except Issue as problem:
        status, reason = problem.status, problem.reason
    except Exception:
        # Exceptions from urllib and JSON parsing can contain the request or response.
        status, reason = "invalid", "Unexpected response or collector error"
    save(web / "api-health.json", [{"key": KEY, "status": status, "checkedAt": at,
                                    "lastSuccessAt": at if status == "ok" else previous.get("checkedAt")}])
    print(f"INEGI {status}. {reason}.")


if __name__ == "__main__":
    refresh()
