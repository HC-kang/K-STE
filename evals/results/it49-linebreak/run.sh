#!/usr/bin/env bash
# 49차: 줄바꿈 규칙(L) 대 배포본(cur). S55-S57 표적 + S1 S6 S14 회귀. 4회, haiku/sonnet.
set -u; S=/private/tmp/claude-501/kste-it49; k=0
for r in 1 2 3 4; do for m in haiku sonnet; do
  [ $(( (k ^ (k >> 1)) & 1 )) = 0 ] && A="cur L" || A="L cur"; k=$((k+1))
  for a in $A; do (cd $S/$a && RUN=it49-r$r WITH_SHORT=1 bash evals/agent_path.sh $m S55 S56 S57 S1 S6 S14 >/dev/null 2>&1); done
done; done
