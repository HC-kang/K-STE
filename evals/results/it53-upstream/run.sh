#!/usr/bin/env bash
# 53차: 설치본에만 있던 규칙(description, K1 결정 답, K10 표 칸)을 레포로 올린 후보의 회귀. 사전 등록은 PREREG.md다.
# 사용법: 저장소 루트에서 `S=<cur/와 cand/를 둔 폴더> caffeinate -i bash evals/results/it53-upstream/run.sh`.
# $S/cur는 `git archive 2a3355c3`, $S/cand는 그 사본에 make_cand.py를 적용한 것이다. 두 사본의 evals/scenarios에 이 폴더의 scenarios/를 복사한다.
set -u
P=$(pwd)/evals/results/it53-upstream
: "${S:?S must point to the folder holding cur/ and cand/}"
k=0
{
for r in 1 2; do for s in S34 S35 S36 S37 S38 S55 S56 S1 S2 S10 S5 S6 S7 S20; do for m in haiku sonnet; do
  [ $((k % 2)) = 0 ] && A="cur cand" || A="cand cur"; k=$((k + 1))  # 먼저 시작하는 가지를 작업마다 바꾼다
  for a in $A; do echo "$a $r agent+short $m $s"; done
done; done; done
for s in S34 S35 S36 S37 S38 S55 S56; do for m in haiku sonnet; do
  [ $((k % 2)) = 0 ] && A="cur cand" || A="cand cur"; k=$((k + 1))
  for a in $A; do echo "$a 1 full $m $s"; done
done; done
} > $P/jobs.txt
for a in cur cand; do (cd $S/$a && shasum -a 256 prompts/system-prompt.md skills/k-ste/SKILL.md skills/k-ste/references/*.md); done > $P/before.sha256
claude --version > $P/version.txt
gen() {  # gen <arm> <run> <cond> <model> <sid>
  echo "$(date +%T) start $*" >> $P/order.log
  cd $S/$1
  case $3 in
    agent+short) RUN=it53-r$2 WITH_SHORT=1 bash evals/agent_path.sh $4 $5 >> $P/gen.out 2>> $P/gen.err ;;
    *) RUN=it53-r$2 bash evals/run.sh $3 $4 $5 >> $P/gen.out 2>> $P/gen.err ;;
  esac
  echo "$(date +%T) end $*" >> $P/order.log
}
export -f gen; export P S
xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $P/jobs.txt
missing() { while read a r c m s; do o=$S/$a/evals/results/it53-r$r/$m/$c/$s.md; { [ -s $o ] && ! grep -q '^API Error' $o; } || echo "$a $r $c $m $s"; done < $P/jobs.txt; }
for try in 1 2 3; do
  missing > $P/missing-$try.txt; [ -s $P/missing-$try.txt ] || break
  xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $P/missing-$try.txt
done
missing > $P/missing-final.txt
for a in cur cand; do (cd $S/$a && shasum -a 256 prompts/system-prompt.md skills/k-ste/SKILL.md skills/k-ste/references/*.md); done > $P/after.sha256
echo "$(date +%T) gen done" >> $P/order.log
for a in cur cand; do for r in 1 2; do
  (cd $S/$a && python3 evals/judge.py evals/results/it53-r$r > /dev/null; python3 $P/judge_dec.py evals/results/it53-r$r)
done; done
echo "$(date +%T) judge done" >> $P/order.log
for a in cur cand; do mkdir -p $P/out/$a && cp -R $S/$a/evals/results/it53-r* $P/out/$a/; done
