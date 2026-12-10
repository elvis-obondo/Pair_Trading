"""Tests for prob1_matrix.py (laptop, synthetic data, no S3). Usage: python prob1_matrix_test.py > ../logs/prob1/prob1_matrix_test.log ; exit code 0 = all PASS."""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import rankdata, spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import prob1_matrix as PM  # noqa: E402
import harness as H  # noqa: E402

FAIL = []


def check(name, ok, detail=""):
    print(f"[PROB1T] {'PASS' if ok else 'FAIL'} {name} {detail}")
    if not ok:
        FAIL.append(name)


rng = np.random.default_rng(0)

# 1. fold rows: the boundary rule t0 + 10 h <= boundary, at the nanosecond
S = pd.Timestamp("2026-06-01")
Vs = S - pd.DateOffset(months=2)
ns = pd.Timedelta(1, "ns")
t0 = np.array([x.to_datetime64() for x in sorted([Vs - PM.GAP - ns, Vs - PM.GAP, Vs - PM.GAP + ns, Vs, Vs + pd.Timedelta(hours=1), S - PM.GAP - ns, S - PM.GAP, S - PM.GAP + ns, S - ns, S, S + pd.Timedelta(days=3)])], dtype="datetime64[ns]")   # to_datetime64 keeps the nanoseconds
f = PM.fold_ranges(t0, S)
tr = t0[f["train"][0]:f["train"][1]]
va = t0[f["val"][0]:f["val"][1]]
check("train keeps t0 <= Vs - 10 h and drops the next one", pd.Timestamp(tr.max()) == Vs - PM.GAP and f["n_train"] == 2, f"n_train {f['n_train']}")
check("gap rows between train and validation are counted", f["n_train_gap"] == 1, f"{f['n_train_gap']}")
check("validation starts at Vs", pd.Timestamp(va.min()) == Vs, str(va.min()))
check("validation keeps t0 <= S - 10 h", pd.Timestamp(va.max()) == S - PM.GAP, str(va.max()))
check("gap rows before test counted (S-10h+1ns, S-1ns)", f["n_val_gap"] == 2 and pd.Timestamp(t0[f["test"][0]]) == S, f"{f['n_val_gap']}")
check("no train row's window crosses Vs, no validation row's window crosses S", all(pd.Timestamp(x) + PM.GAP <= Vs for x in tr) and all(pd.Timestamp(x) + PM.GAP <= S for x in va))
check("refit rows = all events with t0 <= S - 10 h (gap events between train and validation stay in)", f["n_refit"] == int((t0 <= (S - PM.GAP).to_datetime64()).sum()) == f["n_train"] + f["n_train_gap"] + f["n_val"])

# 2. degenerate rule equals the harness rule
df = pd.DataFrame({"allnan": [np.nan] * 6, "const": [1.0] * 6, "constnan": [2.0, np.nan, 2.0, 2.0, np.nan, 2.0], "two": [1.0, 2.0] * 3, "infconst": [np.inf] * 6, "infone": [np.inf, 1.0, np.inf, 1.0, np.inf, 1.0], "ok": np.arange(6.0)})
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    _, dropped = H.drop_degenerate_for_fold(df, list(df.columns))
mine = [c for c in df.columns if PM.degenerate_1d(df[c].to_numpy(np.float32))]
check("degenerate_1d equals harness.drop_degenerate_for_fold", sorted(mine) == sorted(dropped), f"{sorted(mine)}")

# 3. masked Spearman equals a brute-force pairwise definition; equals scipy on complete data
A = rng.normal(size=(400, 6)).astype(np.float32)
A[:, 1] = A[:, 0] * 2 + rng.normal(0, 0.05, 400)
A[:, 2] = np.round(A[:, 2], 1)
A[rng.random(400) < 0.3, 3] = np.nan
A[rng.random(400) < 0.2, 4] = np.nan
A[:, 4] = np.where(np.isnan(A[:, 4]), np.nan, A[:, 4] + 0.5 * np.nan_to_num(A[:, 3]))
C = PM.spearman_masked(A)
worst = 0.0
for i in range(6):
    for j in range(6):
        mi, mj = ~np.isnan(A[:, i]), ~np.isnan(A[:, j])
        ri, rj = np.full(400, np.nan), np.full(400, np.nan)
        ri[mi], rj[mj] = rankdata(A[mi, i]), rankdata(A[mj, j])
        both = mi & mj
        worst = max(worst, abs(C[i, j] - np.corrcoef(ri[both], rj[both])[0, 1]))
