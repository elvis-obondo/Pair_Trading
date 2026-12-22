# Summary lines for NUMBERS [BURST1-SUM], read from logs/burst1/burst1.log (no number typed by hand). Fields split on " | ".
BEGIN { FS = " [|] " }
function mm(k, x) { if (!(k in lo) || x < lo[k]) lo[k] = x; if (!(k in hi) || x > hi[k]) hi[k] = x }
/\] MATCH [0-9]/ {
  split($1, a, " "); K = a[3]; H = $2
  for (i = 5; i <= 17; i++) if (i != 6 && i != 8) mm("c" i, $i + 0)
  if (H + 0 >= 60) { mm("s10", $10 + 0); mm("s11", $11 + 0) }
  printf "SUM MATCH %s x %s s | HL bursts %s | not on BN %.3f | not on OKX %.3f | not on both %.3f\n", K, H, $3, 1 - $5, 1 - $7, 1 - $9
}
/\] NORM / {
  split($1, a, " "); c = a[3]; k = $2 " " $3
  split($5, f, " "); split($6, z, " "); fv = f[length(f)] + 0; zv = z[length(z)] + 0
  n[k]++; fs[k] += fv; zs[k] += zv; if (fv > 0.5) fh[k]++
  if (!(k in fm) || fv > fm[k]) { fm[k] = fv; fc[k] = c }
  if (!(k in zm) || zv > zm[k]) { zm[k] = zv; zc[k] = c }
}
/\] MONTH 20/ && $2 == 300 {
  split($1, a, " "); mo = a[3]
  if (!("m" in mlo) || $5 + 0 < mlo["m"]) { mlo["m"] = $5 + 0; mlom = mo }
  if (!("m" in mhi) || $5 + 0 > mhi["m"]) { mhi["m"] = $5 + 0; mhim = mo; mhin = $3 }
}
END {
  split("5:on BN|7:on OKX|9:on both|10:same direction BN|11:same direction OKX|12:BN - HL start median s|13:BN p25|14:BN p75|15:OKX - HL start median s|16:OKX p25|17:OKX p75", L, "|")
  for (j = 1; j in L; j++) { split(L[j], p, ":"); printf "SUM MATCH range over the 9 settings | %s | %s .. %s\n", p[2], lo["c" p[1]], hi["c" p[1]] }
  printf "SUM MATCH same direction, H >= 60 | BN min %s | OKX min %s\n", lo["s10"], lo["s11"]
  for (k in n) printf "SUM NORM %s | series %d | mean floored %.3f | floored > 0.5 of hours %d | max floored %.3f (%s) | mean zero-activity %.3f | max zero-activity %.3f (%s)\n", k, n[k], fs[k] / n[k], fh[k] + 0, fm[k], fc[k], zs[k] / n[k], zm[k], zc[k] | "sort"
  close("sort")
  printf "SUM MONTH 7.5 x 300 s | on BN lowest %s (%s) | highest %s (%s, HL bursts %s)\n", mlo["m"], mlom, mhi["m"], mhim, mhin
}
