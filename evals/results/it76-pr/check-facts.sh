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
\pset null 'NULL'
WITH logs(id) AS (VALUES (15), (21), (15), (NULL), (30))
SELECT 'count', count(*), count(id), count(DISTINCT id) FROM logs
UNION ALL
SELECT 'count-changed', count(*), count(COALESCE(id, 21)),
       count(DISTINCT COALESCE(id, 21)) FROM logs;
WITH logs(id) AS (VALUES (1), (2), (3))
SELECT 'value',id,id NOT IN (2, NULL),id NOT IN (2),
       id NOT IN (1, NULL),id NOT IN (1) FROM logs ORDER BY id;
WITH logs(id) AS (VALUES (1), (2), (3))
SELECT 'where',
       ARRAY(SELECT id FROM logs WHERE id NOT IN (2, NULL) ORDER BY id),
       ARRAY(SELECT id FROM logs WHERE id NOT IN (2) ORDER BY id),
       ARRAY(SELECT id FROM logs WHERE id NOT IN (1, NULL) ORDER BY id),
       ARRAY(SELECT id FROM logs WHERE id NOT IN (1) ORDER BY id);
SQL

docker run --rm --network none --tmpfs /data/db --tmpfs /data/configdb \
  --entrypoint sh -i mongo:8.0.34 -ec '
  mongod --bind_ip 127.0.0.1 --fork --logpath /tmp/server.log >/dev/null
  mongosh --norc --quiet --file /dev/stdin
' <<'JS'
print("MongoDB|" + db.version())
const c = db.getCollection("posts")
c.insertMany([
  {_id:"A", tags:["책","여행"]},
  {_id:"B", tags:["여행","책"]},
  {_id:"C", tags:["책","여행","지도"]},
  {_id:"D", tags:["책"]}
])
for (const tags of [["책","여행"], ["여행","책"]]) {
  for (const [kind, filter] of [["eq",tags],["all",{$all:tags}]]) {
    const rows = c.find({tags: filter}).sort({_id:1}).toArray()
    print([tags.join(","),kind,rows.map(r=>r._id).join(",")].join("|"))
  }
}
JS

python3 - <<'CHECK'
from platform import python_version

print("Python", python_version(), sep="|")
for s in ("docs.csv", "atlas"):
    print(s, s.rstrip(".csv"), s.removesuffix(".csv"), sep="|")
for initial in ([3, 1, 2], [2, 1]):
    a = initial.copy()
    b = initial.copy()
    x = a.sort()
    y = sorted(b)
    print("sort", initial, a, x, b, y, sep="|")
CHECK
