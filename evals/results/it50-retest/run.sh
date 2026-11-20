#!/usr/bin/env bash
# 50차: 49차 배포(old→new) 전체 재측정. skill+short 경로와 short만 경로.
set -u; P=$(pwd)/evals/results/it50-retest; S=/private/tmp/claude-501/kste-it50; k=0
{ for r in 1 2; do for s in S45 S46 S47 S48 S49 S50 S51 S52 S53 S54 S55 S56 S57 S1 S5 S6 S7 S11 S14 S20; do for m in haiku sonnet; do
  [ $(( (k ^ (k >> 1)) & 1 )) = 0 ] && A="old new" || A="new old"; k=$((k+1))
  for a in $A; do echo "agent $a $r $m $s"; done; done; done; done
  for r in 1 2; do for s in S55 S56 S57 S1 S6 S14; do for m in haiku sonnet; do for a in old new; do echo "short $a $r $m $s"; done; done; done; done
} > $P/jobs.txt
gen() {
  if [ $1 = agent ]; then cd $S/$2 && RUN=it50-r$3 WITH_SHORT=1 bash evals/agent_path.sh $4 $5 >/dev/null 2>&1
  else d=$(mktemp -d); awk '/<!-- short:start -->/{f=1;next}/<!-- short:end -->/{f=0}f' $S/$2/prompts/system-prompt.md > $d/CLAUDE.md
    o=$S/$2/evals/results/it50s-r$3/$4; mkdir -p $o
    (cd $d && claude -p "$(cat $S/$2/evals/scenarios/$5.txt)" --model $4 --setting-sources project --strict-mcp-config --tools "" > $o/$5.md 2>/dev/null); rm -rf $d; fi; }
export -f gen; export S
xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $P/jobs.txt
for t in 1 2; do while read c a r m s; do [ $c = agent ] && o=$S/$a/evals/results/it50-r$r/$m/agent+short/$s.md || o=$S/$a/evals/results/it50s-r$r/$m/$s.md
  { [ -s $o ] && ! grep -q '^API Error' $o; } || echo "$c $a $r $m $s"; done < $P/jobs.txt > $P/missing.txt
  [ -s $P/missing.txt ] && xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $P/missing.txt; done
echo gen done
