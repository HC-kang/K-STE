#!/bin/sh
# 기준 입력과 수치, 순서를 바꾼 입력을 각각 실행한다.
set -eu

docker run --rm --network none -i --user postgres --entrypoint sh postgres:17-alpine -ec '
  export PGDATA="$(mktemp -d)"
  initdb -D "$PGDATA" --no-locale --encoding=UTF8 >/dev/null 2>&1
  pg_ctl -D "$PGDATA" -l "$PGDATA/server.log" -o "-h 127.0.0.1" -w start >/dev/null
  psql -X -qAt -v ON_ERROR_STOP=1 -d postgres
  pg_ctl -D "$PGDATA" -m fast -w stop >/dev/null
' <<'SQL'
SELECT 'PostgreSQL', current_setting('server_version');
WITH readings(t) AS (
  VALUES (timestamp '2026-01-01 09:16'), ('2026-01-01 09:17'), ('2026-01-01 09:31')
)
SELECT to_char(t,'HH24:MI'),
       to_char(date_bin('15 minutes',t,timestamp '2026-01-01 09:02'),'HH24:MI'),
       to_char(date_bin('15 minutes',t,timestamp '2026-01-01 09:00'),'HH24:MI')
FROM readings ORDER BY t;
WITH readings(t) AS (VALUES (10), (20), (40), (80))
SELECT p, percentile_disc(p) WITHIN GROUP (ORDER BY t),
          percentile_cont(p) WITHIN GROUP (ORDER BY t)
FROM readings CROSS JOIN (VALUES (0.75), (0.50)) AS test(p)
GROUP BY p ORDER BY p DESC;
SQL

docker run --rm --network none --tmpfs /data/db --tmpfs /data/configdb \
  --entrypoint sh -i mongo:8.0.34 -ec '
  mongod --bind_ip 127.0.0.1 --fork --logpath /tmp/server.log >/dev/null
  mongosh --norc --quiet --file /dev/stdin
' <<'JS'
print("MongoDB|" + db.version())
const c=db.getCollection('samples')
c.insertMany([9,10,15,20,29,30].map(n=>({n})))
for (const end of [30,31]) {
  const buckets = c.aggregate([
    {$bucket:{groupBy:"$n",boundaries:[10,20,end],default:"other",
      output:{count:{$sum:1},total:{$sum:"$n"}}}},
    {$sort:{_id:1}}
  ]).toArray()
  for(const b of buckets) print([end,b._id,b.count,b.total].join('|'))
}
JS

python3 - <<'CHECK'
from collections import Counter
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from platform import python_version

print("Python",python_version(),sep="|")
for b in (2, 1):
    x = Counter(A=4, B=2, C=1)
    y = Counter(A=1, B=b, C=3)
    reduced = x-y
    state = x.copy()
    state.subtract(y)
    print(b,sorted(reduced.items()),sorted(state.items()),sep="|")
for name in [ROUND_HALF_EVEN, ROUND_HALF_UP]:
    vals = [Decimal("1.25"), Decimal("2.25")]
    rounded = [v.quantize(Decimal("0.1"), rounding=name) for v in vals]
    together = sum(vals).quantize(Decimal("0.1"), rounding=name)
    print(name,*rounded,sum(rounded),together,sep="|")
CHECK