check("spearman_masked equals the brute-force pairwise definition (NaNs, ties)", worst < 1e-9, f"max abs diff {worst:.2e}")
Bc = rng.normal(size=(300, 4)).astype(np.float32)
Bc[:, 1] += Bc[:, 0]
Cc = PM.spearman_masked(Bc)
check("spearman_masked equals scipy.spearmanr on complete data", max(abs(Cc[i, j] - spearmanr(Bc[:, i], Bc[:, j])[0]) for i in range(4) for j in range(4)) < 1e-9)

# 4. greedy keep-first rule
Cm = np.array([[1, .99, .5, .2], [.99, 1, .99, .2], [.5, .99, 1, .2], [.2, .2, .2, 1]], float)
keep, hits = PM.greedy_keep(Cm, 0.98)
check("chain a~b, b~c (a !~ c): keeps a and c, drops b (b was dropped, so it does not remove c)", list(keep) == [True, False, True, True], f"{list(keep)}")
Cr = np.corrcoef(rng.normal(size=(200, 30)), rowvar=False)
Cr[3, 7] = Cr[7, 3] = 0.995
Cr[3, 9] = Cr[9, 3] = -0.99
keep, hits = PM.greedy_keep(Cr, 0.98)
kept = np.flatnonzero(keep)
check("no kept pair exceeds the threshold and the first listed of a pair is kept", all(abs(Cr[i, j]) <= 0.98 for i in kept for j in kept if i != j) and keep[3] and not keep[7] and not keep[9], f"dropped {list(np.flatnonzero(~keep))}")
sk = np.array([False, False, True, False])
keep2, _ = PM.greedy_keep(Cm, 0.98, skip=sk)
check("a skipped (constant) column is never dropped and never anchors a drop", keep2[2] and list(keep2) == [True, False, True, True], f"{list(keep2)}")

# 5. near-copy list uses only the 2025-06 .. 2025-09 rows (poison test: change every later row)
n = 3000
tt = (pd.Timestamp("2025-06-01") + pd.to_timedelta(np.sort(rng.uniform(0, 300 * 86400, n)), unit="s")).values.astype("datetime64[ns]")
X5 = rng.normal(size=(n, 5)).astype(np.float32)
X5[:, 1] = X5[:, 0] + rng.normal(0, 0.01, n)
rel = pd.DataFrame(X5, columns=list("pqrst"))
sink = lambda m: None
k1, h1, nr = PM.near_copy_drop(rel, tt, sink)
late = np.searchsorted(tt, np.datetime64(PM.NEARCOPY_END))
rel2 = rel.copy()
rel2.iloc[late:, :] = rng.normal(size=(n - late, 5)).astype(np.float32)
rel2.iloc[late:, 3] = rel2.iloc[late:, 2]        # a perfect copy that exists only after the window
k2, h2, _ = PM.near_copy_drop(rel2, tt, sink)
check("near-copy list ignores rows at or after 2025-10-01 (poisoned)", list(k1) == list(k2) and not k1[1] and k1[0], f"kept {list(k1)}, rows {nr}")

# 6. dictionary order and the LIVE list
live = PM.live_columns()
g10 = ["a_g10_x", "b_g10_x", "g10_beta_96"]
idx = PM.dictionary_index(live, g10)
check("678 LIVE (file, column) rows, 676 distinct names", len(live) == 678 and len({c for _f, c in live}) == 676, f"{len(live)} / {len({c for _f, c in live})}")
check("beta and beta_stab are in events and g2; z in events", {("events", "beta"), ("g2", "beta"), ("events", "beta_stab"), ("g2", "beta_stab"), ("events", "z")} <= set(live))
check("no CHANGED or NODE column is read (every live row passes rule())", all(PM.L.rule(f + ".parquet", c)[0] == PM.L.LIVE for f, c in live))
check("slot columns take the position of their first source; G10 follows; roles_same_dir is last", PM.dict_key("slot1_g10_x", idx) == 10 ** 6 and PM.dict_key("slot2_g10_x", idx) == 10 ** 6 and PM.dict_key("roles_same_dir", idx) > PM.dict_key("g10_beta_96", idx)
      and PM.dict_key("slot1_w", idx) == idx["w_a"] and PM.dict_key("slot1_mins_since_trade", idx) == min(idx["a_mins_since_trade"], idx["b_mins_since_trade"], idx["mins_since_trade_a"], idx["mins_since_trade_b"])
      and PM.dict_key("slot1_mins_since_trade_sfx", idx) == min(idx["mins_since_trade_a"], idx["mins_since_trade_b"]))

print(f"[PROB1T] {'ALL PASS' if not FAIL else 'FAILED: ' + ', '.join(FAIL)}")
sys.exit(1 if FAIL else 0)
