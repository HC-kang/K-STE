#!/usr/bin/env bash
# 54차: 남길 곳 정답표(S58, S59). base와 K-STE 조건을 같은 실행에서 번갈아 잰다. 사전 등록은 PREREG.md다.
# 사용법: 저장소 루트에서 `S=<사본 상위 폴더> ARMS="cur" caffeinate -i bash evals/results/it54-keep/run.sh`.
# $S/<arm>은 `git archive`로 푼 사본이다. 2단계(비유 실패 시)는 ARMS="cur cand" CONDS="agent+short" ROUNDS=10 TAG=it54b로,
# 짧은판 회귀는 ARMS="cur cand2" CONDS="short agent+short" ROUNDS=3 TAG=it54c SIDS="S5 S6 S7 S20"으로 돌린다.
set -u
P=$(pwd)/evals/results/it54-keep
: "${S:?S must point to the folder holding the arm copies}"
ARMS=${ARMS:-cur} CONDS=${CONDS:-"base short full agent+short"} ROUNDS=${ROUNDS:-5} TAG=${TAG:-it54}
read -ra C <<< "$CONDS"; read -ra A <<< "$ARMS"
k=0
for r in $(seq 1 $ROUNDS); do for s in ${SIDS:-S58 S59}; do for m in haiku sonnet; do
  for i in "${!C[@]}"; do for j in "${!A[@]}"; do  # 시작 조건과 가지를 작업마다 돌린다
    echo "${A[$(( (j + k) % ${#A[@]} ))]} $r ${C[$(( (i + k) % ${#C[@]} ))]} $m $s"
  done; done; k=$((k + 1))
done; done; done > $P/$TAG-jobs.txt
for a in "${A[@]}"; do (cd $S/$a && shasum -a 256 prompts/system-prompt.md skills/k-ste/SKILL.md skills/k-ste/references/rewrite.md); done > $P/$TAG-before.sha256
claude --version > $P/version.txt
gen() {  # gen <arm> <run> <cond> <model> <sid>
  echo "$(date +%T) start $*" >> $P/$TAG-order.log
  cd $S/$1
  case $3 in
    agent+short) RUN=$TAG-r$2 WITH_SHORT=1 bash evals/agent_path.sh $4 $5 >> $P/$TAG-gen.out 2>> $P/$TAG-gen.err ;;
    *) RUN=$TAG-r$2 bash evals/run.sh $3 $4 $5 >> $P/$TAG-gen.out 2>> $P/$TAG-gen.err ;;
  esac
  echo "$(date +%T) end $*" >> $P/$TAG-order.log
}
export -f gen; export P S TAG
xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $P/$TAG-jobs.txt
missing() { while read a r c m s; do o=$S/$a/evals/results/$TAG-r$r/$m/$c/$s.md; { [ -s $o ] && ! grep -q '^API Error' $o; } || echo "$a $r $c $m $s"; done < $P/$TAG-jobs.txt; }
for try in 1 2 3; do
  missing > $P/$TAG-missing-$try.txt; [ -s $P/$TAG-missing-$try.txt ] || break
  xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $P/$TAG-missing-$try.txt
done
missing > $P/$TAG-missing-final.txt
for a in "${A[@]}"; do (cd $S/$a && shasum -a 256 prompts/system-prompt.md skills/k-ste/SKILL.md skills/k-ste/references/rewrite.md); done > $P/$TAG-after.sha256
for a in "${A[@]}"; do mkdir -p $P/out/$a && cp -R $S/$a/evals/results/$TAG-r* $P/out/$a/; done
echo "$(date +%T) gen done" >> $P/$TAG-order.log
