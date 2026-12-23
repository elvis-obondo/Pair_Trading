# Summary lines for NUMBERS [SEC1-LABELS-SUM], read from logs/sec1/sec1.log (no number typed by hand). Fields split on " | ".
BEGIN { FS = " [|] " }
function mm(k, x, c) { if (!(k in lo) || x < lo[k]) { lo[k] = x; loc[k] = c }; if (!(k in hi) || x > hi[k]) { hi[k] = x; hic[k] = c } }
/\] COIN / && !/\] COIN coin/ {
  split($1, a, " "); c = a[3]; n++
  b = $2; gsub(",", "", b); p = $5; gsub(",", "", p)
  if (p + 0 == 30 * b) ex++
  mm("blank share", $4 + 0, c); mm("y30 share", $6 + 0, c); mm("IN-BURST share", $7 + 0, c); mm("OUTSIDE-LEAD share", $8 + 0, c)
  mm("CALM share", $9 + 0, c); split($10, q, " "); if (q[1] + 0 > 0) bad++
}
END {
  printf "SUM SEC1 coins %d | coins with y30 positives = 30 x HL bursts exactly %d | coins with lead-check mismatches %d\n", n, ex + 0, bad + 0
  split("blank share|y30 share|IN-BURST share|OUTSIDE-LEAD share|CALM share", K, "|")
  for (i = 1; i in K; i++) printf "SUM SEC1 %s min .. max | %s (%s) .. %s (%s)\n", K[i], lo[K[i]], loc[K[i]], hi[K[i]], hic[K[i]]
}
