"""Collects what every Claude Code session did on one day, as raw material for a DSR.

Usage:
    python collect_sessions.py 2026-10-05            # one day (IST)
    python collect_sessions.py 2026-10-05 --max 1500 # longer assistant summaries

Scans every session transcript under ~/.claude/projects (all projects, not subagents) and
prints, per session that was active that day: the project, the user's own requests (with IST
times), messages exchanged with other sessions, and the assistant's longer replies (its
summaries of what was done). Read-only: it never writes anything.
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys

IST = dt.timedelta(hours=5, minutes=30)
SKIP_PREFIXES = ("<system-reminder", "<task-notification", "<command-", "<local-command", "<browser_instruction")


def ist(ts):
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")) + IST


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(x.get("text", "") for x in content if isinstance(x, dict) and x.get("type") == "text")
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("date", help="YYYY-MM-DD (IST)")
    ap.add_argument("--max", type=int, default=900, help="max characters per assistant summary")
    args = ap.parse_args()
    day = dt.date.fromisoformat(args.date)

    root = os.path.join(os.path.expanduser("~"), ".claude", "projects")
    files = [f for f in glob.glob(os.path.join(root, "*", "*.jsonl")) if os.sep + "subagents" + os.sep not in f]
    # Only transcripts touched on/after the day can contain it.
    start = dt.datetime.combine(day, dt.time()) - IST
    files = [f for f in files if dt.datetime.utcfromtimestamp(os.path.getmtime(f)) >= start]

    for f in sorted(files, key=os.path.getmtime):
        project = os.path.basename(os.path.dirname(f)).replace("C--Users-Coditas-Admin-Desktop-", "")
        requests, peers, summaries = [], [], []
        for line in open(f, encoding="utf-8", errors="ignore"):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            ts = e.get("timestamp")
            if not ts or ist(ts).date() != day:
                continue
            when = ist(ts).strftime("%H:%M")
            txt = text_of(e.get("message", {}).get("content")).strip()
            if not txt:
                continue
            if e.get("type") == "user":
                if "<cross-session-message" in txt:
                    peers.append(f"{when} | {txt[txt.find('>') + 1:].strip()[:400]}")
                elif not txt.startswith(SKIP_PREFIXES):
                    requests.append(f"{when} | {txt.replace(chr(10), ' ')[:300]}")
            elif e.get("type") == "assistant" and len(txt) > 250:
                summaries.append(f"{when} | {txt[:args.max]}")
        if not (requests or peers or summaries):
            continue
        print("=" * 100)
        print(f"PROJECT: {project}   SESSION: {os.path.basename(f)[:8]}")
        if requests:
            print("-- User requests:")
            print("\n".join(requests))
        if peers:
            print("-- Messages from other sessions:")
            print("\n".join(peers))
        if summaries:
            print("-- Assistant summaries (last 4):")
            print("\n\n".join(summaries[-4:]))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
