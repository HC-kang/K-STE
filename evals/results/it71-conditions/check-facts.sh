#!/bin/sh
# 이체는 examples/read-committed/run.sh에서 두 연결로 실행한다.
set -eu

docker run --rm --network none -i --user postgres --entrypoint sh postgres:17-alpine -ec '
  export PGDATA="$(mktemp -d)"
  initdb -D "$PGDATA" --no-locale --encoding=UTF8 >/dev/null 2>&1
  pg_ctl -D "$PGDATA" -l "$PGDATA/server.log" -o "-h 127.0.0.1" -w start >/dev/null
  psql -X -qAt -v ON_ERROR_STOP=1 -d postgres
  pg_ctl -D "$PGDATA" -m fast -w stop >/dev/null
' <<'SQL'
SELECT 'PostgreSQL', current_setting('server_version');
WITH scores(test, score) AS (
  VALUES (1,100),(1,100),(1,90),(1,90),(1,70),
         (2,100),(2,90),(2,90),(2,90),(2,70),(2,60)
)
SELECT 'rank', test, score, rank() OVER w, dense_rank() OVER w
  FROM scores WINDOW w AS (PARTITION BY test ORDER BY score DESC)
  ORDER BY test, score DESC;
SQL

docker run --rm --network none --tmpfs /data/db --tmpfs /data/configdb \
  --entrypoint sh -i mongo:8.0.34 -ec '
  mongod --bind_ip 127.0.0.1 --fork --logpath /tmp/server.log >/dev/null
  mongosh --norc --quiet --file /dev/stdin
' <<'JS'
print("MongoDB|" + db.version())
db.items.insertMany(Array.from({length: 10}, (_, i) => ({_id: i + 1})))
function record(name, cursor) {
  print([name, ...cursor.toArray().map(doc => doc._id)].join("|"))
}
record("limit-skip", db.items.find().sort({_id: 1}).limit(6).skip(3))
record("skip-limit", db.items.find().sort({_id: 1}).skip(3).limit(6))
record("shorter", db.items.find({_id: {$lte: 8}}).sort({_id: 1}).limit(6).skip(5))
JS

python3 - <<'PY'
from datetime import timedelta
from platform import python_version

print("Python", python_version(), sep="|")
for seconds in (11235813, 172805):
    t = timedelta(seconds=seconds)
    print("duration", t.days, t.days * 86400, t.seconds, t.total_seconds(), sep="|")
print("zip", list(zip(range(3), ["fee", "fi", "fo", "fum"])), sep="|")
print("zip2", list(zip(range(6), ["one", "two"])), sep="|")
PY
