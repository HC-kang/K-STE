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
CREATE TEMP TABLE accounts(n int PRIMARY KEY);
INSERT INTO accounts VALUES (2);
WITH added AS (
  INSERT INTO accounts VALUES(1),(2),(3) ON CONFLICT DO NOTHING RETURNING n
) SELECT 'first',array_agg(n ORDER BY n) FROM added;
SELECT 'saved',array_agg(n ORDER BY n) FROM accounts;
WITH added AS (
  INSERT INTO accounts VALUES(1),(2),(3) ON CONFLICT DO NOTHING RETURNING n
) SELECT 'second',count(*) FROM added;
SELECT 'saved',array_agg(n ORDER BY n) FROM accounts;
DELETE FROM accounts WHERE n=2;
WITH added AS (
  INSERT INTO accounts VALUES(1),(2),(3) ON CONFLICT DO NOTHING RETURNING n
) SELECT 'changed',array_agg(n ORDER BY n) FROM added;
CREATE TEMP TABLE sales(team text,amount int);
INSERT INTO sales VALUES('A',30),(NULL,20),(NULL,10);
CREATE TEMP VIEW report AS SELECT team, GROUPING(team) AS g, sum(amount) AS s
  FROM sales GROUP BY GROUPING SETS ((team),());
SELECT 'report',COALESCE(team,'NULL'),g,s FROM report ORDER BY g,team;
SELECT 'total',sum(s) FROM report;
UPDATE sales SET team='A' WHERE amount=10;
SELECT 'changed',COALESCE(team,'NULL'),g,s FROM report ORDER BY g,team;
SQL

docker run --rm --network none --tmpfs /data/db --tmpfs /data/configdb \
  --entrypoint sh -i mongo:8.0.34 -ec '
  mongod --bind_ip 127.0.0.1 --fork --logpath /tmp/server.log >/dev/null
  mongosh --norc --quiet --file /dev/stdin
' <<'JS'
print("MongoDB|" + db.version())
const c=db.getCollection('scores')
for (const values of [[7,3,7,7],[7,3,7,4]]) {
  c.deleteMany({})
  c.insertMany(['pull','pop'].map(_id=>({_id,values})))
  c.updateOne({_id:'pull'},{$pull:{values:7}})
  c.updateOne({_id:'pop'},{$pop:{values:1}})
  c.find().sort({_id:1}).forEach(x=>print([values,x._id,x.values].join('|')))
}
JS

python3 - <<'CHECK'
from itertools import batched, pairwise
from platform import python_version

print("Python", python_version(), sep="|")
for text in (" A  B ", " A   B "):
    print(repr(text), text.split(), text.split(' '), sep="|")
for chars in ("ABCDE", "ABCDEF"):
    print(chars, list(pairwise(chars)), list(batched(chars, 2)), sep="|")
CHECK
