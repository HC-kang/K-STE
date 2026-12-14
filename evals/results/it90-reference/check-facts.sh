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
CREATE TEMP TABLE inventory(n int);
INSERT INTO inventory VALUES(12);
BEGIN;
UPDATE inventory SET n=n+5;
SAVEPOINT a;
UPDATE inventory SET n=n-4;
SELECT 'before rollback',n FROM inventory;
ROLLBACK TO a;
SELECT 'after rollback',n FROM inventory;
UPDATE inventory SET n=n+2;
COMMIT;
SELECT 'saved',n FROM inventory;
UPDATE inventory SET n=12;
BEGIN;
SAVEPOINT a;
UPDATE inventory SET n=n+5;
UPDATE inventory SET n=n-4;
ROLLBACK TO a;
UPDATE inventory SET n=n+2;
COMMIT;
SELECT 'changed',n FROM inventory;
SELECT 'empty', 5=ANY(ARRAY[]::integer[]), 5=ALL(ARRAY[]::integer[]);
SELECT 'one', 5=ANY(ARRAY[5]), 5=ALL(ARRAY[5]);
SELECT 'two', 5=ANY(ARRAY[5,6]), 5=ALL(ARRAY[5,6]);
SQL

docker run --rm --network none --tmpfs /data/db --tmpfs /data/configdb \
  --entrypoint sh -i mongo:8.0.34 -ec '
  mongod --bind_ip 127.0.0.1 --fork --logpath /tmp/server.log >/dev/null
  mongosh --norc --quiet --file /dev/stdin
' <<'JS'
print("MongoDB|" + db.version())
const c=db.getCollection('inventory')
c.insertOne({_id:1,stock:10})
for (const [key,opts] of [['first',{}],['second',{returnDocument:'after'}],['changed',{}]]) {
  const result=c.findOneAndUpdate({_id:1},{$inc:{stock:3}},opts)
  print([key,result.stock,c.findOne({_id:1}).stock].join('|'))
}
JS

python3 - <<'CHECK'
from itertools import compress
from platform import python_version
from statistics import mode, multimode

print("Python",python_version(),sep="|")
for selector in [[1,0,1],[1,0,1,0,1],[1,0,1,1,0]]:
    print(selector,list(compress("ABCDE",selector)),sep="|")
for data in ["BAABC","ABCBA","CBBAA"]:
    print(data, mode(data), multimode(data), sep="|")
CHECK
