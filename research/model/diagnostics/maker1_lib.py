"""HL-MAKER1 library (rules: docs/prompts/HL_MAKER1_LIMIT_ORDERS.md, rulings 1-10 and A-K; the brief governs). Pure numpy; NO file is read here. Used by maker1_run.py and maker1_tests.py.
Rewritten in place on 2026-11-23: the earlier draft predated the rulings and cited a maker1_rules.md that never existed.

CONVENTIONS (all times are absolute epoch minutes; prices are plain prices; leg 0 = ticker_a, leg 1 = ticker_b)
  dirn      +1 = the leg is BOUGHT at entry (and sold at exit), -1 = SOLD at entry (bought back at exit)
  book      one G8 row per (coin, stamp): mid, half-spread (bp). A row is GOOD if mid > 0, not crossed, spread finite and >= 0.
            PLACEMENT stamps (t0 entry limits, k_x exit limits) use the row at the stamp, else stamp-1, NEVER +1 (ruling K: +1 would be look-ahead).
            CROSSING and close stamps use the stamp, else -1, else +1 (earlier on a tie) (ruling J). Mid and half-spread come from that one row. No good row = no_cross_mid.
  limits    entry: buy leg rests at the bid = mid0 x (1 - hs0), sell leg at the ask = mid0 x (1 + hs0), where mid0 and hs0 are the book at t0; static, never re-pegged (rulings 2, F).
            exit (reason mu): the leg that bought rests at the ask = mid_x x (1 + hs_x), the leg that sold at the bid = mid_x x (1 - hs_x), book at k_x (placement rule).
  bars      1-minute trade bars; a bar labelled m covers m to m+1. HEADLINE counts bars start = 1: t0+1 .. t0+W at entry and k_x+1 .. k_x+W at exit (ruling D); the extra line counts start = 0 (t0 .. t0+W-1).
            The fill stamp is the END of the filling bar (label + 1). The window ends at stamp + W + start (headline start = 1 -> stamp + W + 1; extra start = 0 -> stamp + W) (ruling I).
  fills     LENIENT: buy leg fills in the first bar with low <= limit, sell leg with high >= limit. STRICT: low <= limit - tick / high >= limit + tick (tick = COSTS1 K6 estimate; no tick: strict = lenient).
            Fill price = the limit (no price improvement). A fill with stamp at or after k_x counts as UNFILLED (ruling A).
  entry     both legs filled: kept; exactly one: ONE-LEG rule (held unhedged, closed as taker at k_x, its own gross, maker entry fee, taker exit fee, exit half-spread, its own funding); none: MISSED (net 0).
            There is no entry crossing. Leg quantities are fixed at the t0 mids (w, N = 1): quantity = w / mid0, never re-sized (ruling E).
  exit      reason mu and both legs filled: each leg rests passively from k_x; a leg unfilled at the window end crosses as taker at the book of the window end (mid +- half-spread), fee 4.5 bp.
            reason timeout, or a one-leg trade: taker at k_x (book of k_x, crossing rule). Maker fee 1.5 bp, taker fee 4.5 bp, both on the leg value at the actual price.
  funding   per leg, boundaries H with floor_hour(its fill stamp) < H <= its exit stamp, -dirn x rate x leg value at the fill price (ruling E); missing hours pay 0; a coin with no file pays 0.
"""
import numpy as np

FEE_MAKER_BP = 1.5
FEE_TAKER_BP = 4.5
NONE = 99
K_BARS = 16                                    # bars gathered per window: labels s .. s+15
CROSS_OFFS = (1, 2, 5, 6, 15, 16)              # crossing book offsets after k_x (ruling I): window end = W + start
KIND_STAMP, KIND_EARLIER, KIND_LATER, KIND_NONE = 0, 1, 2, -1


def resolve_book(MID, HS, GOOD, ci, stamp, base, allow_later):
    """MID, HS, GOOD: arrays [coin, minute - base]. ci, stamp: (n,). Returns mid, hs (bp), kind (0 stamp, 1 earlier (-1), 2 later (+1), -1 none).
    Order: stamp, then -1, then +1 (nearest first, earlier on a tie); +1 only if allow_later."""
    n = len(ci)
    mid = np.full(n, np.nan)
    hs = np.full(n, np.nan)
    kind = np.full(n, KIND_NONE, np.int8)
    for off, k in ((0, KIND_STAMP), (-1, KIND_EARLIER), (1, KIND_LATER)):
        if off == 1 and not allow_later:
            continue
        m = stamp + off - base
        inr = (m >= 0) & (m < MID.shape[1])
        mm = np.where(inr, m, 0)
        g = inr & GOOD[ci, mm] & (kind == KIND_NONE)
        mid[g] = MID[ci[g], mm[g]]
        hs[g] = HS[ci[g], mm[g]]
        kind[g] = k
    return mid, hs, kind


