"""HL-BETAWIN1: print the NUMBERS.md section for one set from the logs of its run, and put it in research/dislocation_model/NUMBERS.md (replacing the same section if present).

    python research/model/diagnostics/betawin1_numbers.py b7d|b14d

Reads only saved logs under research/model/logs/betawin1/<set>/ (copied from s3://pair-trading-hl-289869684922/betawin1/run_logs/<set>_<instance>/ and, for b14d, the first run's
log kept beside it): the run log(s) betawin1-run.log / betawin1-resume.log, work/betawin1_report.log, work/rebuild1_finish.log, work/test_status.json, work/betawin1_poison_collision.log.
Every figure is copied from those logs by this script; none is typed. The instance diff is the part of the run log between the INSTANCE DIFF stamps (last occurrence, i.e. the one the finished chain used).
"""
import json, os, re, sys

SET = sys.argv[1]
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
D = os.path.join(ROOT, "research", "model", "logs", "betawin1", SET)
NUM = os.path.join(ROOT, "research", "dislocation_model", "NUMBERS.md")
rd = lambda *p: open(os.path.join(D, *p), errors="replace").read()
HEAD = f"## [BETAWIN1 {SET}] Dataset v2_{SET}: beta/alpha window {{W}} bars, everything else as v2"


def logs():
    return [f for f in ("betawin1-run.log", "betawin1-resume.log") if os.path.exists(os.path.join(D, f))]


def main():
    rep = rd("work", "betawin1_report.log")
    fin = rd("work", "rebuild1_finish.log")
    ts = json.load(open(os.path.join(D, "work", "test_status.json")))
    w = int(re.search(r"BETAWIN_BARS = (\d+) bars", rep).group(1))
    out = [HEAD.format(W=w), "", f"Script: research/model/diagnostics/betawin1_numbers.py {SET}. Logs: research/model/logs/betawin1/{SET}/ (copied from S3 betawin1/run_logs/). Code: commit with the HL-BETAWIN1 files; "
           "the only change to the chain is the instance patch shown below (plus the test-only patch where stated).", ""]
    # 1. the instance diff, file list and the rolling_spread hunk
    out.append("### Instance diff (the log's own `git diff` of the code files)")
    for lg in logs():
        t = rd(lg)
        blocks = re.findall(r"INSTANCE DIFF \(git diff[^\n]*\n(.*?)\n\[BW1-(?:RUN|RESUME)\] (?:\S+ )?END OF INSTANCE DIFF", t, flags=re.S)
        if not blocks:
            continue
        b = blocks[-1]
        files = re.findall(r"^diff --git a/(\S+)", b, flags=re.M)
        out.append(f"From {lg}: files in the diff: " + ", ".join(files))
        m = re.search(r"(diff --git a/research/rolling_spread\.py.*?)(?=^diff --git|\Z)", b, flags=re.S | re.M)
        out += ["", "```", m.group(1).rstrip() if m else "(rolling_spread.py hunk not found)", "```", ""]
    # 2. report log (counts by month versus v2, first trigger index, NaN counts)
    out.append("### Report stage (betawin1_report.py output, verbatim)")
    out += ["```"] + [l for l in rep.splitlines() if not l.startswith("[RB1-SEEN]")] + ["```", ""]
    # 3. finish log headline lines
    out.append("### Finish stage (rebuild1_finish.log, headline lines verbatim)")
    keep = [l for l in fin.splitlines() if re.match(r"\[FINISH\] (=====|pair: events dropped|pair: train|pair: label_gap|R6 \(|coin: events dropped|coin: train|coin: label_gap|input-group test|uploaded|check:|done|bar directory)", l)]
    out += ["```"] + [l[:400] for l in keep] + ["```", ""]
    # 4. test status
    out.append("### Input-group tests (test_status.json)")
    out += ["```"] + [f"{k}: {v['status']} (exit {v['exit_code']})" for k, v in sorted(ts.items())] + ["```", ""]
    out.append("Why the NOT CLEARED ones failed (last line of each test log):")
    sl = os.path.join(D, "stage_logs")
    out.append("```")
    for k, v in sorted(ts.items()):
        if v["status"] != "CLEARED":
            f = os.path.join(sl, {"t_g2b": "master_tests_g2b.log"}.get(k, f"master_tests_{k[2:]}.log"))
            last = [l for l in open(f, errors="replace").read().splitlines() if l.strip()][-1] if os.path.exists(f) else "(log not found)"
            out.append(f"{k}: {last[:300]}")
    out += ["```", ""]
    # 5. stage and test lines of the run log(s)
    out.append("### Run log: stage and test results")
    out.append("```")
    for lg in logs():
        out.append(f"-- {lg}")
        for l in rd(lg).splitlines():
            if re.match(r"\[BW1-(RUN|AWS|RESUME)\] ", l) and re.search(r"\b(done|FAILED|TEST FAILED|ALL DONE|exit|start Wed|verdict|HYPOTHESIS|skip)\b", l) and "INSTANCE DIFF" not in l:
                out.append(l[:260])
    out += ["```", ""]
    cl = os.path.join(D, "work", "betawin1_poison_collision.log")
    if os.path.exists(cl):
        out.append("### t_g2 label-poison collision diagnostic (b14d; betawin1_poison_collision.py, verbatim)")
        out += ["```"] + [l[:300] for l in open(cl, errors="replace").read().splitlines() if "COLLIDE" in l or l.startswith("  event")] + ["```", ""]
    sec = "\n".join(out) + "\n"
    print(sec)
    t = open(NUM).read()
    pat = re.compile(r"^## \[BETAWIN1 " + SET + r"\].*?(?=^## |\Z)", re.S | re.M)
    t = pat.sub("", t) if pat.search(t) else t
    open(NUM, "w").write(t.rstrip("\n") + "\n\n" + sec)


if __name__ == "__main__":
    main()
