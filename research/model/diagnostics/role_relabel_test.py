"""Unit test of research/model/role_relabel.py on four hand-picked rows (z >= 0 and z < 0, beta >= 0 and beta < 0) plus the z == 0 tie. Prints PASS lines; exit code 1 on any failure.
    python research/model/diagnostics/role_relabel_test.py > research/model/logs/g10/role_relabel_test.log
Directions by hand (s2_target_rules.md line 9): dir_a = -1 if z >= 0 else +1; dir_b = (+1 if z >= 0 else -1) x sign(beta).
  row 0: z=+2, beta=+1.5 -> A short, B long   -> slot1 = B, slot2 = A (swapped), d flips, same_dir 0
  row 1: z=-2, beta=+1.5 -> A long,  B short  -> slot1 = A, slot2 = B (not swapped), d kept, same_dir 0
  row 2: z=+2, beta=-0.8 -> A short, B short  -> same direction: slots keep A, B, d kept, same_dir 1
  row 3: z=-2, beta=-0.8 -> A long,  B long   -> same direction: slots keep A, B, d kept, same_dir 1
  row 4: z=0,  beta=+1.0 -> z >= 0 rule: A short, B long -> swapped
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import role_relabel as R

df = pd.DataFrame({"z": [2.0, -2.0, 2.0, -2.0, 0.0], "beta": [1.5, 1.5, -0.8, -0.8, 1.0],
                   "a_x": [10., 11., 12., 13., 14.], "b_x": [20., 21., 22., 23., 24.], "d_x": [-10., -10., -10., -10., -10.],
                   "a_y": [1., 2., 3., 4., 5.], "b_y": [6., 7., 8., 9., 10.], "pair_c": [0.1, 0.2, 0.3, 0.4, 0.5],
                   "mins_since_trade_a": [1., 2., 3., 4., 5.], "mins_since_trade_b": [6., 7., 8., 9., 10.], "w_a": [0.4, 0.4, 0.55, 0.55, 0.5],
                   "vol_ratio_2d": [2., 2., 2., 2., 4.], "liq_logratio_7d": [0.5, 0.5, 0.5, 0.5, -1.0], "coin_reach_shrunk_diff": [0.1, 0.1, 0.1, 0.1, -0.2],
                   "beta_col": [1.5, 1.5, -0.8, -0.8, 1.0]})
o = R.relabel_roles(df)
fails = []


def chk(name, ok):
    print(f"{'PASS' if ok else 'FAIL'}  {name}", flush=True)
    if not ok:
        fails.append(name)


chk("slot1_x = B, A, A, A, B", o.slot1_x.tolist() == [20., 11., 12., 13., 24.])
chk("slot2_x = A, B, B, B, A", o.slot2_x.tolist() == [10., 21., 22., 23., 14.])
chk("d_x flips sign only on swapped rows 0 and 4", o.d_x.tolist() == [10., -10., -10., -10., 10.])
chk("d_x equals slot1_x - slot2_x on every row", np.allclose(o.d_x, o.slot1_x - o.slot2_x))
chk("slot1_y = 6, 2, 3, 4, 10", o.slot1_y.tolist() == [6., 2., 3., 4., 10.])
chk("roles_same_dir = 0, 0, 1, 1, 0", o.roles_same_dir.tolist() == [0., 0., 1., 1., 0.])
chk("pair column unchanged", o.pair_c.tolist() == df.pair_c.tolist())
chk("no a_ / b_ columns left", not [c for c in o.columns if c.startswith(("a_", "b_"))])
chk("suffix-form pair swaps like the prefix form: slot1_mins_since_trade = 6, 2, 3, 4, 10", o.slot1_mins_since_trade.tolist() == [6., 2., 3., 4., 10.])
df2 = df.assign(a_mins_since_trade=[100., 101., 102., 103., 104.], b_mins_since_trade=[200., 201., 202., 203., 204.])
o2 = R.relabel_roles(df2)
chk("a stem in BOTH forms keeps both pairs (a_/b_mins_since_trade and mins_since_trade_a/_b): 4 columns, none overwritten",
    o2.slot1_mins_since_trade.tolist() == [200., 101., 102., 103., 204.] and o2.slot2_mins_since_trade.tolist() == [100., 201., 202., 203., 104.]
    and o2.slot1_mins_since_trade_sfx.tolist() == [6., 2., 3., 4., 10.] and o2.slot2_mins_since_trade_sfx.tolist() == [1., 7., 8., 9., 5.])
chk("one output column per input column (a/b pairs merge two into two), nothing lost: output count = input count + 1 (roles_same_dir)", o2.shape[1] == df2.shape[1] + 1)
chk("w_a becomes the slot-1 leg's weight: slot1_w = 0.6, 0.4, 0.55, 0.55, 0.5 (1 - w_a where slot 1 is B)", np.allclose(o.slot1_w, [0.6, 0.4, 0.55, 0.55, 0.5]) and "slot2_w" not in o.columns)
chk("no w_a or *_a / *_b suffix column left", not [c for c in o.columns if c == "w_a" or c.endswith(("_a", "_b"))])
da, db = R.directions(df.z, df.beta)
chk("coin-based vol_ratio_2d: reciprocal on swapped rows 0 and 4 only", np.allclose(o.vol_ratio_2d, [0.5, 2., 2., 2., 0.25]))
chk("coin-based liq_logratio_7d and coin_reach_shrunk_diff: negated on swapped rows 0 and 4 only", np.allclose(o.liq_logratio_7d, [-0.5, 0.5, 0.5, 0.5, 1.0]) and np.allclose(o.coin_reach_shrunk_diff, [-0.1, 0.1, 0.1, 0.1, 0.2]))
chk("spread-based column (beta_col) stays in A / B order on every row", o.beta_col.tolist() == df.beta_col.tolist())
chk("directions match the hand table: dir_a = -1,+1,-1,+1,-1; dir_b = +1,-1,-1,+1,+1", da.tolist() == [-1., 1., -1., 1., -1.] and db.tolist() == [1., -1., -1., 1., 1.])


# ---- every LIVE pair column of the v1 pair list (+ the 19 G10 columns), by class and naming form, with the defining line (planner ruling 2026-12-10, two classes)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_source_check as L
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "dataset"))
import master_g10 as GC
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
d = pd.read_csv(os.path.join(ROOT, "docs", "release_v1", "partz_v1_pair.csv"), usecols=["column", "file"])
rows = [(f, c) for f, c in zip(d.file, d.column) if L.rule(f, c)[0] == L.LIVE]
n_rows = len(rows)
cols = {c for _, c in rows}
S = cols | set(GC.COLS)
file_of = {c: f for f, c in rows}


def cite(path, needle):
    for i, line in enumerate(open(os.path.join(ROOT, path)).read().splitlines(), 1):
        if needle in line:
            return f"{path}:{i}"
    raise AssertionError(f"needle not found in {path}: {needle}")


DICT = "docs/DATASET_DICTIONARY.md"
G2, G2B, G3, G4, G5, G9 = ("research/dataset/master_g2.py", "research/dataset/master_g2b.py", "research/dataset/master_g3.py", "research/dataset/master_g4.py", "research/dataset/master_g5.py", "research/dataset/master_g9a.py")
# (names, class, action, defining line)
T = [
 ({"vol_ratio_2d", "vol_ratio_7d"}, "1 coin-based", "reciprocal when slot 1 is B", cite(G2, "vol_ratio_2d, vol_ratio_7d  sd(30m returns of A)")),
 ({"liq_logratio_7d", "liq_logratio_30d"}, "1 coin-based", "negate when slot 1 is B", cite(G4, 'o["liq_logratio_7d"] = np.log(Ga')),
 ({"coin_reach_shrunk_diff"}, "1 coin-based", "negate when slot 1 is B", cite(G3, 'G["coin_reach_shrunk_diff"] = (G.a_coin_reach_shrunk - G.b_coin_reach_shrunk)')),
 ({"z", "d", "threshold"}, "2 spread-based", "stays A / B order", cite(DICT, "| z, threshold, d |")),
 ({"beta", "alpha", "mu", "sigma", "r2"}, "2 spread-based", "stays A / B order", cite(DICT, "| beta, alpha, mu, sigma, r2 |")),
 ({"beta_stab", "vol_48"}, "2 spread-based", "stays A / B order", cite(DICT, "| beta_stab, vol_48,")),
 ({"abs_beta", "sign_beta", "beta_chg_24h", "beta_chg_7d", "neutrality"}, "2 spread-based", "stays A / B order", cite(G2, "beta, abs_beta, sign_beta   the entry-geometry beta")),
 ({"crossings_7d", "halflife_h", "phi_7d", "vratio", "vol_slope", "sandwich"}, "2 spread-based", "stays A / B order", cite(G2, "crossings_7d       number of sign changes of the standardised spread w")),
 ({"sigma_sym", "z_sym", "z_ratio", "threshold_sym", "trig_sym"}, "2 spread-based", "stays A / B order", cite(G2B, "SWAP REQUIREMENT")),
 ({"ps_realized_var", "ps_efficiency", "ps_max_step", "ps_max_step_min", "ps_mins_since_big_step", "ps_drawdown"}, "2 spread-based", "stays A / B order", cite(G5, "P = (la - beta[:, None] * lb - alpha[:, None] - mu[:, None]) / sg[:, None]")),
 (set(GC.COLS) - {c for c in GC.COLS if c[:2] in ("a_", "b_")}, "2 spread-based", "stays A / B order", cite("research/dataset/master_g10.py", "beta_96, beta_336, beta_672   the entry beta")),
 ({"r2_2d", "r2_7d", "corr_30m_2d", "corr_30m_7d", "corr_1m_24h", "n_1m_24h", "both_traded_share_24h", "g2_nan_1m", "seg_bars"}, "symmetric", "passes through (unchanged by a leg swap)", cite(G2, "Swapping A and B: r2, corr_*")),
 ({"bars_into_segment"}, "symmetric", "passes through (position in the segment)", cite(DICT, "| seg_start_bar, seg_end_bar, bars_into_segment |")),
 ({"global_reach_asof", "days_since_last_trigger", "n_prev_resolved", "n_prev_triggers", "triggers_last_7d", "last1_reach", "last2_reach", "last3_reach", "last4_reach", "last5_reach", "last5_mean",
   "prev_mean_minutes_to_mu", "prev_reach_raw", "prev_reach_shrunk"}, "symmetric", "passes through (the pair's own event history)", cite(G3, "days_since_last_trigger  (T_i - T of the previous event")),
 ({"sess_us", "sess_europe", "sess_asia", "hour_cos", "hour_sin", "weekend", "mins_since_top_hour"}, "symmetric", "passes through (time of day)", cite(G4, "Time (on t0): utc_hour")),
 ({c for c in cols if file_of.get(c) == "g9a.parquet"}, "symmetric", "passes through (market-level, identical for every event of a bar)", cite(DICT, "## G9a Market regime")),
 ({c for c in cols if file_of.get(c) == "g5_net.parquet"}, "symmetric", "passes through (G5 net = wA x_A + wB x_B is swap-invariant)", cite("research/dataset/master_tests_g5.py", "net(x_A, x_B, wA) = net(x_B, x_A, 1 - wA)")),
 ({c for c in cols if file_of.get(c) == "g6_net.parquet"}, "symmetric", "passes through (G6 net is weighted with G5's w_a, same swap-invariant form)", cite(DICT, "(weighted with G5's w_a)")),
]
cls_of = {}
for names, cl, act, ln in T:
    for c in names:
        assert c in S, f"classification names a column that is not an input: {c}"
        assert c not in cls_of, f"column classified twice: {c}"
        cls_of[c] = (cl, act, ln)
used = set()
forms = {"prefix a_/b_ pair": [], "prefix d_ (a - b)": [], "suffix _a/_b pair": [], "w_a (one-sided)": []}
for c in sorted(S):
    if c.startswith("a_") and "b_" + c[2:] in S:
        forms["prefix a_/b_ pair"].append(c[2:]); used |= {c, "b_" + c[2:]}
for c in sorted(S):
    if c.startswith("d_"):
        assert "a_" + c[2:] in S and "b_" + c[2:] in S, f"d_ column without a_/b_ partners: {c}"
        forms["prefix d_ (a - b)"].append(c[2:]); used.add(c)
for c in sorted(S):
    if c.endswith("_a") and c[:-2] + "_b" in S:
        forms["suffix _a/_b pair"].append(c[:-2]); used |= {c, c[:-2] + "_b"}
if "w_a" in S:
    forms["w_a (one-sided)"].append("w_a"); used.add("w_a")
act = {"prefix a_/b_ pair": "slot1_<x> / slot2_<x> (long leg first; A, B kept on beta < 0 rows)", "prefix d_ (a - b)": "d_<x> = slot1 - slot2 (sign flips when slot 1 is B)", "suffix _a/_b pair": "slot1_<x> / slot2_<x>",
       "w_a (one-sided)": "slot1_w = slot-1 leg's weight (w_a, or 1 - w_a when slot 1 is B; wB = 1 - wA, master_g5_run.py line 128)"}
n_distinct = len(cols)
print(f"[RELABEL] the v1 pair list has {n_rows} LIVE (file, column) rows = {n_distinct} distinct names (beta and beta_stab are in both events and g2); + {len(GC.COLS)} G10 columns = {len(S)} inputs before the near-copy rule", flush=True)
print("[RELABEL] LEG columns (relabelled by role):", flush=True)
for k, v in forms.items():
    print(f"[RELABEL]   {k}: {len(v)} stems = {len(v) * (2 if k in ('prefix a_/b_ pair', 'suffix _a/_b pair') else 1)} columns -> {act[k]}", flush=True)
    print("[RELABEL]       " + ", ".join(v), flush=True)
print("[RELABEL] PAIR columns, one line each: class | action | column | defining line", flush=True)
for c in sorted(S - used):
    assert c in cls_of, f"pair column with no classification: {c}"
    cl, a, ln = cls_of[c]
    print(f"[RELABEL]   {cl:<14} | {a:<62} | {c:<28} | {ln}", flush=True)
rest = sorted(S - used)
cnt = {}
for c in rest:
    cnt[cls_of[c][0]] = cnt.get(cls_of[c][0], 0) + 1
print(f"[RELABEL] pair columns by class: {cnt}", flush=True)
chk("every LIVE column is a leg column or is classified with a cited line", all(c in used or c in cls_of for c in S))
chk("every classified column is a pair column (not a leg form)", all(c in S - used for c in cls_of))
chk("the code lists the coin-based swaps exactly as the classification says", set(R.COIN_RECIP) == {"vol_ratio_2d", "vol_ratio_7d"} and set(R.COIN_NEG) == {"liq_logratio_7d", "liq_logratio_30d", "coin_reach_shrunk_diff"})
sys.exit(1 if fails else 0)
