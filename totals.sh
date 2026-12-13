#!/usr/bin/env bash
printf '%-30s %5s %10s %10s %8s %7s %10s %12s %8s %8s\n' ENDPOINT/MODEL N AVG_IN AVG_OUT OK% ERR% AVG_TIME 'AVG_$' AVG_RIN AVG_ROUT
awk 'NF>=12 {
  k = $2"/"$3
  cin = substr($9,2); cout = substr($10,2)
  n[k]++
  si[k] += $5
  so[k] += $6
  st[k] += $8
  sc[k] += cin + cout
  srin[k] += $11
  srou[k] += $12
  if ($7 == 200) ok[k]++
}
END {
  for (k in n)
    printf "%.9f\t%-30s %5d %10.1f %10.1f %7.1f%% %6.1f%% %9.3fs $%.6f %7.3f %7.3f\n",
      sc[k] / n[k], k, n[k], si[k] / n[k], so[k] / n[k],
      100 * ok[k] / n[k], 100 - 100 * ok[k] / n[k], st[k] / n[k],
      sc[k] / n[k], srin[k] / n[k], srou[k] / n[k]
}' trace.log | sort -rn | cut -f2-

