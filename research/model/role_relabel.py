"""Role relabel for the PROB1 matrix (HL-G10 task, live_source_check.log section 7). NOT a stored column: a function applied to the model matrix.

An event has leg A (ticker_a) and leg B (ticker_b). The trade direction at entry (s2_target_rules.md line 9): dir_a = -1 if z >= 0 else +1; dir_b = (+1 if z >= 0 else -1) x sign(beta). dir = +1 is long.
  beta >= 0: exactly one leg is long. Slot 1 ("long") = the long leg, slot 2 ("short") = the short leg.
  beta <  0: BOTH legs have the same direction (both long if z < 0, both short if z >= 0), so there is no long / short split. Slots keep the stored order: slot 1 = leg A, slot 2 = leg B, and the
             column `roles_same_dir` = 1 flags the row. (Planner ruling 2026-12-10: A and B stay in slots 1 and 2, nothing else moves on these rows.)
TWO CLASSES of pair-level columns (planner ruling 2026-12-10, replacing the 13-column ruling):
  (1) COIN-BASED pair columns, ratios or differences of two coin quantities, go into role order with an EXACT swap: vol_ratio_2d, vol_ratio_7d (sd A / sd B) -> reciprocal; liq_logratio_7d, liq_logratio_30d (log liq_a / liq_b) and
      coin_reach_shrunk_diff (a_ - b_ shrunk) -> negated. When slot 1 is B only; same-direction rows do not move.
  (2) SPREAD-BASED columns (everything built from the traded spread ln A - beta ln B: beta, abs_beta, sign_beta, alpha, mu, sigma, threshold, z, d, the z and spread-shape columns, beta_chg_*, beta_stab, g10_beta_*) stay in the stored A / B
      order. All other pair columns are symmetric or market-level and pass through. The defining line of every pair column is cited in diagnostics/role_relabel_test.py's log.
Input: a DataFrame with leg columns a_<x> and b_<x> (any number of stems x), signed-difference columns d_<x> (= a_x - b_x), z and beta, plus any other (pair) columns.
Output: a new DataFrame: slot1_<x>, slot2_<x> in place of a_<x>, b_<x>; d_<x> = slot1_x - slot2_x (so d_x flips sign when the slots are swapped relative to A / B); roles_same_dir; every other column unchanged.
If a suffix-form stem collides with a prefix-form stem (mins_since_trade) the suffix pair is named slot1_<x>_sfx, slot2_<x>_sfx so no column is lost (found by the PROB1 matrix build: 695 inputs gave 694 outputs).
Leg columns of one stem are recognised as a_<x> with a matching b_<x>; the d_<x> columns are recognised the same way. SUFFIX-FORM leg columns (v1 pair list: mins_since_trade_a / _b, contrib_a / _b) are recognised as <x>_a with a
matching <x>_b and become slot1_<x>, slot2_<x>. w_a is G5's net weight of leg A; leg B's weight is exactly 1 - w_a (master_g5_run.py line 128: wB = 1 - wA; net(x) = wA x_A + wB x_B), so it becomes ONE column,
slot1_w = the slot-1 leg's weight (w_a if slot 1 is A, else 1 - w_a), as the planner ruled 2026-12-10 (a one-sided column becomes the long leg's value). Pair columns (no leg form, or without a partner) pass through.
"""
import numpy as np
import pandas as pd


def directions(z, beta):
    z, beta = np.asarray(z, float), np.asarray(beta, float)
    dir_a = np.where(z >= 0, -1.0, 1.0)
    dir_b = np.where(z >= 0, 1.0, -1.0) * np.sign(beta)
    return dir_a, dir_b


def swapped(z, beta):
    """True where slot 1 is leg B (the long leg is B, i.e. beta >= 0 and z >= 0)."""
    dir_a, dir_b = directions(z, beta)
    return (dir_b > 0) & (dir_a < 0)


COIN_RECIP = ("vol_ratio_2d", "vol_ratio_7d")
COIN_NEG = ("liq_logratio_7d", "liq_logratio_30d", "coin_reach_shrunk_diff")


def relabel_roles(df, z=None, beta=None):
    z = df["z"].to_numpy(float) if z is None else np.asarray(z, float)
    beta = df["beta"].to_numpy(float) if beta is None else np.asarray(beta, float)
    sw = swapped(z, beta)
    dir_a, dir_b = directions(z, beta)
    out = {}
    stems = sorted(c[2:] for c in df.columns if c.startswith("a_") and ("b_" + c[2:]) in df.columns)
    used = set()
    for x in stems:
        a, b = df["a_" + x].to_numpy(), df["b_" + x].to_numpy()
        out["slot1_" + x] = np.where(sw, b, a)
        out["slot2_" + x] = np.where(sw, a, b)
        used |= {"a_" + x, "b_" + x}
        if "d_" + x in df.columns:
            d = df["d_" + x].to_numpy()
            out["d_" + x] = np.where(sw, -d, d)
            used.add("d_" + x)
    for x in sorted(c[:-2] for c in df.columns if c.endswith("_a") and (c[:-2] + "_b") in df.columns):
        a, b = df[x + "_a"].to_numpy(), df[x + "_b"].to_numpy()
        n1, n2 = "slot1_" + x, "slot2_" + x
        if n1 in out or n2 in out:        # the stem also exists in prefix form (v1 pair list: a_mins_since_trade / b_ in G4 and mins_since_trade_a / _b in events): keep BOTH pairs
            n1, n2 = n1 + "_sfx", n2 + "_sfx"
        out[n1] = np.where(sw, b, a)
        out[n2] = np.where(sw, a, b)
        used |= {x + "_a", x + "_b"}
    if "w_a" in df.columns:
        w = df["w_a"].to_numpy(float)
        out["slot1_w"] = np.where(sw, 1.0 - w, w)
        used.add("w_a")
    for c in df.columns:
        if c in used:
            continue
        v = df[c].to_numpy()
        if c in COIN_RECIP:
            with np.errstate(divide="ignore"):
                v = np.where(sw, 1.0 / v.astype(float), v)
        elif c in COIN_NEG:
            v = np.where(sw, -v.astype(float), v)
        out[c] = v
    out["roles_same_dir"] = (dir_a == dir_b).astype(float)
    return pd.DataFrame(out, index=df.index)
