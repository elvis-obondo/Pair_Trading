"""HL-PROB1 step 0 and the live-source check (docs and code reading only; no data is read except the column list of the v1 release report).
Prints, per input group G2..G9a: how many columns have a LIVE source (public Hyperliquid API plus the system's own recorded history), a CHANGED live value (a source exists but it is not the same quantity as in training), a NODE-only source
(needs a self-run non-validator node writing fills), or NO source; then the D5 coin-trait map (trait -> existing columns, or MISSING), and the G10 proposal for the missing ones.
INPUT: docs/release_v1/partz_v1_pair.csv, the column list of the v1 pair unit (1,124 columns, with their file = group). The v2 column set is the same schema (same builders, same column names; v2 changed only the prices); a v2 footer read (S3, the user's yes) would confirm it.
Every column of the list must be classified by a rule below, or the script stops. Counts are printed by this script. The classification is by column NAME PATTERN, stated in each rule; it reads no column value.
FACTS the rules rest on (sources: this repo's docs/HYPERLIQUID_HANDOFF.md and research/dataset/master_*.py docstrings, and the Hyperliquid docs pages fetched 2026-12-10: websocket subscriptions, info endpoint, rate limits, nodes + node README + l1 data schemas):
  F1 trades (ws): coin, side, px, sz, hash, time, tid, users [buyer, seller]; no liquidation flag, no open/close direction, no TWAP flag. Public, all coins.
  F2 l2Book (ws): levels [bids, asks], time, pushed on each block at least 0.5 s since the last push; REST l2Book returns at most 20 levels per side.
  F3 activeAssetCtx (ws, per coin): dayNtlVlm, prevDayPx, markPx, midPx (optional), funding, openInterest, oraclePx. metaAndAssetCtxs (REST, all coins in one call): also premium and impactPxs.
  F4 fundingHistory (REST): coin, fundingRate, premium, time. candleSnapshot (REST): only the most recent 5,000 candles; candle closes are last-trade based, not mids (the v2 sets are built on mids).
  F5 fills with dir, closedPnl, crossed, liquidation {liquidatedUser, markPx, method market|backstop}, twapId: userFills / userEvents / userTwapSliceFills need a user address; at most 10 unique users per websocket client. No market-wide fills or liquidations stream or endpoint appears on the pages read.
  F6 a non-validator node (README: 16 vCPU, 128 GB RAM, 500 GB SSD, Ubuntu 24.04, Tokyo advised, about 100 GB of logs a day) writes fills in the API fills format (--write-fills; --batch-by-block), TWAP statuses and order statuses locally. The README example shows dir and twapId; whether liquidation fills carry the liquidation object is not on the page (HYPERLIQUID_HANDOFF.md lines 131-145 record the liquidation object as verified in the archive's node_fills and node_fills_by_block, node format, opened 2026-10-14).
  F7 clearinghouseState (REST, per address): positions of any address; usable for the four HLP liquidator wallets and the vault leader.
OI unit is NOT open: docs/DATASET_DICTIONARY.md line 76 says every OI column is in asset_ctxs units (sum of |positions| = 2 x one-sided) and live reads the same openInterest field.
NOT VERIFIED here (needs one live sample, no run was made): the meaning of the trades `side` (taker side?), and the level count of the ws l2Book. G8's trunc_*, slip_* and d25/d50 depth were built on 20 levels per side; a live feed with more levels must be cut to 20, or those columns become CHANGED.
CATCH-ALLS: the G4 and G9a fall-through (LIVE, px) holds only price, time and index columns (hour_*, ret_*, rv_*, sess_*, weekend, log_price, mins_since_top_hour; btc / eth / idx ret, rv, volratio; breadth, coherence, xs_std, n_live_coins). G6 and G7 have no catch-all: an unmatched name stops the script.
HUMAN = all wallets minus the 5 fixed VAULTS addresses (master_g6.py), so *_human columns and vault_push / absorb are LIVE from trades users; `bot` and `topd` are the bottom / top deciles of a skill score from closed PnL (NODE).
Usage: python live_source_check.py > live_source_check.log
"""
import os
import re
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "..", "..", "..", "docs", "release_v1", "partz_v1_pair.csv")
LIVE, CHANGED, NODE, NO = "LIVE", "CHANGED", "NODE", "NO"
SRC = {
    "px": "own 1-minute mid recorder (activeAssetCtx midPx / bbo / l2Book mid for all coins); backfill from the asset_ctxs and L2 archives",
    "trades": "trades ws (all coins): px, sz, side, users, time, tid",
    "l2": "l2Book ws (all coins)",
    "ctx": "metaAndAssetCtxs REST (all coins, one call per minute) / activeAssetCtx ws",
    "fund": "fundingHistory REST",
    "meta": "info meta (max leverage, szDecimals, universe) + a static sector table",
    "chs": "clearinghouseState REST for the 4 HLP liquidator wallets and the vault leader",
    "own": "the system's own event detector and stored outcomes",
    "node": "self-run non-validator node, --write-fills (dir, closedPnl, liquidation, twapId)",
}


