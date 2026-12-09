"""CORNER example (planner, user asked 2026-12-08): ONE real FTT-MAVIA event shown in dollars, for explanation. Not a view; no statistics.

PICK (rule, no hand choice)  among FTT-MAVIA events (either stored order) with split == train and label_gap == 0, the event whose abs_z is closest to 2.0; tie -> earliest entry_time.
        Taken from events_summary.parquet of the PAIR unit, search side, v2 (s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet), local copy argv[1].
GEOMETRY  alpha, beta, mu, sigma, z from the v2 search pair events.parquet (s3://.../master/versions/v2/pair/events.parquet), local copy argv[2]. The row is the summary's event_id (both files hold
        rows by position, event_id renumbered 0..N-1); asserted: events.event_id == the position, and ticker_a, ticker_b, entry_time and |z| equal the summary's.
MIDS    the FILL1 day tables (coin, minute = epoch minutes, mid in dollars, src 1 ctxs / 2 G8 / 3 synthetic): s3://.../laptop/research/model/logs/fill1/mids/{YYYYMMDD}.parquet, local directory argv[3] holding
        the days needed (the script names the days; a missing day stops it). The mid STAMPED at minute S is the 1-minute close labelled S - 1 (rebuild1_rules.md section 3 stamp rule).
        Entry mids = the mids stamped t0 = entry_time + 30 min (the close of the trigger bar). The path mid at label minute m (0..600) = the mid stamped t0 + m. No fill (the label rule); a missing stamp stops the script.
PATH    as master_labels.paths_for: P[m] = (ln mid_A - beta ln mid_B - alpha - mu) / sigma; z0 = P[0]; move[m] = -(P[m] - z) x sign(z); reached at the first m in 1..600 with move >= |z|
        (equivalently sign(z) x P[m] <= 0); this m must equal minutes_to_mu of the summary (asserted), and P[0] must equal the stored z to 1e-9 (asserted).
TRADE   a $300 WHOLE trade (user decision: $300 is both legs). Leg convention of the HL-TARGET2 y_taker label (research/model/s2_target_rules.md section 4; code research/model/diagnostics/s2_target_build.py
        geometry()): wa = 1 / (1 + |beta|), wb = 1 - wa; dir_a = -1 if z >= 0 else +1; dir_b = (+1 if z >= 0 else -1) x (+1 if beta >= 0 else -1); dir +1 = long. Leg dollars = 300 x wa and 300 x wb.
EXIT    the reach minute m* = minutes_to_mu (if reached; both mids stamped t0 + m*), else minute 600 (mids stamped t0 + 600). Leg return r = mid_exit / mid_entry - 1; leg P&L = leg dollars x dir x r.
        Gross P&L per leg and total, in dollars.
FEES    taker 4.5 bp per fill (s2_target_rules.md section 5) on the four fills: entry at each leg's entry dollars, exit at each leg's exit value = leg dollars x (1 + r). HALF-SPREAD COSTS ARE NOT INCLUDED; neither is funding.
ADD-ON (planner, user asked 2026-12-08, same event, no new S3 read): the 4 hours BEFORE the entry stamp. Stamps S = t0 - 240, t0 - 210, ... t0 (nine stamps; t0 = 04:00 UTC, so 00:00, 00:30, ... 04:00 on 2025-08-10), from the
        same day file 20250810 (asserted: t0 - 240 min falls on the same UTC day). For each stamp: both mids (the mid stamped S, as above); each coin's % change from the first stamp, mid_S / mid_first - 1; the spread
        ln A - beta ln B - alpha with the event's FROZEN alpha and beta, in % (x100) and as z = (spread - mu) / sigma with the frozen mu and sigma. Then each coin's % change over the full 4 h (last stamp vs first stamp).
        Asserted: all nine stamps exist for both coins; the last stamp's mids equal the entry mids and its z equals the stored z to 1e-9. Descriptive only; no rule, no selection.
Every number is printed by this script from the three inputs. vault_loader is not imported (asserted); no path may contain "v2_vault".
"""
import hashlib
import os
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

