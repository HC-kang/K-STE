#!/bin/sh
# 두 서버는 외부 포트와 호스트 파일 없이 각자 임시 데이터를 쓴다.
set -eu

docker run --rm --network none -i --user postgres --entrypoint sh postgres:17-alpine -ec '
  export PGDATA="$(mktemp -d)"
  initdb -D "$PGDATA" --no-locale --encoding=UTF8 >/dev/null 2>&1
  pg_ctl -D "$PGDATA" -l "$PGDATA/server.log" -o "-h 127.0.0.1" -w start >/dev/null
  psql -X -qAt -v ON_ERROR_STOP=1 -d postgres
  pg_ctl -D "$PGDATA" -m fast -w stop >/dev/null
' <<'SQL'
SELECT 'PostgreSQL', current_setting('server_version');
WITH example(salary) AS (VALUES (3500),(3900),(4200),(4500),(4800),(4800))
SELECT 'window', salary, sum(salary) OVER (ORDER BY salary) FROM example;
WITH example(salary) AS (VALUES (100),(200),(200),(300))
SELECT 'window2', salary, sum(salary) OVER (ORDER BY salary) FROM example;
WITH waits(n, wait_seconds) AS (
  VALUES (1,0),(1,NULL),(1,30),(1,60),(2,0),(2,NULL),(2,NULL),(2,60)
)
SELECT 'nulls', n, count(*), count(wait_seconds), avg(wait_seconds)::int
  FROM waits GROUP BY n ORDER BY n;
WITH orders(store, amount) AS (
  VALUES ('A',40),('A',70),('B',50),('B',60),('C',49),('C',50),('C',50)
)
SELECT 'having', store, sum(amount)
  FROM orders WHERE amount >= 50 GROUP BY store HAVING sum(amount) >= 100 ORDER BY store;
SQL

docker run --rm --network none --tmpfs /data/db --tmpfs /data/configdb \
  --entrypoint sh -i mongo:8.0.34 -ec '
  mongod --bind_ip 127.0.0.1 --fork --logpath /tmp/server.log >/dev/null
  mongosh --norc --quiet --file /dev/stdin
' <<'JS'
print("MongoDB|" + db.version())
for (const [name, colors] of [
  ["unwind", [["red", "blue"], ["green"], []]],
  ["unwind2", [["red", "blue", "green"], [], []]]
]) {
  const items = db.getCollection(name)
  items.insertMany(colors.map((color, i) => ({_id: "ABC"[i], color})))
  for (const option of ["$color", {path: "$color", preserveNullAndEmptyArrays: true}]) {
    const rows = items.aggregate([{$unwind: option}]).toArray()
    print([name, typeof option === "string" ? "default" : "keep", rows.length,
      rows.map(row => row._id).sort().join("")].join("|"))
  }
}
JS

python3 - <<'PY'
from itertools import groupby
from platform import python_version

print("Python", python_version(), sep="|")
squares = []
for x in range(5):
    squares.append(lambda: x**2)
print("binding", squares[2](), squares[4](), sep="|")
x = 3
print("binding2", squares[0](), squares[4](), sep="|")
for cities in ("서울 서울 부산 서울", "부산 서울 부산 부산 서울"):
    print("groups", *(f"{city} {len(list(rows))}" for city, rows in groupby(cities.split())), sep="|")
PY
