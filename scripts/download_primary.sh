#!/bin/bash
lang="$1"; dest="$2"; mkdir -p "$dest"; export lang dest
for y in 2024 2025; do
 if [ "$y" = 2024 ]; then last=12; else last=6; fi
 for i in $(seq 1 $last); do printf '%s-%02d\n' "$y" "$i"; done
done | xargs -P2 -I{} bash -c '
m={}; f="$dest/clickstream-$lang-$m.tsv.gz"; t="/tmp/clickstream-$lang-$m.tsv.gz.part"; u="https://mirror.accum.se/mirror/wikimedia.org/other/clickstream/$m/clickstream-$lang-$m.tsv.gz"
if [ -s "$f" ] && gzip -t "$f" 2>/dev/null; then echo "SKIP $lang $m"; exit 0; fi
[ -f "$t" ] || { [ -f "$f" ] && cp "$f" "$t"; }
for a in 1 2 3 4 5; do
 expected=$(curl -sSI --connect-timeout 20 --max-time 40 -A "FixedEdgeClickstream/1.0.0" "$u" | tr -d "\r" | awk "tolower(\$1)==\"content-length:\"{print \$2}" | tail -1)
 size=$(stat -c%s "$t" 2>/dev/null || echo 0)
 if [ -n "$expected" ] && [ "$size" -ge "$expected" ]; then rm -f "$t"; fi
 curl -sS -L --fail -C - --connect-timeout 30 --max-time 900 --retry 2 --retry-all-errors -A "FixedEdgeClickstream/1.0.0" -o "$t" "$u" || true
 if gzip -t "$t" 2>/dev/null; then
  if cp "$t" "$f" && gzip -t "$f" 2>/dev/null; then rm -f "$t"; echo "OK $lang $m"; exit 0; fi
 fi
 echo "RETRY $lang $m $(stat -c%s "$t" 2>/dev/null || echo 0)"
done
echo "FAIL $lang $m"; exit 1'
