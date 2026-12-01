#!/usr/bin/env python3
"""Group trace-log API calls into transactions separated by >=60s gaps."""
import sys
from datetime import datetime, timedelta

GAP = timedelta(seconds=60)
BAD = {"", "-", "NA", "null"}

def num(s, cast=float):
    """Lenient numeric parse: strips $ and commas, maps sentinels/garbage to 0."""
    s = s.strip()
    if s in BAD:
        return cast(0)
    try:
        return cast(s.lstrip("$").replace(",", ""))
    except ValueError:
        return cast(0)

def parse(line):
    f = line.split()
    if len(f) < 10:
        return None
    try:
        ts = datetime.fromisoformat(f[0])
    except ValueError:
        return None
    return ts, num(f[-6], int), num(f[-5], int), num(f[-2]), num(f[-1])

def report(tx):
    start, end = tx[0][0], tx[-1][0]
    ci = sum(r[3] for r in tx)
    co = sum(r[4] for r in tx)
    print(f"TX  start={start}  end={end}  dur={(end - start).total_seconds():.0f}s  "
          f"calls={len(tx)}  tok_in={sum(r[1] for r in tx)}  tok_out={sum(r[2] for r in tx)}")
    print(f"    cost_in=${ci:.6f}  cost_out=${co:.6f}  total=${ci + co:.6f}\n")

def main(path):
    try:
        with open(path, encoding="utf-8") as fh:
            rows = sorted(filter(None, map(parse, fh)), key=lambda r: r[0])
    except OSError as e:
        print(f"cannot read {path}: {e}", file=sys.stderr)
        return 1
    if not rows:
        print("no valid rows")
        return 0

    tx = [rows[0]]
    for r in rows[1:]:
        if r[0] - tx[-1][0] < GAP:
            tx.append(r)
        else:
            report(tx)
            tx = [r]
    report(tx)
    return 0

if __name__ == "__main__":
    main("trace.log")