def rule(f, c):
    """(status, source key, reason)"""
    n = c
    for p in ("a_", "b_", "d_", "net_"):
        if n.startswith(p):
            n = n[len(p):]
            break
    if f == "events.parquet":
        return LIVE, "px", "entry geometry from the legs' 30-minute bars and 1-minute closes"
    if f in ("g2.parquet", "g2b.parquet"):
        return LIVE, "px", "computed from the legs' price history only"
    if f == "g3.parquet":
        return LIVE, "own", "past events of the same pair / coin and their resolved outcomes: needs the detector running on all pairs since the start and the outcome paths stored"
    if f == "g4.parquet":
        if n in ("sector",) or n.endswith("max_leverage") or n.endswith("size_decimals"):
            return LIVE, "meta", "static snapshot in training (hindsight, one snapshot); live reads the current value"
        if n == "near_seam":
            return CHANGED, "px", "a flag for archive holes; live it is always 0 or means a recorder gap"
        if re.search(r"liq_|traded_share|mins_since_trade", n):
            return LIVE, "trades", "daily / minute taker notional and trade presence from the trades stream"
        if "listing" in n or n in ("listing_src", "listing_left_censored"):
            return LIVE, "ctx", "first day seen in asset_ctxs / the universe list; for coins listed before the recorder, from the asset_ctxs archive"
        return LIVE, "px", "price returns and volatility from 1-minute closes / time of day"
    if f == "g5_shape.parquet":
        return LIVE, "px", "price path shape and leg weights from prices"
    if f.startswith("g5_"):
        if re.search(r"forced|backstop|adl", n):
            return NODE, "node", "forced-liquidation, backstop and ADL USD need the fill's liquidation object (market-wide)"
        if re.search(r"open_push|close_push|open_close_ratio", n):
            return NODE, "node", "open / close direction (dir) is in fills only"
        if "twap" in n:
            return NODE, "node", "twapId is in the fills / TWAP statuses only"
        return LIVE, "trades", "taker buy / sell USD, taker wallets and their shares from the trades stream (side meaning to verify)"
    if f.startswith("g6_"):
        if re.search(r"skill|^bot_|^topd_|prior_forced|twap", n):
            return NODE, "node", "closed PnL, own liquidations and TWAP per wallet are in fills only; 30-day wallet history needed"
        if "vault_push" in n or "vault_absorb" in n or re.search(r"top1|top3|hhi|_nw_|push_total|pers", n) or n.startswith(("top1", "top3", "hhi", "nw_", "pers", "push_total")):
            return LIVE, "trades", "wallet shares of the pushing taker USD from trades users (persistence needs 7 days of the system's own wallet history)"
        return None, None, None
    if f == "g7.parquet":
        if re.search(r"oi_delta", n):
            return NODE, "node", "fills-based open-interest change (live could instead difference the observed OI, a different column)"
        if re.search(r"oi_rec", n) or n.startswith("oi_over_taker"):
            return CHANGED, "ctx", "training anchors to observed OI and adds the fills-based change; live reads observed OI every minute (age 0, no gap flag)"
        if n in ("oi_obs_age", "ctx_age_min"):
            return CHANGED, "ctx", "age of the last observation: training reads the minute-before snapshot (age 0 to a few minutes); a per-minute live read gives about 0. (fund_age_h stays LIVE: funding rows are hourly in both, same distribution)"
        if re.search(r"oi_obs", n):
            return LIVE, "ctx", "observed openInterest (unit gross vs one-sided to verify)"
        if re.search(r"^fund|^prem", n):
            return LIVE, "fund", "hourly funding rows stamped before t0"
        if re.search(r"^ctx_", n):
            return LIVE, "ctx", "ctx funding, premium, mark / oracle and impact prices (premium and impactPxs only in the REST call)"
        if re.search(r"vault", n):
            return CHANGED, "chs", "live reads the vault positions from clearinghouseState; training reconstructs them from fills (same reason as oi_rec): a different measurement of the same quantity"
        return None, None, None
    if f == "g8.parquet":
        if n == "snapshot_age_s":
            return CHANGED, "l2", "live the book is current (age about 0); training reads the snapshot of the previous minute"
        return LIVE, "l2", "book levels, spread, depth, slippage from the l2Book stream; rel_* / chg* need 7 days of the system's own book history (backfill from the archive)"
    if f == "g9a.parquet":
        if re.search(r"mkt_liq|adl_usd|mkt_backstop|rank90_mkt_liq", n):
            return NODE, "node", "market-wide forced / ADL / backstop USD needs the fills' liquidation objects"
        if n.startswith("mkt_taker"):
            return LIVE, "trades", "market-wide taker notional from the trades stream"
        if n.startswith("n_other_triggers") or n.startswith("n_triggers"):
            return LIVE, "own", "counts of the system's own triggers"
        return LIVE, "px", "BTC / ETH / equal-weight index returns, volatility, breadth from the mids of all coins"
    return None, None, None


