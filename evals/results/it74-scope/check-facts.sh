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
WITH scores(points) AS (VALUES (10),(20),(20),(30),(40))
SELECT 'scores',points,rank() OVER w,percent_rank() OVER w,cume_dist() OVER w
FROM scores WINDOW w AS (ORDER BY points) ORDER BY points;
WITH scores(points) AS (VALUES (10),(20),(20),(20),(40))
SELECT 'changed',points,rank() OVER w,percent_rank() OVER w,cume_dist() OVER w
FROM scores WINDOW w AS (ORDER BY points) ORDER BY points;
CREATE TEMP TABLE a(x text);
CREATE TEMP TABLE b(x text);
INSERT INTO a VALUES ('X'),('X'),('X'),('Y'),('Z'),('Z');
INSERT INTO b VALUES ('X'),('Y'),('Y');
CREATE TEMP VIEW delta AS
SELECT 'all' AS mode,x FROM (TABLE a EXCEPT ALL TABLE b) AS diff
UNION ALL
SELECT 'distinct',x FROM (TABLE a EXCEPT TABLE b) AS diff;
SELECT mode,x,count(*) FROM delta GROUP BY mode,x ORDER BY mode,x;
DELETE FROM b WHERE x='X';
SELECT 'changed',mode,count(*) FROM delta GROUP BY mode ORDER BY mode;
SQL

docker run --rm --network none --tmpfs /data/db --tmpfs /data/configdb \
  --entrypoint sh -i mongo:8.0.34 -ec '
  mongod --bind_ip 127.0.0.1 --fork --logpath /tmp/server.log >/dev/null
  mongosh --norc --quiet --file /dev/stdin
' <<'JS'
print("MongoDB|" + db.version())
const c = db.getCollection('scores')
c.insertMany([{_id:'A',scores:[5,25]}, {_id:'B',scores:[5,15]}, {_id:'C',scores:[20]}])
const criteria = {$gt:10, $lt:20}
for (const phase of ['original','changed']) {
  if (phase === 'changed') c.updateOne({_id:"A"}, {$set:{scores:[10,20]}})
  for (const [mode, scores] of [['separate',criteria], ['single',{$elemMatch:criteria}]]) {
    const selected = c.find({scores}).sort({_id:1}).toArray()
    print([phase,mode,selected.map(row => row._id).join(',')].join('|'))
  }
}
JS

python3 - <<'CHECK'
from itertools import accumulate
from platform import python_version

print("Python", python_version(), sep="|")
for state in ({}, {"retry": 7}):
    left, right = state.copy(), state.copy()
    for value in (3, 9):
        print("dict", state, value, left.get("retry", value), left,
              right.setdefault("retry", value), right, sep="|")
changes = [30, -20, 5]
print("base", list(accumulate(changes)), sep="|")
for initial in (100, 0):
    print("initial", initial, list(accumulate(changes, initial=initial)), sep="|")
CHECK
