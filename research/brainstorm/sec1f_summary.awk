# SEC1 step 2 summary over every build log (user 2026-12-23). Usage (repo root):
#   awk -f research/brainstorm/sec1f_summary.awk research/brainstorm/logs/sec1f/sec1f.log research/brainstorm/logs/sec1f/i-*/sec1f.log
# The instance id is the log's folder name; logs/sec1f/sec1f.log (no folder) is the timing run i-079ddd4fcd7264846.
# Prints one MANIFEST line per coin with a COIN ... PASS line (coin -> s3 feat prefix), then totals. A coin with PASS in two logs is an error.
function inst(f,   n, a) { n = split(f, a, "/"); return (a[n-1] ~ /^i-/) ? a[n-1] : "i-079ddd4fcd7264846" }
/\] COIN / && / PASS / {
  c = $3; i = inst(FILENAME)
  if (c in where) { print "ERROR coin " c " PASS in " where[c] " and " i; err = 1 }
  where[c] = i; m = $0; sub(/.*max relative diff /, "", m); split(m, b, " "); d = b[1] + 0
  v = $0; sub(/.*rows, /, "", v); sub(/ values.*/, "", v); gsub(",", "", v); vals += v; vmin = (n == 0 || v < vmin) ? v : vmin
  dmax = (d > dmax) ? d : dmax; n++
}
/\] COIN / && !/ PASS / { print "ERROR not PASS: " $0; err = 1 }
/\] TIMING total / { g = $0; sub(/.*on disk /, "", g); sub(/ GB.*/, "", g); gb[inst(FILENAME)] = g + 0 }
END {
  k = 0; for (c in where) ks[++k] = c
  for (x = 1; x <= k; x++) for (y = x + 1; y <= k; y++) if (ks[y] < ks[x]) { t = ks[x]; ks[x] = ks[y]; ks[y] = t }
  for (x = 1; x <= k; x++) printf "MANIFEST %s s3://pair-trading-hl-289869684922/brainstorm/sec1/feat/%s/features/%s/\n", ks[x], where[ks[x]], ks[x]
  for (i in gb) tg += gb[i]
  printf "SUM coins with PASS %d | lead-check values %d (fewest on one coin %d) | worst max relative diff %.2e | features on disk, sum of the TIMING lines %.2f GB (i-0b38b48dd263776dd crashed before its TIMING line, so COMP and its superseded FET months are not in this sum)\n", n, vals, vmin, dmax, tg
  if (err) print "SUM ERRORS FOUND"; else print "SUM no errors"
}
