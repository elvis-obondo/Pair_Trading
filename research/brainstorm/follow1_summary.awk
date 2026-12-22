# Summary lines for NUMBERS [FOLLOW1-SUM], read from logs/follow1/follow1.log (no number typed by hand). Fields split on " | ".
BEGIN { FS = " [|] " }
/\] FOLLOW [0-9]/ {
  split($1, a, " "); id = a[3] " | " $2 " | " $3 " | " $4; nf++
  g = $11 + 0; s = $13 + 0; n5 = $14 + 0; n10 = $15 + 0; n20 = $16 + 0
  if (n5 < 0) c5++; if (n10 < 0) c10++; if (n20 < 0) c20++; if (s >= 0.5) cs++
  if (nf == 1 || g < glo) glo = g; if (nf == 1 || g > ghi) ghi = g
  if (nf == 1 || s < slo) slo = s; if (nf == 1 || s > shi) shi = s
  if (nf == 1 || n5 > b5) { b5 = n5; b5id = id }; if (nf == 1 || n10 > b10) { b10 = n10; b10id = id }
}
/\] COIN / && !/\] COIN DONE/ && !/\] COIN coin/ {
  nc++; if ($9 + 0 > 0 && $9 != "nan") pos[++np] = $0
}
END {
  printf "SUM FOLLOW lines %d | net mean < 0 at 5 bp %d | at 10 bp %d | at 20 bp %d\n", nf, c5 + 0, c10 + 0, c20 + 0
  printf "SUM FOLLOW gross mean bp min .. max | %.2f .. %.2f\n", glo, ghi
  printf "SUM FOLLOW share gross > 0 min .. max | %.3f .. %.3f | lines with share >= 0.5 %d\n", slo, shi, cs + 0
  printf "SUM FOLLOW best net mean at 5 bp | %.2f | K | H | delay | hold = %s\n", b5, b5id
  printf "SUM FOLLOW best net mean at 10 bp | %.2f | K | H | delay | hold = %s\n", b10, b10id
  printf "SUM COIN data lines %d | with net mean at 10 bp > 0 %d\n", nc, np + 0
  for (i = 1; i <= np; i++) { sub(/^\[FO1\] /, "", pos[i]); print "SUM COIN net at 10 bp > 0 | " pos[i] }
}
