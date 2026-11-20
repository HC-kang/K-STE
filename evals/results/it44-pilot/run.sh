#!/usr/bin/env bash
# 44차 예비: 지금 배포본이 여러 턴 시나리오 S42-S44에서 실제로 실패하는지 본다. 후보 없음.
set -u
P=$(pwd)/evals/results/it44-pilot; S=/private/tmp/claude-501/kste-it44/cur
mkdir -p $S; rsync -a --delete --exclude .git --exclude 'evals/results/it*' ./ $S/
for r in 1 2 3 4; do for s in S42 S43 S44; do for m in haiku sonnet; do echo "$r $m $s"; done; done; done > $P/jobs.txt
gen() { cd $S && RUN=it44p-r$1 WITH_SHORT=1 bash evals/agent_path.sh $2 $3 >> $P/gen.out 2>> $P/gen.err; }
export -f gen; export P S
xargs -P 6 -L 1 bash -c 'gen "$@"' _ < $P/jobs.txt
for r in 1 2 3 4; do (cd $S && python3 $P/judge_list.py evals/results/it44p-r$r); done
mkdir -p $P/out; cp -R $S/evals/results/it44p-r* $P/out/
python3 - <<'PY'
import glob,json
from collections import Counter
c=Counter(); k=Counter(); n=Counter()
for jf in glob.glob("evals/results/it44-pilot/out/*/judge_list.jsonl"):
    for l in open(jf):
        j=json.loads(l); v=j["verdict"]; s=j["file"].split("/")[-1][:-3]
        if "error" in v: c["err"]+=1; continue
        n[s]+=1; c[s]+=all(v["pass"])
        for i,x in enumerate(v["pass"]): k[(s,i+1)]+=x
print({s:f"{c[s]}/{n[s]}" for s in sorted(n)}, "오류", c["err"])
print({s:[k[(s,i)] for i in range(1,7)] for s in sorted(n)})
PY
