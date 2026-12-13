#!/usr/bin/env python3
"""Group trace-log API calls into transactions separated by >=60s gaps.

Layout: <ts> <prefix...> endpoint tok_in tok_out {code dur} $cost_in $cost_out [extras...]
The two adjacent $-fields anchor the parse; code/dur may appear in either
order, and 0+ trailing numeric extras are per-call ratios -> averaged.
"""
import re
import sys
from datetime import datetime, timedelta

GAP = timedelta(seconds=60)
BAD = {"", "-", "NA", "null"}
CODE = re.compile(r"^[1-5]\d\d$")
EXTRA_NAMES = ("avg-rin", "avg-rout")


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
    if len(f) < 8:
        return None
    try:
        ts = datetime.fromisoformat(f[0])
    except ValueError:
        return None

    c = next((i for i in range(len(f) - 1)
              if f[i].startswith("$") and f[i + 1].startswith("$")), None)
    if c is None or c < 5:
        return None

    a, b = f[c - 2], f[c - 1]
    code, dur = (a, num(b)) if CODE.match(a) else (b, num(a))

    return (ts, num(f[c - 4], int), num(f[c - 3], int), num(f[c]), num(f[c + 1]),
            f[c - 5], dur, code, [num(x) for x in f[c + 2:]])


def _avg_extras(rows):
    """Trailing numeric fields are per-call ratios -> average, not sum."""
    n = max((len(r[8]) for r in rows), default=0)
    out = []
    for k in range(n):
        vals = [r[8][k] for r in rows if k < len(r[8])]
        out.append(sum(vals) / len(vals) if vals else 0.0)
    return out


def _fmt_extras(ex):
    return "  ".join(
        f"{EXTRA_NAMES[k] if k < len(EXTRA_NAMES) else f'avg-x{k + 1}'}={v:.3f}"
        for k, v in enumerate(ex))


def report(tx):
    start, end = tx[0][0], tx[-1][0]
    ci = sum(r[3] for r in tx)
    co = sum(r[4] for r in tx)
    ti = sum(r[1] for r in tx)
    to = sum(r[2] for r in tx)
    span = (end - start).total_seconds()
    wall = sum(r[6] for r in tx)
    errs = sum(1 for r in tx if not r[7].startswith("2"))
    ex = _avg_extras(tx)

    print(f"TX  start={start}  end={end}  dur={span:.0f}s  "
          f"calls={len(tx)}  tok_in={ti}  tok_out={to}")
    line = f"    cost_in=${ci:.6f}  cost_out=${co:.6f}  total=${ci + co:.6f}"
    if any(ex):
        line += "  " + _fmt_extras(ex)
    print(line)

    w = max(len(r[5]) for r in tx)
    for ts, i, o, cin, cout, ep, d, code, xs in tx:
        print(f"\t{ts.strftime('%H:%M:%S')}  {ep:<{w}}  {i:>7} {o:>7}  "
              f"{d:>7.2f}s  {code:>4}  ${cin + cout:.6f}"
              + "".join(f"  {v:>7.3f}" for v in xs))

    if len(tx) > 1:
        print(f"    api_time={wall:.2f}s ({wall / span * 100:.0f}% of span)" if span
              else f"    api_time={wall:.2f}s")
        s = (f"    avg_call={wall / len(tx):.2f}s  "
             f"max_call={max(r[6] for r in tx):.2f}s  errors={errs}")
        rs = [r[2] / r[1] for r in tx if r[1]]
        if rs:
            s += f"  tok_ratio={to / ti:.2f} (avg/call {sum(rs) / len(rs):.2f})"
        print(s)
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

    flat = [r for t in txs for r in t]
    total = sum(r[3] + r[4] for r in flat)
    ex = _avg_extras(flat)
    line = (f"TOTAL  tx={len(txs)}  calls={len(flat)}  cost=${total:.6f}  "
            f"avg_tx=${total / len(txs):.6f}")
    if any(ex):
        line += "  " + _fmt_extras(ex)
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main("trace.log"))