def main():
    d = pd.read_csv(CSV, usecols=["column", "file"])
    print(f"[LIVE-SRC] column list {os.path.relpath(CSV, os.path.join(HERE, '..', '..', '..'))}: {len(d):,} pair-unit columns in {d.file.nunique()} files")
    rows = []
    for f, c in zip(d.file, d.column):
        st, sk, why = rule(f, c)
        assert st is not None, f"no rule for {f} {c}"
        rows.append((f, c, st, sk, why))
    r = pd.DataFrame(rows, columns=["file", "column", "status", "src", "why"])
    grp = {"events.parquet": "events (keys, geometry)", "g2.parquet": "G2", "g2b.parquet": "G2b", "g3.parquet": "G3", "g4.parquet": "G4", "g5_shape.parquet": "G5", "g5_a.parquet": "G5", "g5_b.parquet": "G5", "g5_net.parquet": "G5",
           "g6_a.parquet": "G6", "g6_b.parquet": "G6", "g6_net.parquet": "G6", "g7.parquet": "G7", "g8.parquet": "G8", "g9a.parquet": "G9a"}
    r["group"] = r.file.map(grp)
    print("\n[LIVE-SRC] 1. COLUMNS BY GROUP AND STATUS (pair unit; LIVE = public API plus the system's own recorded history; CHANGED = a source exists but the live value is a different quantity; NODE = only via a self-run node; NO = none)")
    t = r.groupby(["group", "status"]).size().unstack(fill_value=0).reindex(columns=[LIVE, CHANGED, NODE, NO], fill_value=0)
    t["total"] = t.sum(1)
    order = ["events (keys, geometry)", "G2", "G2b", "G3", "G4", "G5", "G6", "G7", "G8", "G9a"]
    t = t.loc[order]
    t.loc["ALL"] = t.sum()
    print(t.to_string())
    print("\n[LIVE-SRC] 2. WHAT EACH GROUP NEEDS (column count per live source, by group)")
    s = r.groupby(["group", "src"]).size().unstack(fill_value=0).loc[order]
    print(s.to_string())
    print("\n[LIVE-SRC] 3. COLUMNS WITH NO PUBLIC LIVE SOURCE (NODE) AND CHANGED ONES, by group and name stem")
    for stt in (NODE, CHANGED):
        x = r[r.status == stt]
        for g, gg in x.groupby("group", sort=False):
            stems = sorted({re.sub(r"_(30|60|360|1440)$", "_W", re.sub(r"^(a_|b_|d_|net_)", "", c)) for c in gg.column})
            print(f"  {stt} {g} ({len(gg)} columns, {len(stems)} stems after dropping the leg prefix and window): " + ", ".join(stems[:60]) + (" ..." if len(stems) > 60 else ""))
    print("\n[LIVE-SRC] 4. WHY (one line per rule outcome)")
    for (g, stt, sk), gg in r.groupby(["group", "status", "src"], sort=False):
        print(f"  {g} | {stt} | {SRC[sk]} | {len(gg)} columns | e.g. {gg.column.iloc[0]}: {gg.why.iloc[0]}")

    # ---------------- D5 trait map: every named column must exist in the list
    cols = set(d.column)
    def have(*names):
        for nme in names:
            assert nme in cols, f"missing column {nme}"
        return list(names)
    print("\n[LIVE-SRC] 5. D5 COIN TRAITS -> EXISTING COLUMNS (leg columns exist as a_ and b_; the role label is applied per row, see 7)")
    T = [
        ("recent volatility (7 days of 30-minute returns)", "PARTLY", have("a_rv_7d", "a_rv_24h", "a_rv_24h_rel90"), "rv_7d is the sd of 1-MINUTE returns over 10,080 minutes (G4). The sd of 30-MINUTE returns over 336 bars per leg is not stored (G2 stores only the ratio vol_ratio_7d = sd A / sd B)."),
        ("usual bid-ask spread", "PARTLY", have("a_spread_bp", "a_chg1h_spread_bp", "a_chg6h_spread_bp"), "G8 has the spread at t0 and its 1 h / 6 h changes; the usual level (trailing median spread) is not stored."),
        ("order-book depth near the best prices", "YES", have("a_bid_d10", "a_ask_d10", "a_bid_d25", "a_ask_d25", "a_rel_bid_d10", "a_rel_ask_d10"), "depth at t0 within 10 / 25 / 50 bp of mid, and depth over its own trailing 336-cutoff median (rel_*; the median itself is depth / rel)."),
        ("24-hour traded volume", "PARTLY", have("a_volume_ratio_1440", "a_liq_7d", "a_liq_30d"), "G5 has the 24 h taker notional over its trailing median (volume_ratio_1440); G4 the mean DAILY taker notional of the last 7 / 30 UTC days. The raw 24 h USD is not stored."),
        ("open interest", "YES", have("a_oi_obs_usd", "a_oi_rec_usd", "a_oi_over_taker_24h", "a_vault_share_of_oi"), "G7."),
        ("open-interest rank among coins at that moment", "NO", [], "not stored (G4 ranks liquidity, liq_rank_7d / 30d, not OI)."),
        ("days since Hyperliquid listing", "YES", have("a_listing_age_days"), "G4."),
        ("funding level", "YES", have("a_fund_last", "a_fund_mean_8h", "a_fund_mean_24h", "a_fund_mean_7d", "a_ctx_funding_inst", "a_prem_last"), "G7."),
        ("recent funding swings", "PARTLY", have("a_fund_mean_8h", "a_fund_mean_24h", "a_fund_mean_7d"), "only the means at three horizons; a spread (sd or max - min of the hourly rates) is not stored."),
        ("pair: recent correlation of the two coins", "YES", have("corr_30m_2d", "corr_30m_7d", "corr_1m_24h", "r2_2d", "r2_7d"), "G2 (leg-symmetric)."),
        ("pair: volatility ratio", "YES", have("vol_ratio_2d", "vol_ratio_7d"), "G2 (A over B: reciprocal under a leg swap, so relabel by role as long / short)."),
        ("pair: spread of beta across the 2-, 7- and 14-day windows", "NO", have("beta", "beta_chg_24h", "beta_chg_7d", "beta_stab"), "G2 has the entry beta at the dataset's own window (v2: 96 bars = 2 days) and its changes over time, not betas at three windows at the same entry."),
    ]
    for tr, st, cl, note in T:
        print(f"  {st:7} | {tr} | existing: {', '.join(cl) if cl else '(none)'} | {note}")
    ys = sum(1 for x in T if x[1] == "YES")
    ps = sum(1 for x in T if x[1] == "PARTLY")
    ns = sum(1 for x in T if x[1] == "NO")
    print(f"  TOTAL: {len(T)} traits: {ys} fully covered, {ps} partly covered, {ns} missing")
    print("\n[LIVE-SRC] 6. G10 PROPOSAL for the partly covered and missing traits (past data only: every window ends at t0 - 1 minute or at the trigger bar; same rules as the other groups: poison test, independent recomputation, live source)")
    G = [
        ("g10_rv30_7d (per leg)", "sd (ddof 1) of the leg's 30-minute log returns over the 336 bars ending at the trigger bar (the same bars as G2's vol_ratio_7d), NaN if fewer than 70% usable", SRC["px"]),
        ("g10_spread_med_7d (per leg)", "median of spread_bp over the previous 336 half-hour cutoff rows, not including the current one, at least 144 finite (the rule of G8's rel_* columns)", SRC["l2"] + " (7 days of the system's own book rows)"),
        ("g10_vol24_usd (per leg)", "taker buy + sell USD over the 1,440 minutes ending at t0 - 1 (the numerator of G5's volume_ratio_1440), as a raw USD level", SRC["trades"]),
        ("g10_oi_rank (per leg)", "percentile rank (0..1) of oi_obs_usd among coins with a value at that cutoff (the rule of G4's liq_rank_*)", SRC["ctx"] + " (all coins in one call)"),
        ("g10_fund_sd_24h, g10_fund_sd_7d, g10_fund_range_24h (per leg)", "sd and (max - min) of the hourly funding rates stamped before t0 over the last 24 h / 7 days; NaN if fewer than 75% of the hours are present (G7's rule)", SRC["fund"]),
        ("g10_beta_96, g10_beta_336, g10_beta_672, g10_beta_std, g10_beta_range (pair)", "the entry beta (vol-matched sd(a)/sd(b) signed by the covariance, G2's definition) re-fitted on the 96 / 336 / 672 30-minute bars ending at the trigger bar from the SAME dataset's prices; the std and the max - min of the three", SRC["px"] + " (14 days of 30-minute mids)"),
    ]
    for nme, how, live in G:
        print(f"  {nme} | {how} | live: {live}")
    print("\n[LIVE-SRC] 7. ROLE LABELLING (not a G10 column): a per-row relabel a_/b_ -> long leg / short leg in the model matrix, before the near-copy rule; the long leg is the leg bought at entry. From the label rules (s2_target_rules.md line 9 (dir_a / dir_b)): leg A is SHORT if z >= 0, else LONG; leg B is long if (z >= 0) == (beta >= 0), else short. d_* (a - b) columns flip sign when the roles swap, the leg-symmetric pair columns do not change.")
    print("[LIVE-SRC] DONE")


if __name__ == "__main__":
    main()
