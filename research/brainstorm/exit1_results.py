"""EXIT1 trade results printout (user 2026-12-19: "let me just see the trade results").

Reads exit1_rows.parquet from the EXIT1 run (s3 brainstorm/exit1/i-053fe53726a55db03/) and prints the result of every test trade
after costs and funding. NOT a strategy result: every BURST start and every ORDINARY moment was traded both long and short, with
no model and no rule. The numbers show what price did after those moments, net of costs.

Decision rules (fixed before the run):
- Result of a done trade, bp of the $100 notional: net = move - trading cost + funding, with move = side-signed mid-to-mid price
  move (move_usd), trading cost = entry slip + exit slip + fees (cost_usd), funding signed received-positive (funding_usd).
- Only status == "done" rows enter the result columns. Skipped (no entry fill) and stuck (no exit book within 60 s) are counted.
- A trade wins when net > 0.
- "$ at $90" = median net in bp x $90 / 1e4: the median result on one user-sized position ($30 margin at 3x). "% of $30 margin"
  = median net bp x 3 / 100. Costs and funding are proportional to notional, so bp carry over from $100 to $90.
- Funding is never blank in this run (EXIT1 log: blank on 0 trades); a blank one would be dropped from net and counted.

Usage: exit1_results.py run <exit1_rows.parquet> | exit1_results.py selftest
"""
import sys
import numpy as np
import pandas as pd

USD = 100.0
GROUPS, SIDES, HOLDS = ("BURST", "ORDINARY"), ("long", "short"), ("5m", "1h", "6h", "24h")


def net_bp(d):
    return (d.move_usd - d.cost_usd + d.funding_usd) / USD * 1e4


def q(x, p):
    return f"{np.quantile(x, p):.2f}" if len(x) else "nan"


def m(x):
    return f"{np.mean(x):.2f}" if len(x) else "nan"


def table(D):
    out = ["[ER] TABLE group | side | hold | trades | skipped | stuck | done | funding blank | move med/mean | cost med | "
           "funding med | net med/mean | win share | net p10/p90 | net med $ at $90 | net med % of $30 margin (bp of $100 unless noted)"]
    for g in GROUPS:
        for sd in SIDES:
            for hn in HOLDS:
                x = D[(D.group == g) & (D.side == sd) & (D.hold == hn)]
                k = x[x.status == "done"]
                kb = k[k.funding_usd.notna()]
                n = net_bp(kb).to_numpy()
                mv = (k.move_usd / USD * 1e4).to_numpy()
                med = np.median(n) if len(n) else np.nan
                out.append(f"[ER] TABLE {g} | {sd} | {hn} | {len(x):,} | {int((x.status == 'skipped').sum()):,} | "
                           f"{int((x.status == 'stuck').sum()):,} | {len(k):,} | {len(k) - len(kb):,} | {q(mv, .5)}/{m(mv)} | "
                           f"{q((k.cost_usd / USD * 1e4).to_numpy(), .5)} | {q((kb.funding_usd / USD * 1e4).to_numpy(), .5)} | "
                           f"{q(n, .5)}/{m(n)} | {(n > 0).mean() if len(n) else float('nan'):.2f} | {q(n, .1)}/{q(n, .9)} | "
                           f"{med * 90 / 1e4:.3f} | {med * 3 / 100:.2f}")
    return out


def coins(D):
    out = ["[ER] COIN coin | group | side | hold | done | net med | net mean | win share (bp of $100)"]
    for c in sorted(D.coin.unique()):
        for g in GROUPS:
            for sd in SIDES:
                for hn in ("1h", "24h"):
                    k = D[(D.coin == c) & (D.group == g) & (D.side == sd) & (D.hold == hn) & (D.status == "done")]
                    n = net_bp(k[k.funding_usd.notna()]).to_numpy()
                    out.append(f"[ER] COIN {c} | {g} | {sd} | {hn} | {len(n):,} | {q(n, .5)} | {m(n)} | "
                               f"{(n > 0).mean() if len(n) else float('nan'):.2f}")
    return out


def selftest():
    D = pd.DataFrame(dict(coin="A", group="BURST", side="long", hold="1h", status=["done", "done", "skipped", "stuck"],
                          move_usd=[1.0, -0.5, np.nan, np.nan], cost_usd=[0.2, 0.2, np.nan, np.nan],
                          funding_usd=[0.1, -0.1, np.nan, np.nan]))
    assert np.allclose(net_bp(D[D.status == "done"]), [90.0, -80.0])
    row = [r for r in table(D) if "BURST | long | 1h" in r][0].split(" | ")
    assert row[3:7] == ["4", "1", "1", "2"], row
    assert row[7:14] == ["0", "25.00/25.00", "20.00", "0.00", "5.00/5.00", "0.50", "-63.00/73.00"], row   # p10 = -80 + 0.1 x 170
    assert row[14] == "0.045" and row[15] == "0.15", row          # 5 bp x $90 = $0.045; 5 bp x 3 = 0.15 % of margin
    print("[ER] selftest PASS")


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    else:
        D = pd.read_parquet(sys.argv[2])
        print(f"[ER] rows {len(D):,}; done {int((D.status == 'done').sum()):,}; skipped {int((D.status == 'skipped').sum()):,}; "
              f"stuck {int((D.status == 'stuck').sum()):,}", flush=True)
        print("\n".join(table(D)), flush=True)
        print("\n".join(coins(D)), flush=True)
        print("[ER] DONE", flush=True)
