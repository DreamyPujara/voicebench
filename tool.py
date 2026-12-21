#!/usr/bin/env python3
"""Offline analyzer for synthetic voice-agent event timestamps."""
import argparse
import json
import math
import sys
from collections import defaultdict

REQUIRED = ("user_end", "agent_start")


def percentile(values, pct):
    if not values:
        return None
    xs = sorted(values)
    if len(xs) == 1:
        return xs[0]
    rank = (len(xs) - 1) * (pct / 100.0)
    lo = int(rank)
    hi = min(lo + 1, len(xs) - 1)
    frac = rank - lo
    return round(xs[lo] + (xs[hi] - xs[lo]) * frac, 3)


def _turn_key(event):
    return (str(event.get("session", "default")), str(event.get("turn", "0")))


def _coerce_event(i, event, diagnostics):
    if not isinstance(event, dict):
        diagnostics.append({"index": i, "problem": "event is not an object"})
        return None
    typ = event.get("type")
    t = event.get("t_ms")
    if typ is None or t is None:
        diagnostics.append({"index": i, "problem": "missing type or t_ms"})
        return None
    if not isinstance(typ, str) or not typ:
        diagnostics.append({"index": i, "problem": "type must be a non-empty string"})
        return None
    try:
        event = dict(event)
        event["t_ms"] = float(t)
    except (TypeError, ValueError):
        diagnostics.append({"index": i, "problem": "t_ms is not numeric"})
        return None
    if not math.isfinite(event["t_ms"]):
        diagnostics.append({"index": i, "problem": "t_ms must be finite"})
        return None
    return event


def analyze(events):
    """Return latency, interruption, and diagnostic summary for event dicts."""
    if not isinstance(events, list):
        raise TypeError("events must be a list of event objects")

    by_turn = defaultdict(dict)
    by_session = defaultdict(list)
    diagnostics = []

    for i, raw in enumerate(events):
        event = _coerce_event(i, raw, diagnostics)
        if event is None:
            continue
        key = _turn_key(event)
        typ = event["type"]
        if typ in by_turn[key]:
            diagnostics.append({"index": i, "session": key[0], "turn": key[1], "problem": "duplicate event type for turn"})
        by_turn[key][typ] = event["t_ms"]
        by_session[str(event.get("session", "default"))].append(event)

    latencies = []
    missing = []
    for (session, turn), seen in sorted(by_turn.items()):
        absent = [name for name in REQUIRED if name not in seen]
        if absent:
            missing.append({"session": session, "turn": turn, "missing": absent})
            continue
        latency = seen["agent_start"] - seen["user_end"]
        if latency < 0:
            diagnostics.append({"session": session, "turn": turn, "problem": "agent_start before user_end"})
        else:
            latencies.append(latency)

    interruptions = []
    for session, items in by_session.items():
        active_agents = []
        for event in sorted(items, key=lambda e: e["t_ms"]):
            typ = event.get("type")
            t = event["t_ms"]
            if typ == "agent_start":
                active_agents.append({"turn": str(event.get("turn", "0")), "start_ms": t})
            elif typ == "agent_end" and active_agents:
                active_agents.pop(0)["end_ms"] = t
            elif typ == "user_start" and active_agents:
                agent = active_agents[0]
                interruptions.append({
                    "session": session,
                    "agent_turn": agent["turn"],
                    "user_turn": str(event.get("turn", "0")),
                    "at_ms": t,
                    "after_agent_ms": round(t - agent["start_ms"], 3),
                })

    return {
        "turns_with_latency": len(latencies),
        "latency_ms": {
            "p50": percentile(latencies, 50),
            "p90": percentile(latencies, 90),
            "p95": percentile(latencies, 95),
            "max": max(latencies) if latencies else None,
        },
        "interruptions": interruptions,
        "missing_events": missing,
        "diagnostics": diagnostics,
    }


def load_events(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            events = json.load(f)
    except FileNotFoundError as exc:
        raise SystemExit(f"input file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SystemExit(f"input JSON is malformed at line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
    if not isinstance(events, list):
        raise SystemExit("input JSON must be a list of event objects")
    return events


def main(argv=None):
    parser = argparse.ArgumentParser(description="Analyze synthetic voice-agent timestamps")
    parser.add_argument("events_json", help="JSON file containing a list of event objects")
    args = parser.parse_args(argv)
    print(json.dumps(analyze(load_events(args.events_json)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
