#!/usr/bin/env bash
# 51차: 표 칸 규칙 br(<br> 줄바꿈, 배포본) 대 T(짧은 값만, 설명은 표 아래 목록). skill+short 경로.
set -u; S=/private/tmp/claude-501/kste-it51; k=0
for r in 1 2 3; do for s in S55 S56 S57 S1 S6 S14 S49 S50 S51 S52 S53 S54; do for m in haiku sonnet; do
  [ $(( (k ^ (k >> 1)) & 1 )) = 0 ] && A="br T" || A="T br"; k=$((k+1)); for a in $A; do echo "$a $r $m $s"; done; done; done; done > $(dirname $0)/jobs.txt
gen() { cd $S/$1 && RUN=it51-r$2 WITH_SHORT=1 bash evals/agent_path.sh $3 $4 >/dev/null 2>&1; }
export -f gen; export S
xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $(dirname $0)/jobs.txt
for t in 1 2; do while read a r m s; do o=$S/$a/evals/results/it51-r$r/$m/agent+short/$s.md; { [ -s $o ] && ! grep -q '^API Error' $o; } || echo "$a $r $m $s"; done < $(dirname $0)/jobs.txt > $(dirname $0)/missing.txt
 [ -s $(dirname $0)/missing.txt ] && xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $(dirname $0)/missing.txt; done
for a in br T; do for r in 1 2 3; do (cd $S/$a && python3 evals/judge.py evals/results/it51-r$r >/dev/null 2>&1; python3 /Users/ford/projects/personal/K-STE/evals/results/it48-prompt/judge_strict.py evals/results/it51-r$r >/dev/null 2>&1) & done; done; wait
echo all done
