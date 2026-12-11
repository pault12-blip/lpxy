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
    """Fields: ... endpoint[-7] tok_in[-6] tok_out[-5] dur[-4] code[-3] cost_in[-2] cost_out[-1]"""
    f = line.split()
    if len(f) < 10:
        return None
    try:
        ts = datetime.fromisoformat(f[0])
    except ValueError:
        return None
    return (ts, num(f[-6], int), num(f[-5], int), num(f[-2]), num(f[-1]),
            f[-7], num(f[-4]), f[-3])


def report(tx):
    start, end = tx[0][0], tx[-1][0]
    ci = sum(r[3] for r in tx)
    co = sum(r[4] for r in tx)
    ti = sum(r[1] for r in tx)
    to = sum(r[2] for r in tx)
    span = (end - start).total_seconds()
    wall = sum(r[6] for r in tx)
    errs = sum(1 for r in tx if not r[7].startswith("2"))

    print(f"TX  start={start}  end={end}  dur={span:.0f}s  "
          f"calls={len(tx)}  tok_in={ti}  tok_out={to}")
    print(f"    cost_in=${ci:.6f}  cost_out=${co:.6f}  total=${ci + co:.6f}")

    w = max(len(r[5]) for r in tx)
    for ts, i, o, cin, cout, ep, d, code in tx:
        print(f"\t{ts.strftime('%H:%M:%S')}  {ep:<{w}}  {i:>7} {o:>7}  "
              f"{d:>7.2f}s  {code:>4}  ${cin + cout:.6f}")

    if len(tx) > 1:
        print(f"    api_time={wall:.2f}s ({wall / span * 100:.0f}% of span)" if span else
              f"    api_time={wall:.2f}s")
        print(f"    avg_call={wall / len(tx):.2f}s  max_call={max(r[6] for r in tx):.2f}s  "
              f"errors={errs}  tok_ratio={to / ti:.2f}" if ti else
              f"    avg_call={wall / len(tx):.2f}s  errors={errs}")
        if ti + to:
            print(f"    $/call=${(ci + co) / len(tx):.6f}  "
                  f"$/1k_tok=${(ci + co) / (ti + to) * 1000:.6f}")
    print()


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

    txs, tx = [], [rows[0]]
    for r in rows[1:]:
        if r[0] - tx[-1][0] < GAP:
            tx.append(r)
        else:
            txs.append(tx)
            tx = [r]
    txs.append(tx)

    for t in txs:
        report(t)

    calls = sum(len(t) for t in txs)
    total = sum(r[3] + r[4] for t in txs for r in t)
    print(f"TOTAL  tx={len(txs)}  calls={calls}  cost=${total:.6f}  "
          f"avg_tx=${total / len(txs):.6f}")
    return 0


if __name__ == "__main__":
    sys.exit(main("trace.log"))

