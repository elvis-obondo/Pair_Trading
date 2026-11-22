"""HL-TARGET2 step C: writes the NUMBERS.md section text. Every figure is copied or computed here from saved files; nothing is typed into a template string.
    python -u research/model/diagnostics/s2c_numbers_gen.py > research/model/diagnostics/s2c_numbers_gen.log
Reads: logs/s2c/fold{0..7}_done.json and _grid.json, diagnostics/s2c_readout.log, diagnostics/s2c_spot_cost.log, logs/s2c_gate_fold0_aws.log, logs/s2c_run_folds1-7_aws.log.
Writes: research/dislocation_model/logs/s2c_numbers_section.md (the section; appending it to NUMBERS.md is a separate, checked step)."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
LOGS = os.path.join(MODEL, "logs")
OUT = os.path.join(os.path.dirname(MODEL), "dislocation_model", "logs", "s2c_numbers_section.md")


def lines(p):
    return open(p).read().splitlines()


def find(ls, pat):
    m = [l for l in ls if re.search(pat, l)]
    assert m, pat
    return m


ro = lines(os.path.join(HERE, "s2c_readout.log"))
cost = lines(os.path.join(HERE, "s2c_spot_cost.log"))
run = lines(os.path.join(LOGS, "s2c_run_folds1-7_aws.log"))
gate = lines(os.path.join(LOGS, "s2c_gate_fold0_aws.log"))
strip = lambda l: l.replace("[S2C-READ] ", "", 1)  # noqa: E731

out = []
w = out.append
w("## [HL-TARGET2 step C] Penalised linear refit on y_taker (L1 / elastic net, squared loss), walk-forward test folds 1-7 (DESCRIPTIVE ONLY: decides nothing)")
w("")
w("Scripts: research/model/diagnostics/s2c_refit.py (run, AWS), s2c_lib.py, s2c_readout.py (readout), s2c_spot_cost.py, s2c_numbers_gen.py (this section). Rules: research/model/s2c_rules.md. "
  "Logs: research/model/logs/s2c_gate_fold0_aws.log (fold 0), research/model/logs/s2c_run_folds1-7_aws.log, research/model/diagnostics/s2c_readout.log, s2c_spot_cost.log. Vault not opened.")
w("")
w("### Run receipts (from the logs)")
w("```")
for l in find(run, r"instance id|payload sha256|label file .*sha256|ALL DONE|all requested folds done")[:6]:
    w(l)
w(find(gate, r"instance id")[0] + "   <- fold-0 gate")
w(find(gate, r"fold 0: DONE")[0])
for l in cost:
    w(l)
w("```")
w("")
w("### Per fold (from fold{k}_done.json and fold{k}_grid.json)")
w("| fold | labelled train / val / test | selected (l1_ratio, lam_idx) | selected fit converged | validation top-10% mean (bp) | fits not converged of 16 | CD seconds (selection) | refit converged | refit sweeps | refit KKT | refit non-zeros | fold seconds |")
w("|---|---|---|---|---|---|---|---|---|---|---|---|")
for k in range(8):
    d = json.load(open(os.path.join(LOGS, "s2c", f"fold{k}_done.json")))
    g = json.load(open(os.path.join(LOGS, "s2c", f"fold{k}_grid.json")))
    s = g["selected"]
    f = next(f for f in g["fits"] if f["a"] == s["a"] and f["i"] == s["i"])
    r = d["refit"]
    w(f"| {k}{' (not a scored test fold)' if k == 0 else ''} | {d['rows']['train_ok']:,} / {d['rows']['val_ok']:,} / {d['rows']['test_ok']:,} | ({s['a']}, {s['i']}) | {f['converged']} | {s['val_top']:+.2f} | "
      f"{d['n_fits_not_converged']} | {d['cd_seconds']['selection']} | {r['converged']} | {r['sweeps']} | {r['kkt']:.2e} | {r['n_nonzero']} | {d['seconds']} |")
w("")
w("### Readout (copied from s2c_readout.log; test folds 1-7; 3 groups, no correction)")
w("```")
i0 = next(i for i, l in enumerate(ro) if "BANNER" in l)
i1 = next(i for i, l in enumerate(ro) if "TOP 25 WEIGHTS" in l)
for l in ro[i0:i1]:
    if re.match(r"\[S2C-READ\] fold [1-7]: rows", l):
        continue
    w(strip(l))
w("```")
w("")
w("### Top 10 weights by mean |w| (standardised scale; each fold's own refit; copied from the log)")
w("```")
for l in ro[i1 + 1:i1 + 11]:
    w(strip(l))
w("```")
w("")
w("Caveats (from the readout log): " + strip(find(ro, r"CAVEATS")[0]).replace("CAVEATS: ", ""))
open(OUT, "w").write("\n".join(out) + "\n")
print(f"[S2C-NUMBERS] wrote {OUT}: {len(out)} lines")
print("\n".join(out))
