"""HL-BETAWIN1 diagnostic (NOT RUN YET): why did b14d's t_g2 label poison test fail?  Brief: b14d stopped at master_tests.py line 147 ("the path at t = 0 unchanged: False").

    cd /root/Pair_Trading && PYTHONPATH=research python -u research/model/diagnostics/betawin1_poison_collision.py > $REBUILD1_WORK/betawin1_poison_collision.log

Hypothesis (not verified): master_tests.test_poison overwrites, in ONE shared copy per coin, the 1-minute series for the 699 minutes after each sampled event's entry minute T (T = entry_time + 29 min).
If another sampled event of the same coin has its own t = 0 minute inside that span, its t = 0 path value is overwritten too, so path[:,0] changes although the labels are fine.
This script replays master_tests.main() up to and including test_poison (same seed, same call order, so the same 100 sampled events), and wraps L.paths_for to look at the two calls the label part makes:
  call 1 (base): the sampled events `sub`; the script lists, per event, every other sampled event of the same coin whose poison span [T_k + 1, T_k + 699] contains this event's T (the 'victims');
  call 2 (poisoned): the script lists the events whose path[:,0] changed (> 1e-9, NaN as 0, as in the test) and compares the two sets.
It prints counts and event ids only (search-period events; no outcome is read: only t = 0 path values are compared). The test's own assertion still fires at the end (caught and printed).
Verdict line: HYPOTHESIS CONFIRMED if the set of events whose t = 0 changed equals the victim set (and is not empty); otherwise NOT CONFIRMED with the two set differences.
No fix, no write, no S3.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [os.path.join(ROOT, "research"), os.path.join(ROOT, "research", "dataset"), os.path.join(ROOT, "research", "dislocation_model")]
import master_tests as T  # noqa: E402  (seed 20261024 is set at import, as in the chain)

state = {"n": 0}


def victims_of(sub):
    ev = []
    for _, r in sub.iterrows():
        Tm = np.datetime64(r.entry_time, "m") + np.timedelta64(29, "m")
        ev.append((int(r.event_id), r.ticker_a, r.ticker_b, Tm))
    out = {}
    for i, (ei, a, b, ti) in enumerate(ev):
        for k, (ek, a2, b2, tk) in enumerate(ev):
            if i == k:
                continue
            shared = {a, b} & {a2, b2}
            gap = int((ti - tk) / np.timedelta64(1, "m"))
            if shared and 1 <= gap <= 699:
                out.setdefault(ei, []).append((ek, sorted(shared), gap))
    return out


def wrapped(sub, *a, **k):
    P = orig(sub, *a, **k)
    state["n"] += 1
    if state["n"] == 1:
        state["sub"], state["base"] = sub.copy(), np.array(P, copy=True)
        state["vict"] = victims_of(sub)
        print(f"[COLLIDE] label part: {len(sub)} sampled events; events whose t = 0 minute lies inside another sampled event's poison span (same coin, 1 <= T_j - T_k <= 699 min): {len(state['vict'])}")
        for ei, lst in sorted(state["vict"].items()):
            print(f"  event {ei}: inside the span of " + "; ".join(f"event {ek} (coin {'/'.join(c)}, {g} min later)" for ek, c, g in lst))
    elif state["n"] == 2:
        base = state["base"]
        ch = np.abs(np.nan_to_num(np.asarray(P)[:, 0], nan=0.0) - np.nan_to_num(base[:, 0], nan=0.0)) > 1e-9
        ids = state["sub"].event_id.to_numpy()
        changed = {int(i) for i in ids[ch]}
        vict = set(state["vict"])
        print(f"[COLLIDE] events whose path at t = 0 changed after the poison: {len(changed)}: {sorted(changed)}")
        print(f"[COLLIDE] changed but NOT a victim: {sorted(changed - vict)}; victim but NOT changed: {sorted(vict - changed)}")
        print("[COLLIDE] VERDICT: " + ("HYPOTHESIS CONFIRMED (changed == victims, non-empty)" if changed == vict and changed else "NOT CONFIRMED"))
    return P


orig = T.L.paths_for
T.L.paths_for = wrapped


def main():
    T.setup()
    E = T.G.E
    T.test_known()
    T.test_swap(E)
    T.test_flip(E)
    try:
        T.test_poison(E)
    except AssertionError as e:
        print(f"[COLLIDE] the test's own assertion fired as in the run: AssertionError {e}")
    assert "vault_loader" not in sys.modules


if __name__ == "__main__":
    main()