S3_SUM = "s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet"
S3_EV = "s3://pair-trading-hl-289869684922/master/versions/v2/pair/events.parquet"
S3_MID = "s3://pair-trading-hl-289869684922/laptop/research/model/logs/fill1/mids/{day}.parquet"
NOTIONAL = 300.0
FEE_BP = 4.5
SRC = {1: "ctxs (real)", 2: "G8 (real)", 3: "synthetic"}


def log(s=""):
    print(s, flush=True)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


def main():
    p_sum, p_ev, d_mid = (os.path.abspath(a) for a in sys.argv[1:4])
    for p in (p_sum, p_ev, d_mid):
        assert "v2_vault" not in p, "vault path"
    me = os.path.abspath(__file__)
    log(f"[EXAMPLE] script {os.path.basename(me)} sha256 {sha(me)}")
    log(f"[EXAMPLE] summary {S3_SUM}  local sha256 {sha(p_sum)}")
    log(f"[EXAMPLE] geometry {S3_EV}  local size {os.path.getsize(p_ev):,} bytes sha256 {sha(p_ev)}")

    # ---- pick
    s = pd.read_parquet(p_sum, columns=["event_id", "build_event_id", "ticker_a", "ticker_b", "entry_time", "abs_z", "split", "label_gap", "reach_10h", "minutes_to_mu"])
    assert (s.event_id.to_numpy() == np.arange(len(s))).all()
    pair = ((s.ticker_a == "FTT") & (s.ticker_b == "MAVIA")) | ((s.ticker_a == "MAVIA") & (s.ticker_b == "FTT"))
    c = s[pair & (s.split == "train") & (s.label_gap == 0)].copy()
    c["dist"] = (c.abs_z - 2.0).abs()
    c = c.sort_values(["dist", "entry_time"])
    log("")
    log(f"[EXAMPLE] FTT-MAVIA events (either order): {int(pair.sum()):,}; train with label_gap == 0: {len(c):,}")
    log("[EXAMPLE] rule: the event whose abs_z is closest to 2.0, tie -> earliest entry_time. The three closest:")
    for r in c.head(3).itertuples():
        log(f"           event_id {r.event_id}  entry_time {r.entry_time}  abs_z {r.abs_z:.6f}  distance from 2.0 {r.dist:.6f}")
    e = c.iloc[0]
    pos = int(e.event_id)
    ties = int((c.dist == e.dist).sum())
    assert ties == 1, "tie on distance; the rule picks the earliest, check"

    # ---- geometry
    g = pq.read_table(p_ev, columns=["event_id", "ticker_a", "ticker_b", "entry_time", "z", "beta", "alpha", "mu", "sigma"]).slice(pos, 1).to_pandas().iloc[0]
    assert int(g.event_id) == pos and g.ticker_a == e.ticker_a and g.ticker_b == e.ticker_b and pd.Timestamp(g.entry_time) == pd.Timestamp(e.entry_time), "events.parquet row differs from the summary"
    assert abs(abs(g.z) - e.abs_z) < 1e-9, "|z| differs between events.parquet and the summary"
    A, B = e.ticker_a, e.ticker_b
    beta, alpha, mu, sig, zst = float(g.beta), float(g.alpha), float(g.mu), float(g.sigma), float(g.z)
    entry = pd.Timestamp(e.entry_time)
    t0 = entry + pd.Timedelta(minutes=30)
    t0m = int(np.datetime64(t0, "m").astype(np.int64))

    # ---- mids
    days = sorted({(t0 + pd.Timedelta(minutes=m)).strftime("%Y%m%d") for m in (0, 600)})
    frames = []
    for dday in days:
        pth = os.path.join(d_mid, f"{dday}.parquet")
        assert os.path.exists(pth), f"missing mid day file {dday}.parquet (S3 key {S3_MID.format(day=dday)})"
        log(f"[EXAMPLE] mid day file {dday}.parquet: {S3_MID.format(day=dday)}  size {os.path.getsize(pth):,} bytes sha256 {sha(pth)}")
        frames.append(pd.read_parquet(pth))
    allm = pd.concat(frames)
    mids = allm[allm.coin.isin([A, B]) & (allm.minute >= t0m) & (allm.minute <= t0m + 600)]
    ma = mids[mids.coin == A].set_index("minute")
    mb = mids[mids.coin == B].set_index("minute")
    assert ma.index.is_unique and mb.index.is_unique
    rng = np.arange(t0m, t0m + 601)
    assert ma.index.isin(rng).all() and mb.index.isin(rng).all()
    miss_a, miss_b = int((~np.isin(rng, ma.index)).sum()), int((~np.isin(rng, mb.index)).sum())
    assert miss_a == 0 and miss_b == 0, f"missing mid stamps on the 601-minute path: {A} {miss_a}, {B} {miss_b}"
    la = np.log(ma.loc[rng, "mid"].to_numpy(float))
    lb = np.log(mb.loc[rng, "mid"].to_numpy(float))
    P = (la - beta * lb - alpha - mu) / sig
    sgn = 1.0 if zst >= 0 else -1.0
    assert abs(P[0] - zst) < 1e-9, f"P[0] {P[0]!r} differs from the stored z {zst!r}"
    move = -(P - zst) * sgn
    hit = np.flatnonzero(move[1:601] >= abs(zst) - 0.0) + 1
    m_star = int(hit[0]) if len(hit) else None
    if e.reach_10h == 1.0:
        assert m_star is not None and m_star == int(e.minutes_to_mu), f"recomputed reach minute {m_star} differs from minutes_to_mu {e.minutes_to_mu}"
    else:
        assert m_star is None, "path reaches mu but the summary says it did not"

    log("")
    log("[EXAMPLE] THE EVENT")
    log(f"  event_id {pos} (build_event_id {int(e.build_event_id)}); coin A = {A}, coin B = {B} (stored order; spread = ln A - beta ln B - alpha)")
    log(f"  entry_time (bar label T) {entry}; entry stamp t0 = T + 30 min = {t0} UTC")
    log(f"  abs_z {e.abs_z:.6f}  (stored z {zst:+.6f}, so the spread is {'ABOVE' if zst > 0 else 'BELOW'} its mean)")
    log(f"  reach_10h {int(e.reach_10h)}  minutes_to_mu {'none' if np.isnan(e.minutes_to_mu) else int(e.minutes_to_mu)}")

    ea, eb = float(ma.loc[t0m, "mid"]), float(mb.loc[t0m, "mid"])
    spread = la[0] - beta * lb[0] - alpha
    log("")
    log("[EXAMPLE] ENTRY MIDS (dollars, stamped t0)")
    log(f"  {A}: ${ea:.6f}  (ln {la[0]:.6f}; source {SRC[int(ma.loc[t0m, 'src'])]})")
    log(f"  {B}: ${eb:.6f}  (ln {lb[0]:.6f}; source {SRC[int(mb.loc[t0m, 'src'])]})")
    log("")
    log("[EXAMPLE] GEOMETRY (frozen at entry; log units, and x100 as %, since a log change of 0.01 is about 1%)")
    log(f"  alpha  {alpha:+.6f}  = {alpha * 100:+.4f} %")
    log(f"  beta   {beta:+.6f}  (hedge ratio, no unit)")
    log(f"  mu     {mu:+.6f}  = {mu * 100:+.4f} %   (mean of the spread)")
    log(f"  sigma  {sig:.6f}  = {sig * 100:.4f} %   (sd of the spread)")
    log(f"  spread at entry = ln A - beta ln B - alpha = {spread:+.6f}  = {spread * 100:+.4f} %")
    zc = (spread - mu) / sig
    log(f"  z = (spread - mu) / sigma = ({spread:+.6f} - {mu:+.6f}) / {sig:.6f} = {zc:+.6f}   stored z {zst:+.6f}   difference {abs(zc - zst):.2e}")
    assert abs(zc - zst) < 1e-9
    log(f"  gap |spread - mu| = {abs(spread - mu):.6f}  = {abs(spread - mu) * 100:.4f} %   (= |z| x sigma = {abs(zst) * sig * 100:.4f} %)")

    # ---- trade
    wa = 1.0 / (1.0 + abs(beta))
    wb = 1.0 - wa
    dir_a = -1.0 if zst >= 0 else 1.0
    dir_b = (1.0 if zst >= 0 else -1.0) * (1.0 if beta >= 0 else -1.0)
    usd_a, usd_b = NOTIONAL * wa, NOTIONAL * wb
    nm = {1.0: "LONG (buy)", -1.0: "SHORT (sell)"}
    log("")
    log(f"[EXAMPLE] THE ${NOTIONAL:.0f} TRADE (whole trade, both legs). Leg weights: HL-TARGET2 y_taker convention (research/model/s2_target_rules.md section 4; s2_target_build.py geometry()):")
    log("  wa = 1 / (1 + |beta|), wb = |beta| / (1 + |beta|); dir_a = -1 if z >= 0 else +1; dir_b = (+1 if z >= 0 else -1) x sign(beta); dir +1 = long")
    log(f"  wa {wa:.6f}, wb {wb:.6f}")
    log(f"  leg A {A}: ${usd_a:.2f}  {nm[dir_a]}   ({usd_a / ea:.6f} units at ${ea:.6f})")
    log(f"  leg B {B}: ${usd_b:.2f}  {nm[dir_b]}   ({usd_b / eb:.6f} units at ${eb:.6f})")

    k = m_star if m_star is not None else 600
    xt = t0 + pd.Timedelta(minutes=k)
    xa, xb = float(ma.loc[t0m + k, "mid"]), float(mb.loc[t0m + k, "mid"])
    ra, rb = xa / ea - 1.0, xb / eb - 1.0
    pa, pb = usd_a * dir_a * ra, usd_b * dir_b * rb
    log("")
    log(f"[EXAMPLE] EXIT: {'REACHED mu at minute ' + str(k) + ' (the first minute with the spread back at its mean)' if m_star is not None else 'did NOT reach mu in 10 h; marked at minute 600'}; stamp {xt} UTC")
    log(f"  path check: P[{k}] = {P[k]:+.6f} (sign(z) x P = {sgn * P[k]:+.6f}); P[{k - 1}] = {P[k - 1]:+.6f}" if k >= 1 else "")
    log(f"  {A}: ${xa:.6f} (source {SRC[int(ma.loc[t0m + k, 'src'])]})  return {ra:+.4%}  leg P&L ${pa:+.4f}")
    log(f"  {B}: ${xb:.6f} (source {SRC[int(mb.loc[t0m + k, 'src'])]})  return {rb:+.4%}  leg P&L ${pb:+.4f}")
    gross = pa + pb
    log(f"  GROSS P&L total ${gross:+.4f}  ({gross / NOTIONAL * 1e4:+.2f} bp of the ${NOTIONAL:.0f})")

    fees = {"entry A": usd_a * FEE_BP / 1e4, "entry B": usd_b * FEE_BP / 1e4, "exit A": usd_a * (1 + ra) * FEE_BP / 1e4, "exit B": usd_b * (1 + rb) * FEE_BP / 1e4}
    log("")
    log(f"[EXAMPLE] TAKER FEES at {FEE_BP} bp per fill, four fills (dollars):")
    for kk, v in fees.items():
        log(f"  {kk}: ${v:.4f}")
    ft = sum(fees.values())
    log(f"  fees total ${ft:.4f}")
    log(f"  gross ${gross:+.4f} - fees ${ft:.4f} = ${gross - ft:+.4f} after fees ({(gross - ft) / NOTIONAL * 1e4:+.2f} bp of the ${NOTIONAL:.0f})")
    log("  NOT included: half-spread costs (the gap between mid and the price a market order actually pays) and funding. The mids above are mid prices, not fill prices.")

    # ---- add-on: the 4 hours before entry, every 30 min, frozen geometry
    stamps = [t0m - 240 + 30 * i for i in range(9)]
    assert stamps[-1] == t0m
    assert (t0 - pd.Timedelta(minutes=240)).strftime("%Y%m%d") == t0.strftime("%Y%m%d"), "the 4 h window leaves the loaded day file"
    w = allm[allm.coin.isin([A, B]) & allm.minute.isin(stamps)]
    wa_, wb_ = w[w.coin == A].set_index("minute"), w[w.coin == B].set_index("minute")
    assert wa_.index.is_unique and wb_.index.is_unique and set(wa_.index) == set(stamps) and set(wb_.index) == set(stamps), "a stamp is missing for a coin"
    xa_, xb_ = wa_.loc[stamps, "mid"].to_numpy(float), wb_.loc[stamps, "mid"].to_numpy(float)
    assert xa_[-1] == ea and xb_[-1] == eb, "last stamp mids differ from the entry mids"
    sp = np.log(xa_) - beta * np.log(xb_) - alpha
    zz = (sp - mu) / sig
    assert abs(zz[-1] - zst) < 1e-9, "z at the last stamp differs from the stored z"
    log("")
    log(f"[EXAMPLE] ADD-ON: THE 4 HOURS BEFORE ENTRY, every 30 min (UTC, day file 20250810; mid stamped S = 1-minute close labelled S - 1). Frozen at entry: alpha {alpha:+.6f}, beta {beta:+.6f}, mu {mu:+.6f}, sigma {sig:.6f}. z at earlier stamps uses this entry-time fit, not the z live at that stamp")
    log("  spread = ln A - beta ln B - alpha, shown as % (x100) and as z = (spread - mu) / sigma; % change is from the first stamp; src 1 ctxs / 2 G8 / 3 synthetic")
    log(f"  stamp (UTC)         {A + ' mid':>12} {B + ' mid':>12}  {A + ' chg%':>9} {B + ' chg%':>9}  {'spread %':>9} {'z':>8}  src {A}/{B}")
    for i, sm in enumerate(stamps):
        ts = pd.Timestamp(sm * 60, unit="s")
        log(f"  {ts:%Y-%m-%d %H:%M}  {xa_[i]:12.6f} {xb_[i]:12.6f}  {(xa_[i] / xa_[0] - 1) * 100:+9.4f} {(xb_[i] / xb_[0] - 1) * 100:+9.4f}  {sp[i] * 100:+9.4f} {zz[i]:+8.4f}  {int(wa_.loc[sm, 'src'])}/{int(wb_.loc[sm, 'src'])}")
    log(f"  full 4 h ({pd.Timestamp(stamps[0] * 60, unit='s'):%H:%M} to {pd.Timestamp(stamps[-1] * 60, unit='s'):%H:%M}): {A} {(xa_[-1] / xa_[0] - 1) * 100:+.4f} %, {B} {(xb_[-1] / xb_[0] - 1) * 100:+.4f} %")
    log(f"  last row checks: mids equal the entry mids; z {zz[-1]:+.6f} equals the stored z {zst:+.6f} (asserted)")
    assert "research.model.vault_loader" not in sys.modules and "vault_loader" not in sys.modules
    log("")
    log("[EXAMPLE] vault_loader not imported (asserted). DONE")


if __name__ == "__main__":
    main()
