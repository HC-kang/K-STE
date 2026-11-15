#!/usr/bin/env bash
# 31차 시범: 사람 독자 근거 조사(docs/research/2026-11-06-human-reader-evidence.md)의 후보 1-3이 지금 규칙에서 실패하는지 본다.
# 조건 base short full agent+short, 모델 haiku sonnet, 시나리오 P1-P6, 회차 r1-r3. 저장소 루트에서 `caffeinate -i bash evals/results/it31-pilot/run.sh`로 실행한다.
set -u
REPO=$(pwd); P=$REPO/evals/results/it31-pilot
F="prompts/system-prompt.md skills/k-ste/SKILL.md skills/k-ste/references/genres.md skills/k-ste/references/rewrite.md skills/k-ste/references/word-swaps.md"
rot() { local k=$1; shift; local a=("$@"); local n=${#a[@]}; for i in $(seq 0 $((n - 1))); do printf '%s ' ${a[$(((i + k) % n))]}; done; }
for r in 1 2 3; do
  i=0
  for s in P1 P2 P3 P4 P5 P6; do
    [ $((r % 2)) = 1 ] && M="haiku sonnet" || M="sonnet haiku"
    for m in $M; do for c in $(rot $(((i + r) % 4)) base short full agent+short); do echo "$r $c $m $s"; done; done
    i=$((i + 1))
  done
done > $P/jobs.txt
git rev-parse HEAD > $P/head.txt; claude --version >> $P/head.txt
shasum -a 256 $F > $P/before.sha256
gen() {
  echo "$(date +%T) start r$1 $2 $3 $4" >> $P/order.log
  case $2 in
    agent+short) RUN=it31-r$1 WITH_SHORT=1 bash evals/agent_path.sh $3 $4 >> $P/gen.out 2>> $P/gen.err ;;
    *) RUN=it31-r$1 bash evals/run.sh $2 $3 $4 >> $P/gen.out 2>> $P/gen.err ;;
  esac
  echo "$(date +%T) end r$1 $2 $3 $4" >> $P/order.log
}
export -f gen; export P
xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $P/jobs.txt
missing() { while read r c m s; do o=evals/results/it31-r$r/$m/$c/$s.md; { [ -s $o ] && ! grep -q '^API Error' $o; } || echo "$r $c $m $s"; done < $P/jobs.txt; }
for try in 1 2 3; do
  missing > $P/missing-$try.txt; [ -s $P/missing-$try.txt ] || break
  xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $P/missing-$try.txt
done
missing > $P/missing-final.txt
shasum -a 256 $F > $P/after.sha256
echo "$(date +%T) all done" >> $P/order.log
