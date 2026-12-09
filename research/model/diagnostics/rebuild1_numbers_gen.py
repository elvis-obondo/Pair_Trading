"""HL-REBUILD1 Part B: writes the NUMBERS.md section text. Every figure is copied or parsed from the saved logs of the run (the S3 copies, saved under research/model/logs/rebuild1_v2/); nothing is typed into a template string.
    python -u research/model/diagnostics/rebuild1_numbers_gen.py > research/model/diagnostics/rebuild1_numbers_gen.log
Reads: logs/rebuild1_v2/rebuild1_resume_run.log (the resumed run), work/rebuild1_finish.log, work/rebuild1_r1.log, work/rebuild1_midbars.log, work/test_status.json, work/out/{search,vault}/MANIFEST.json,
stage_logs/master_tests_g*.log, stage_logs/master_release_checks.log, stage_logs/master_coin.log, research/model/diagnostics/rebuild1_sizing.log, research/model/logs/rebuild1_launch6_run.log (launch 6's own run log). Writes research/dislocation_model/logs/rebuild1_numbers_section.md
(appending it to NUMBERS.md is a separate, checked step)."""
import hashlib, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
LG = os.path.join(MODEL, "logs", "rebuild1_v2")
OUT = os.path.join(os.path.dirname(MODEL), "dislocation_model", "logs", "rebuild1_numbers_section.md")


def rd(p):
    return open(p).read().splitlines()


def sha12(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


run, l6 = rd(f"{LG}/rebuild1_resume_run.log"), rd(os.path.join(MODEL, "logs", "rebuild1_launch6_run.log"))
fin, r1, mb = rd(f"{LG}/work/rebuild1_finish.log"), rd(f"{LG}/work/rebuild1_r1.log"), rd(f"{LG}/work/rebuild1_midbars.log")
rel = rd(f"{LG}/stage_logs/master_release_checks.log")
st = json.load(open(f"{LG}/work/test_status.json"))
man = {s: json.load(open(f"{LG}/work/out/{s}/MANIFEST.json")) for s in ("search", "vault")}
out = []
w = out.append
find = lambda ls, pat: [l for l in ls if re.search(pat, l)]  # noqa: E731
one = lambda ls, pat: (lambda r: (r[0] if len(r) == 1 else (_ for _ in ()).throw(AssertionError(f"{pat}: {len(r)} lines"))))(find(ls, pat))  # noqa: E731

w("## [HL-REBUILD1 Part B] Events, labels and G2..G9a inputs rebuilt on real mids (v2 search, v2_vault; DESCRIPTIVE ONLY: decides nothing)")
w("")
w(f"Scripts: research/model/rebuild1_run.sh (the chain), rebuild1_midbars.py, rebuild1_prep.py, rebuild1_r1.py, rebuild1_finish.py, rebuild1_instance.patch, aws_rebuild1_resume_userdata.sh; rules research/model/rebuild1_rules.md. "
  f"Logs (S3 copies, saved in research/model/logs/rebuild1_v2/): resumed run log sha256 {sha12(f'{LG}/rebuild1_resume_run.log')}, finish log sha256 {sha12(f'{LG}/work/rebuild1_finish.log')}, launch 6's run log sha256 {sha12(os.path.join(MODEL, 'logs', 'rebuild1_launch6_run.log'))}. "
  "This section: rebuild1_numbers_gen.py.")
w("")
w("### The run (parsed from the logs)")
w("```")
for pat in (r"^\[RB1-RESUME\] start", r"R1: ", r"done s_events", r"done s_g8", r"FAILED"):
    for l in find(l6, pat)[:3]:
        w("launch 6: " + l[:260])
for l in run:
    if re.search(r"\[RB1-RESUME\] (start|rebuild1_run\.sh exit|finalize)|done (t_|r_|finish)|TEST FAILED|test status|ALL DONE|replaced ", l):
        w("resume: " + l[:260])
w("```")
w("")
w("### Input-group tests (TEST_STATUS.json; a failing test is logged and does not stop the run)")
w("| group | status | exit code | last log line |")
w("|---|---|---|---|")
for k in sorted(st):
    w(f"| {k} | {st[k]['status']} | {st[k]['exit_code']} | {st[k]['last_lines'][-1][:150]} |")
w("")
w("t_g5 detail (master_tests_g5.log, this run):")
w("```")
g5 = rd(f"{LG}/stage_logs/master_tests_g5.log")
for l in g5:
    if re.match(r"\[G5 (INVARIANTS|SWAP|INDEP)\]", l) or l.startswith("AssertionError"):
        w(l[:260])
w("```")
w("Other tests (last line of each stage log): " + "; ".join(f"{t}: {rd(f'{LG}/stage_logs/master_tests_{t}.log')[-1][:60]}" for t in ("g2", "g2b", "g3", "g4", "g6", "g7", "g8", "g9a")))
w("")
w("### Receipts")
w("```")
coin_log = rd(f"{LG}/stage_logs/master_coin.log")
for l in find(r1, r"RECEIPT R1|max scaled difference") + find(fin, r"bar directory unchanged|^\[MIDBARS\]") + find(mb, r"R7|R5|RECEIPT")[:6] + find(rel, r"^\[(RELEASE CHECKS|REWALK pair|REWALK coin|INV )") + find(coin_log, r"^\[REPRODUCE build 4\]"):
    w(l[:300])
w("```")
w("")
w("### Counts, the 2026-07-08 drop and the split (finish log, copied)")
w("```")
i = next(k for k, l in enumerate(fin) if "===== PAIR UNIT" in l)
j = next(k for k, l in enumerate(fin) if "v1 search-period pair events" in l)
for l in fin[i:j]:
    w(l[:320])
for l in fin[j:]:
    if l.startswith("[FINISH]"):
        w(l[:320])
w("```")
sz = rd(os.path.join(HERE, "rebuild1_sizing.log"))
w("Note on the two 'v1 search-period ... involved the 9 dropped coins' lines above: they are Part A's counts (rebuild1_sizing.log) over the 11 lost coins, " + re.search(r"lost 11: (\[.*?\])", one(sz, r"lost 11:")).group(1) + " (the 9 with no mids, plus BTC and ETH, which are factors, not pair members); the finish.py label said '9' (fixed in the source for later runs, the number is unchanged).")
w("")
w("### What was uploaded (MANIFEST.json of each prefix)")
w("| prefix | files | GB | built | input_group_tests |")
w("|---|---|---|---|---|")
for s, pfx in (("search", "master/versions/v2"), ("vault", "master/versions/v2_vault")):
    m = man[s]
    w(f"| {pfx} | {len(m['files'])} | {sum(v['bytes'] for v in m['files'].values()) / 1e9:.2f} | {m['built']} | " + ", ".join(f"{k} {v['status']}" for k, v in m["input_group_tests"].items()) + " |")
w("")
w("Vault: written by position, never read for a value; no vault outcome was printed (finish log last check line above).")
open(OUT, "w").write("\n".join(out) + "\n")
print(f"[REB1-NUM] read {LG} ({len(run)} resume lines, {len(fin)} finish lines), wrote {OUT} ({len(out)} lines)")
