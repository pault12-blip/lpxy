#!/usr/bin/env python3
import sys
from datetime import datetime, timedelta

GAP = timedelta(seconds=60)

def num(s):
    try:
        s = s.strip()
        if s in ("", "-", "NA", "null"):
            return 0.0
        return float(s.lstrip("$").replace(",", ""))
    except ValueError:
        return 0.0

def intnum(s):
    try:
        s = s.strip()
        if s in ("", "-", "NA", "null"):
            return 0
        return int(s)
    except ValueError:
        return 0

def parse(line):
    line = line.strip()
    if not line:
        return None
    f = line.split()
    if len(f) < 10:
        return None
    try:
        ts = datetime.fromisoformat(f[0])
    except ValueError:
        return None
    return ts, intnum(f[-6]), intnum(f[-5]), num(f[-2]), num(f[-1])

def report(tx):
    start, end = tx[0][0], tx[-1][0]
    cin = sum(r[3] for r in tx)
    cout = sum(r[4] for r in tx)
    dur = (end - start).total_seconds()
    print(f"TX  start={start}  end={end}  dur={dur:.0f}s  calls={len(tx)}  "
          f"tok_in={sum(r[1] for r in tx)}  tok_out={sum(r[2] for r in tx)}")
    print(f"    cost_in=${cin:.6f}  cost_out=${cout:.6f}  total=${cin+cout:.6f}\n")

def main(path):
    with open(path, encoding="utf-8") as fh:
        rows = [r for r in (parse(l) for l in fh) if r]
    if not rows:
        print("no valid rows")
        return
    rows.sort(key=lambda r: r[0])

    tx = [rows[0]]
    for r in rows[1:]:
        if r[0] - tx[-1][0] < GAP:
            tx.append(r)
        else:
            report(tx)
            tx = [r]
    report(tx)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "trace.log")

