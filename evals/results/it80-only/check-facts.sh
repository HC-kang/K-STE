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
CREATE TEMP TABLE scores(num int, score int);
INSERT INTO scores VALUES(1,90),(2,80),(3,80),(4,70);
SELECT 'ties-by-score',array_agg(num ORDER BY num) FROM
  (SELECT num FROM scores ORDER BY score DESC FETCH FIRST 2 ROWS WITH TIES) AS t;
SELECT 'ties-by-number',array_agg(num ORDER BY num) FROM
  (SELECT num FROM scores ORDER BY score DESC,num FETCH FIRST 2 ROWS WITH TIES) AS t;
SELECT 'ties-changed',array_agg(num ORDER BY num) FROM
  (SELECT num FROM scores ORDER BY score DESC,num DESC FETCH FIRST 2 ROWS WITH TIES) AS t;
CREATE TEMP TABLE orders(num int,team text,amount int);
INSERT INTO orders VALUES(1,'A',10),(2,'A',20),(3,'B',50);
CREATE TEMP VIEW totals AS
  SELECT num,SUM(amount) OVER (PARTITION BY team) AS total FROM orders;
SELECT 'group', team, sum(amount) FROM orders GROUP BY team ORDER BY team;
SELECT 'individual',array_agg(total ORDER BY num),sum(total) FROM totals;
UPDATE orders SET amount=25 WHERE num=3;
INSERT INTO orders VALUES(4,'B',25);
SELECT 'changed',array_agg(total ORDER BY num),sum(total) FROM totals;
SQL

docker run --rm --network none --tmpfs /data/db --tmpfs /data/configdb \
  --entrypoint sh -i mongo:8.0.34 -ec '
  mongod --bind_ip 127.0.0.1 --fork --logpath /tmp/server.log >/dev/null
  mongosh --norc --quiet --file /dev/stdin
' <<'JS'
print("MongoDB|" + db.version())
const c=db.getCollection('teams')
c.insertMany(["A","B","C"].map(_id=>({_id,team:"R",open:_id!=="B"})))
function run(label) {
  const out = c.updateMany({team:"R"},{$set:{open:true}})
  print([label,out.matchedCount,out.modifiedCount,...c.find().sort({_id:1}).toArray().map(x=>x.open)].join("|"))
}
run("first")
run("repeat")
c.updateMany({_id:{$in:["A","C"]}},{$set:{open:false}})
run("changed")
JS

python3 - <<'CHECK'
from collections import ChainMap
from itertools import groupby
from platform import python_version

print("Python", python_version(), sep="|")
for original in ("AABAA", "AABAB"):
    for chars in (original, "".join(sorted(original))):
        print(chars, [(key, len(list(batch))) for key, batch in groupby(chars)], sep="|")

for delete in (True, False):
    user, default = {}, {"size": 12}
    config = ChainMap(user, default)
    print("start", config["size"], user, default, sep="|")
    config["size"] = 18
    print("set", config["size"], user, default, sep="|")
    if delete:
        del config["size"]
    else:
        default["size"] = 14
    print("delete" if delete else "changed", config["size"], user, default, sep="|")
CHECK
