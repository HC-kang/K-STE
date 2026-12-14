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
CREATE TEMP TABLE customers(id text);
INSERT INTO customers VALUES ('A'),('B'),('C');
CREATE TEMP TABLE orders(id text, paid boolean);
INSERT INTO orders VALUES ('A',true),('A',false),('B',false);
CREATE TEMP VIEW filtering AS
SELECT 'on' AS stage,c.id,o.paid FROM customers c LEFT JOIN orders o ON o.id=c.id AND o.paid
UNION ALL
SELECT 'where',c.id,o.paid FROM customers c LEFT JOIN orders o ON o.id=c.id WHERE o.paid;
SELECT * FROM filtering ORDER BY stage,id;
UPDATE orders SET paid = true WHERE id='B';
SELECT 'changed',stage,count(*) FROM filtering GROUP BY stage ORDER BY stage;
CREATE TEMP TABLE readings(h int, v int);
INSERT INTO readings VALUES (1,8),(2,3),(3,6);
CREATE TEMP VIEW last_reading AS
SELECT h,last_value(v) OVER (ORDER BY h) AS by_row,
last_value(v) OVER (ORDER BY h ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS whole
FROM readings;
SELECT 'frame',* FROM last_reading ORDER BY h;
INSERT INTO readings VALUES (4,2);
SELECT 'changed-frame',* FROM last_reading WHERE h=2;
SQL

docker run --rm --network none --tmpfs /data/db --tmpfs /data/configdb \
  --entrypoint sh -i mongo:8.0.34 -ec '
  mongod --bind_ip 127.0.0.1 --fork --logpath /tmp/server.log >/dev/null
  mongosh --norc --quiet --file /dev/stdin
' <<'JS'
print("MongoDB|" + db.version())
const c = db.getCollection('orders')
c.insertMany([{_id:1,amounts:[20,30]}, {_id:2,amounts:[40]}])
const projected = c.aggregate([
  {$project:{amt:{$sum:"$amounts"}}}, {$sort:{_id:1}}
]).toArray()
print("project|" + projected.map(x => x.amt).join("|"))
const group = [{$group:{_id:null,amt:{$sum:"$amounts"}}}]
print("group|" + c.aggregate(group).next().amt)
c.updateOne({_id:2},{$set:{amounts:40}})
print("changed-group|" + c.aggregate(group).next().amt)
JS

python3 - <<'CHECK'
from bisect import bisect_left, bisect_right
from collections import Counter
from platform import python_version

print("Python", python_version(), sep="|")
for first in [2, 5]:
    numbers = [first,5,5,5,9]
    print("insert", first, bisect_left(numbers,5), bisect_right(numbers,5), sep="|")
for num in [2, 5]:
    available = Counter(A=5, B=3, C=num)
    requested = Counter(A=2, B=3, C=4)
    print("minus", num, sorted((available - requested).items()), sep="|")
    available.subtract(requested)
    print("subtract", num, sorted(available.items()), sep="|")
CHECK
