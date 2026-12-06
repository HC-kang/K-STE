#!/usr/bin/env bash
# 45차 예비: 지금 배포본이 긴 여러 턴 시나리오 S45-S48에서 실패하는지 엄격 판정으로 본다.
set -u
P=$(pwd)/evals/results/it45-pilot; S=/private/tmp/claude-501/kste-it45/cur
mkdir -p $S; rsync -a --delete --exclude .git --exclude 'evals/results/it*' ./ $S/
for r in 1 2 3 4; do for s in S45 S46 S47 S48; do for m in haiku sonnet; do echo "$r $m $s"; done; done; done > $P/jobs.txt
gen() { cd $S && RUN=it45p-r$1 WITH_SHORT=1 bash evals/agent_path.sh $2 $3 >> $P/gen.out 2>> $P/gen.err; }
export -f gen; export P S
xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $P/jobs.txt
mkdir -p $P/out; cp -R $S/evals/results/it45p-r* $P/out/
echo gen-done
