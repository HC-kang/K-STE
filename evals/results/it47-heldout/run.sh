#!/usr/bin/env bash
# 47차: 배포본이 보류 시나리오 S49-S54에서 실패하는지 엄격 판정으로 본다.
set -u
P=$(pwd)/evals/results/it47-heldout; S=/private/tmp/claude-501/kste-it47/cur
mkdir -p $S; rsync -a --delete --exclude .git --exclude 'evals/results/it*' ./ $S/
for r in 1 2 3 4; do for s in S49 S50 S51 S52 S53 S54; do for m in haiku sonnet; do echo "$r $m $s"; done; done; done > $P/jobs.txt
gen() { cd $S && RUN=it47h-r$1 WITH_SHORT=1 bash evals/agent_path.sh $2 $3 >> $P/gen.out 2>> $P/gen.err; }
export -f gen; export P S
xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $P/jobs.txt
mkdir -p $P/out; cp -R $S/evals/results/it47h-r* $P/out/
echo gen-done
for r in 1 2 3 4; do python3 $P/judge_strict.py $P/out/it47h-r$r; done
