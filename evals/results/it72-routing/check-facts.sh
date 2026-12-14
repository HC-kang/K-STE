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
CREATE TEMP VIEW a(n, city) AS VALUES (12,'서울'),(13,'대전');
CREATE TEMP VIEW b(n, city) AS VALUES (12,'부산'),(13,'대전');
SELECT 'union',n,city FROM (TABLE a UNION TABLE b) AS customers ORDER BY n,city;
SELECT 'all',n,city FROM (TABLE a UNION ALL TABLE b) AS customers ORDER BY n,city;
SELECT 'ids-only-union',count(*) FROM (SELECT n FROM a UNION SELECT n FROM b) AS customers;
SELECT 'ids-only-all',count(*) FROM (SELECT n FROM a UNION ALL SELECT n FROM b) AS customers;
WITH logs(day,visits) AS (VALUES (3,100),(4,120),(6,150))
SELECT 'lag', day, visits, visits - lag(visits) OVER (ORDER BY day) FROM logs ORDER BY day;
WITH logs(day,visits) AS (VALUES (3,100),(4,120),(5,160),(6,150))
SELECT 'lag2', day, visits, visits - lag(visits) OVER (ORDER BY day) FROM logs ORDER BY day;
SQL

docker run --rm --network none --tmpfs /data/db --tmpfs /data/configdb \
  --entrypoint sh -i mongo:8.0.34 -ec '
  mongod --bind_ip 127.0.0.1 --fork --logpath /tmp/server.log >/dev/null
  mongosh --norc --quiet --file /dev/stdin
' <<'JS'
print("MongoDB|" + db.version())
for (const second of ["green","blue"]) {
  const c = db.getCollection(second)
  c.insertMany(["blue", second, "blue"].map(color => ({tags:["red", color]})))
  const [result] = c.aggregate([{$group: {_id: null, tags: {$addToSet: "$tags"}}}]).toArray()
  // 서버가 정한 순서를 전제하지 않도록 출력할 때만 정렬한다.
  print("set|" + JSON.stringify(result.tags.sort()))
}
JS

python3 - <<'PY'
from collections import deque
from platform import python_version
from statistics import median, median_low

print("Python", python_version(), sep="|")
for data in ([10, 1, 15, 4], [8, 1, 6, 3, 10]):
    print("median", sorted(data), median(data), median_low(data), sep="|")
for order in ("XY","YX"):
    q = deque("ABC", maxlen=3)
    for letter in order:
        if letter == "X":
            q.appendleft(letter)
        else:
            q.append(letter)
        print("deque", order, letter, "".join(q), sep="|")
PY
