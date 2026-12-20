#!/usr/bin/env python3
"""Offline public-content observation triage and explicit history tracking."""
import argparse
import datetime as dt
import json
import math
import re
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qs, urlencode

UTC = dt.timezone.utc

def timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        x = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        if x.tzinfo is None:
            if len(value) != 10:
                return None
            x = x.replace(tzinfo=UTC)
        return x.astimezone(UTC)
    except ValueError:
        return None

def positive_number(v):
    try:
        return isinstance(v, (float, int)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0
    except OverflowError:
        return False

def source_id(item):
    value = item.get("source_url") or item.get("source_id")
    if not isinstance(value, str):
        raise ValueError("Each item needs source_url or source_id")
    if value.startswith("screenshot:") and len(value) > 11:
        return value
    u = urlsplit(value)
    if u.scheme.lower() not in ("http", "https") or not u.hostname or u.username or u.password:
        raise ValueError("Expected public URL or screenshot: identifier")
    host = u.hostname.lower().removeprefix("www.")
    path = u.path.rstrip("/")
    if host == "instagram.com":
        m = re.fullmatch(r"/(?:p|reel|reels|tv)/([A-Za-z0-9_-]+)", path)
        if m:
            return f"https://www.instagram.com/p/{m.group(1)}/"
    query = u.query
    if host == "youtube.com" and path == "/watch":
        query = urlencode({"v": parse_qs(query).get("v", [""])[0]})
    elif host in ("vk.com", "t.me", "instagram.com", "youtu.be"):
        query = ""
    return urlunsplit(("https", host, path, query, ""))

def assess(items, seen, now, days):
    result, excluded, run = [], [], set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Observations must be objects")
        sid = source_id(item)
        if sid in seen or sid in run:
            excluded.append({"source_id": sid, "reason": "duplicate"})
            continue
        run.add(sid)
        published = timestamp(item.get("published_at"))
        observed = timestamp(item.get("observed_at"))
        age = (now - published).total_seconds() / 86400 if published else None
        if age is not None and (age < 0 or age > days):
            excluded.append({"source_id": sid, "reason": "outside_window"})
            continue
        metrics = item.get("metrics") or {}
        if not isinstance(metrics, dict):
            raise ValueError("metrics must be an object")
        visible = {k: v for k, v in metrics.items() if positive_number(v)}
        base = item.get("baseline") or {}
        ratio, metric = None, None
        if isinstance(base, dict):
            m, med, count = base.get("metric"), base.get("median"), base.get("sample_size")
            if (isinstance(m, str) and m in visible and positive_number(med) and med > 0
                and type(count) is int and count >= 3 and base.get("comparable") is True
                and published and observed and published <= observed <= now):
                ratio, metric = round(visible[m] / med, 3), m
        result.append({"source_id": sid, "source_url": item.get("source_url"),
                       "platform": item.get("platform"), "author": item.get("author"),
                       "format": item.get("format"), "published_at": item.get("published_at"),
                       "observed_at": item.get("observed_at"), "age_days": round(age, 2) if age is not None else None,
                       "visible_metrics": visible, "relative_metric": metric, "relative_ratio": ratio,
                       "signal": ("above_baseline" if ratio >= 2 else "benchmarked") if ratio is not None else
                                 ("unbenchmarked" if visible else "unknown_metrics")})
    return {"as_of": now.isoformat(), "window_days": days, "candidates": result, "excluded": excluded}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("observations", type=Path)
    p.add_argument("--history", type=Path)
    p.add_argument("--days", type=int, default=7)
    p.add_argument("--as-of")
    p.add_argument("--remember", nargs="+", help="Explicitly record only delivered IDs, not all candidates")
    a = p.parse_args()
    now = timestamp(a.as_of) if a.as_of else dt.datetime.now(UTC)
    if not now or a.days < 1:
        p.error("Invalid --as-of or --days")
    try:
        items = json.loads(a.observations.read_text(encoding="utf-8"))
        if not isinstance(items, list):
            raise ValueError("Expected a JSON array")
        history = json.loads(a.history.read_text(encoding="utf-8")) if a.history and a.history.exists() else []
        if not isinstance(history, list) or not all(isinstance(x, str) for x in history):
            raise ValueError("History must be a JSON string array")
        report = assess(items, set(history), now, a.days)
        if a.remember:
            if not a.history:
                raise ValueError("--remember requires --history")
            requested = {source_id({"source_id": x}) for x in a.remember}
            offered = {x["source_id"] for x in report["candidates"]}
            if not requested <= offered:
                raise ValueError("Only current candidate IDs may be remembered")
            a.history.parent.mkdir(parents=True, exist_ok=True)
            tmp = a.history.with_suffix(a.history.suffix + ".tmp")
            tmp.write_text(json.dumps(sorted(set(history) | requested), indent=2) + "\n", encoding="utf-8")
            tmp.replace(a.history)
            report["remembered"] = sorted(requested)
        print(json.dumps(report, ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError) as err:
        p.error(str(err))
if __name__ == "__main__":
    main()
