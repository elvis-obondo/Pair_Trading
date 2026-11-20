"""HL-TARGET2 status table: counts of every status by period, month and tier, plus the gap_flag shares, read from the two written label files.
Reads ONLY these columns: event_id, side, month, tier, test, status, gap_flag, gap_flag_union, n_filled. No label, gross, exit minute or any y-related column is opened (the vault file included).
Statuses (build): 0 ok, 1 no_entry_mid, 2 no_exit_mid, 3 no_exit_mid_cap, 4 no_spread.
"""
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
S2 = os.path.join(os.path.dirname(HERE), "logs", "s2") + os.sep
COLS = ["event_id", "side", "month", "tier", "test", "status", "gap_flag", "gap_flag_union", "n_filled"]
NAMES = {0: "ok", 1: "no_entry_mid", 2: "no_exit_mid", 3: "no_exit_mid_cap", 4: "no_spread"}
S = pd.concat([pd.read_parquet(S2 + "s2_labels_search.parquet", columns=COLS), pd.read_parquet(S2 + "s2_labels_vault.parquet", columns=COLS)], ignore_index=True)
assert S["event_id"].is_unique and len(S) == 5378429 + 1280088


def line(d):
    n = len(d)
    c = d["status"].value_counts()
    cells = ", ".join(f"{NAMES[k]} {int(c.get(k, 0)):,} ({100 * c.get(k, 0) / n:.2f}%)" for k in NAMES)
    ent = d["status"] != 1
    return f"n {n:,}; {cells}; gap_flag per-leg {int(d['gap_flag'].sum()):,} ({100 * d['gap_flag'].sum() / n:.2f}% of n, {100 * d['gap_flag'].sum() / max(int(ent.sum()), 1):.2f}% of with-entry); union {int(d['gap_flag_union'].sum()):,}"


P = [("search ALL", S["side"] == 0), ("search test months", S["test"]), ("search other months (training / fold 0)", (S["side"] == 0) & ~S["test"]), ("vault", S["side"] == 1)]
print("[STATUS] ===== by period =====")
for nm, m in P:
    print(f"[STATUS] {nm}: {line(S[m])}")
print("[STATUS] ===== by month (search | vault) =====")
for mth in sorted(S["month"].unique()):
    for sd, sn in ((0, "search"), (1, "vault")):
        m = (S["month"] == mth) & (S["side"] == sd)
        if m.any():
            print(f"[STATUS] {mth} {sn}{' (test)' if S.loc[m, 'test'].all() else (' (part test)' if S.loc[m, 'test'].any() else '')}: {line(S[m])}")
print("[STATUS] ===== by tier =====")
for tr in ["least liquid third", "middle third", "most liquid third", "no tier"]:
    for nm, m in P[1:]:
        mm = m & (S["tier"] == tr)
        if mm.any():
            print(f"[STATUS] {nm} | {tr}: {line(S[mm])}")
t = S[S["test"]]
print(f"[STATUS] TEST MONTHS usable (status ok): {int((t['status'] == 0).sum()):,} of {len(t):,} ({100 * (t['status'] == 0).mean():.2f}%); lost: " + ", ".join(f"{NAMES[k]} {int((t['status'] == k).sum()):,}" for k in (1, 2, 3, 4)))
tr_ = S[(S["side"] == 0) & ~S["test"]]
print(f"[STATUS] TRAINING-SIDE (search, not test months) usable: {int((tr_['status'] == 0).sum()):,} of {len(tr_):,} ({100 * (tr_['status'] == 0).mean():.2f}%)")
v = S[S["side"] == 1]
print(f"[STATUS] VAULT usable: {int((v['status'] == 0).sum()):,} of {len(v):,} ({100 * (v['status'] == 0).mean():.2f}%)")