def first_fill(H, L, limit, buy, tick, strict, start):
    """H, L: (n, K) bar highs and lows, bar j labelled s + j. buy (n,) bool. tick (n,) (NaN or 0 = no tick: strict = lenient). Returns the first j >= start whose bar fills the limit, NONE if none.
    A NaN bar (no trade) never fills."""
    t = np.where(np.isfinite(tick), tick, 0.0) if strict else np.zeros(len(limit))
    with np.errstate(invalid="ignore"):
        cond = np.where(buy[:, None], L <= (limit - t)[:, None], H >= (limit + t)[:, None])
    cond[:, :start] = False
    return np.where(cond.any(1), cond.argmax(1), NONE)


def funding_leg(CS, hbase, ci, fill_stamp, exit_stamp, dirn, value):
    """bp of N, positive = received. CS[c, j] = sum of hourly rates of hour index < hbase + j (missing hours count 0; a coin with no file has all zeros).
    Boundaries H with floor_hour(fill) < H <= exit stamp: hours (fill // 60 + 1) .. (exit // 60)."""
    nh = CS.shape[1]
    h1 = fill_stamp // 60 + 1 - hbase
    h2 = exit_stamp // 60 - hbase
    ok = h2 >= h1
    a = np.clip(h2 + 1, 0, nh - 1)
    b = np.clip(h1, 0, nh - 1)
    s = np.where(ok, CS[ci, a] - CS[ci, b], 0.0)
    return 1e4 * (-dirn * s * value)


def run_cell(P, strict, W, start):
    """P (all arrays, n events, legs on axis 1):
    T0, XM (n,) epoch minutes; reason (n,) 1 mu / 2 timeout; dirn, w, mid0, lim_e, tick_e, lim_x, tick_x, mid_xc, hs_xc, ci (n,2); HE, LE, HX, LX (n,2,K_BARS);
    MC, HC (n,2,len(CROSS_OFFS)) crossing book mid / half-spread bp at k_x + CROSS_OFFS; CS (nc, nh+1), hbase.
    Returns per-event arrays: status (0 none, 1 one leg, 2 both), net, gross, fee_in, fee_out, fund, hs_cross (bp, taker exits), plus (n,2) entry_filled, exit_attempt, exit_maker."""
    T0, XM, dirn, w, mid0 = P["T0"], P["XM"], P["dirn"], P["w"], P["mid0"]
    buy_e = dirn > 0
    n = len(T0)
    ffe = np.stack([first_fill(P["HE"][:, k], P["LE"][:, k], P["lim_e"][:, k], buy_e[:, k], P["tick_e"][:, k], strict, start) for k in (0, 1)], 1)
    filled = ffe <= (start + W - 1)
    fill_stamp = T0[:, None] + ffe + 1
    filled &= fill_stamp < XM[:, None]                        # ruling A: a fill at or after k_x is unfilled
    status = filled.sum(1)
    ffx = np.stack([first_fill(P["HX"][:, k], P["LX"][:, k], P["lim_x"][:, k], ~buy_e[:, k], P["tick_x"][:, k], strict, start) for k in (0, 1)], 1)
    passive = ((P["reason"] == 1) & (status == 2))[:, None] & np.ones((n, 2), bool)
    fx = passive & (ffx <= (start + W - 1))
    e = W + start
    j = CROSS_OFFS.index(e)
    side = -dirn                                               # exit direction: +1 = buy at exit (pays up), -1 = sell at exit (receives less)
    px_win = P["MC"][:, :, j] * (1.0 + side * P["HC"][:, :, j] / 1e4)
    px_xm = P["mid_xc"] * (1.0 + side * P["hs_xc"] / 1e4)
    px_x = np.where(passive, np.where(fx, P["lim_x"], px_win), px_xm)
    exit_stamp = np.where(passive, np.where(fx, XM[:, None] + ffx + 1, XM[:, None] + e), XM[:, None])
    taker_exit = ~(passive & fx)
    rate_x = np.where(taker_exit, FEE_TAKER_BP, FEE_MAKER_BP)
    hs_x = np.where(passive, P["HC"][:, :, j], P["hs_xc"])
    px_e = P["lim_e"]
    active = filled & (status >= 1)[:, None]
    val_in = w * px_e / mid0
    val_out = w * px_x / mid0
    gross = 1e4 * dirn * w * (px_x - px_e) / mid0
    fee_in = FEE_MAKER_BP * val_in
    fee_out = rate_x * val_out
    fund = funding_leg(P["CS"], P["hbase"], P["ci"], fill_stamp, exit_stamp, dirn, val_in)
    hs_cross = np.where(taker_exit, hs_x * val_out, 0.0)
    z = lambda a: np.where(active, a, 0.0).sum(1)  # noqa: E731
    gross_t, fee_in_t, fee_out_t, fund_t, hs_t = z(gross), z(fee_in), z(fee_out), z(fund), z(hs_cross)
    net = gross_t - fee_in_t - fee_out_t + fund_t
    return dict(status=status.astype(np.int8), net=net, gross=gross_t, fee_in=fee_in_t, fee_out=fee_out_t, fund=fund_t, hs_cross=hs_t,
                entry_filled=filled, exit_attempt=passive & active, exit_maker=fx & active)
