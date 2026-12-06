#!/usr/bin/env bash
# 40차: SKILL.md K1 판단 답변 규칙 후보(cand)와 현재 규칙(cur)을 같은 날 번갈아 잰다. 사전 등록은 PREREG.md다.
# 사용법: 저장소 루트에서 `S=<사본 상위 폴더> caffeinate -i bash evals/results/it40-prompt/run.sh`. $S/cur와 $S/cand는 `git archive`로 푼 사본이다.
set -u
P=$(pwd)/evals/results/it40-prompt
: "${S:?S must point to the folder holding cur/ and cand/}"
k=0
{
for r in $(seq 1 4); do for s in S30 S31 S32 S33; do for m in haiku sonnet; do for c in agent+short; do
  [ $((k % 2)) = 0 ] && A="cur cand" || A="cand cur"; for a in $A; do echo "$a $r $c $m $s"; done; k=$((k + 1))
done; done; done; done
for r in 1 2 3; do for s in S1 S5 S6 S7 S11 S14 S20; do for m in haiku sonnet; do for c in agent+short; do
  [ $((k % 2)) = 0 ] && A="cur cand" || A="cand cur"; for a in $A; do echo "$a $r $c $m $s"; done; k=$((k + 1))
done; done; done; done
} > $P/jobs.txt
for a in cur cand; do (cd $S/$a && shasum -a 256 prompts/system-prompt.md skills/k-ste/SKILL.md); done > $P/before.sha256
claude --version > $P/version.txt
gen() {  # gen <arm> <run> <cond> <model> <sid>
  echo "$(date +%T) start $*" >> $P/order.log
  cd $S/$1
  case $3 in
    agent+short) RUN=it40-r$2 WITH_SHORT=1 bash evals/agent_path.sh $4 $5 >> $P/gen.out 2>> $P/gen.err ;;
    *) RUN=it40-r$2 bash evals/run.sh $3 $4 $5 >> $P/gen.out 2>> $P/gen.err ;;
  esac
  echo "$(date +%T) end $*" >> $P/order.log
}
export -f gen; export P S
xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $P/jobs.txt
missing() { while read a r c m s; do o=$S/$a/evals/results/it40-r$r/$m/$c/$s.md; { [ -s $o ] && ! grep -q '^API Error' $o; } || echo "$a $r $c $m $s"; done < $P/jobs.txt; }
for try in 1 2 3; do
  missing > $P/missing-$try.txt; [ -s $P/missing-$try.txt ] || break
  xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $P/missing-$try.txt
done
missing > $P/missing-final.txt
for a in cur cand; do (cd $S/$a && shasum -a 256 prompts/system-prompt.md skills/k-ste/SKILL.md); done > $P/after.sha256
echo "$(date +%T) gen done" >> $P/order.log
for a in cur cand; do for r in 1 2 3 4; do (cd $S/$a && python3 evals/judge.py evals/results/it40-r$r > /dev/null; python3 $P/judge_dec.py evals/results/it40-r$r); done; done
echo "$(date +%T) judge done" >> $P/order.log
