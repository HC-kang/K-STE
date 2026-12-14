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
SELECT 'series',stop,ARRAY(SELECT generate_series(2,stop,3)) FROM (VALUES (8),(9)) AS a(stop);
CREATE TEMP TABLE orders(amount int,paid bool);
INSERT INTO orders VALUES(20,true),(40,true),(60,false);
SELECT 'filter',COUNT(*) FILTER (WHERE paid), SUM(amount) FROM orders;
SELECT 'where',COUNT(*), SUM(amount) FROM orders WHERE paid;
UPDATE orders SET paid=false WHERE amount=40;
SELECT 'filter-changed',COUNT(*) FILTER (WHERE paid), SUM(amount) FROM orders;
SELECT 'where-changed',COUNT(*), SUM(amount) FROM orders WHERE paid;
SQL

docker run --rm --network none --tmpfs /data/db --tmpfs /data/configdb \
  --entrypoint sh -i mongo:8.0.34 -ec '
  mongod --bind_ip 127.0.0.1 --fork --logpath /tmp/server.log >/dev/null
  mongosh --norc --quiet --file /dev/stdin
' <<'JS'
print("MongoDB|" + db.version())
const c = db.getCollection("baskets")
c.insertOne({_id:9,items:[4,6,8,10,12]})
for (const n of [-2,-3]) {
  const result = c.aggregate([{$project: {
      _id:0, last: {$slice:["$items",n]}, one: {$slice:["$items",n,1]}
  }}]).toArray()[0]
  print([n, JSON.stringify(result.last), JSON.stringify(result.one)].join("|"))
}
JS

python3 - <<'CHECK'
from platform import python_version

print("Python", python_version(), sep="|")
for end in (8, 9):
    print("range", end, list(range(2, end, 3)), sep="|")
for row in ([0, 1, 0, 2], [1, 0, 2, 3]):
    for func in (any, all):
        values = iter(row)
        print(row, func.__name__, func(values), next(values), list(values), sep="|")
CHECK

node - <<'NODE'
console.log("Node.js|" + process.version)
for (const k of [3, 2]) {
  const a = [10, 20, 30, 40, 50], b = a.slice()
  console.log([k, ...[a.slice(1,k), a, b.splice(1,k), b].map(x => JSON.stringify(x))].join('|'))
}
NODE
