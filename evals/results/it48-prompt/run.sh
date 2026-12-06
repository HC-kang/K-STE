#!/usr/bin/env bash
# 48차: 보류 S49-S54에서 cur, A, B 세 팔을 같은 날 순서를 돌려 가며 잰다. 사전 등록은 PREREG.md다.
# 사용법: 저장소 루트에서 `S=<사본 상위 폴더> caffeinate -i bash evals/results/it48-prompt/run.sh`.
set -u
P=$(pwd)/evals/results/it48-prompt
: "${S:?}"
k=0
{
for r in 1 2 3 4; do for s in S49 S50 S51 S52 S53 S54; do for m in haiku sonnet; do
  [ $(( (k ^ (k >> 1)) & 1 )) = 0 ] && A="cur A B" || A="B A cur"
  for a in $A; do echo "$a $r agent+short $m $s"; done; k=$((k + 1))
done; done; done
for r in 1; do for s in S1 S5 S6 S7 S11 S14 S20; do for m in haiku sonnet; do
  [ $(( (k ^ (k >> 1)) & 1 )) = 0 ] && A="cur A B" || A="B A cur"
  for a in $A; do echo "$a $r agent+short $m $s"; done; k=$((k + 1))
done; done; done
} > $P/jobs.txt
for a in cur A B; do (cd $S/$a && shasum -a 256 prompts/system-prompt.md skills/k-ste/SKILL.md); done > $P/before.sha256
gen() {
  echo "$(date +%T) start $*" >> $P/order.log
  cd $S/$1 && RUN=it48-r$2 WITH_SHORT=1 bash evals/agent_path.sh $4 $5 >> $P/gen.out 2>> $P/gen.err
  echo "$(date +%T) end $*" >> $P/order.log
}
export -f gen; export P S
xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $P/jobs.txt
missing() { while read a r c m s; do o=$S/$a/evals/results/it48-r$r/$m/$c/$s.md; { [ -s $o ] && ! grep -q '^API Error' $o; } || echo "$a $r $c $m $s"; done < $P/jobs.txt; }
for try in 1 2 3; do missing > $P/missing-$try.txt; [ -s $P/missing-$try.txt ] || break; xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $P/missing-$try.txt; done
missing > $P/missing-final.txt
for a in cur A B; do (cd $S/$a && shasum -a 256 prompts/system-prompt.md skills/k-ste/SKILL.md); done > $P/after.sha256
echo "$(date +%T) gen done" >> $P/order.log
for a in cur A B; do for r in 1 2 3 4; do (cd $S/$a && python3 evals/judge.py evals/results/it48-r$r > /dev/null; python3 $P/judge_strict.py evals/results/it48-r$r); done; done
echo "$(date +%T) judge done" >> $P/order.log
for a in cur A B; do mkdir -p $P/out/$a; cp -R $S/$a/evals/results/it48-r* $P/out/$a/; done
