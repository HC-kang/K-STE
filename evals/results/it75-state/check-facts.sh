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
WITH names(id,label) AS (VALUES ('A',NULL),('B',''),('C','하늘'))
SELECT 'name',id,quote_nullable(coalesce(label,'손님')),coalesce(nullif(label,''),'손님')
FROM names ORDER BY id;
WITH names(label) AS (VALUES (NULL),(''),(''))
SELECT 'names-changed',count(*) FILTER (WHERE coalesce(label,'손님')='손님'),
count(*) FILTER (WHERE coalesce(nullif(label,''),'손님')='손님') FROM names;
CREATE TEMP TABLE readings(device text, h int, temp int);
INSERT INTO readings VALUES ('A',9,18),('A',10,20),('A',10,22),('B',9,15),('B',10,14);
-- 동률을 풀도록 온도 정렬을 추가한 두 출력은 가능한 결과를 보이는 대조다.
SELECT DISTINCT ON (device) 'observed',device,h,temp FROM readings ORDER BY device,h DESC;
SELECT DISTINCT ON (device) 'tie-lower',device,h,temp FROM readings ORDER BY device,h DESC,temp;
SELECT DISTINCT ON (device) 'tie-higher',device,h,temp FROM readings ORDER BY device,h DESC,temp DESC;
UPDATE readings SET h=11 WHERE temp=22;
SELECT DISTINCT ON (device) 'changed',device,h,temp FROM readings ORDER BY device,h DESC;
SQL

docker run --rm --network none --tmpfs /data/db --tmpfs /data/configdb \
  --entrypoint sh -i mongo:8.0.34 -ec '
  mongod --bind_ip 127.0.0.1 --fork --logpath /tmp/server.log >/dev/null
  mongosh --norc --quiet --file /dev/stdin
' <<'JS'
print("MongoDB|" + db.version())
const c = db.getCollection('notes')
c.insertMany([{_id:'A'}, {_id:'B',note:null}, {_id:'C',note:''}])
for (const phase of ['original','changed']) {
  if (phase === 'changed') c.updateOne({_id:"A"}, {$set:{note:null}})
  for (const [mode, note] of [['null',null], ['exists',{$exists:true}]]) {
    const selected = c.find({note}).sort({_id:1}).toArray()
    print([phase,mode,selected.map(row => row._id).join(',')].join('|'))
  }
}
JS

python3 - <<'CHECK'
from platform import python_version

print("Python", python_version(), sep="|")
for operation in ("replace", "append"):
    a = [[1], [2]]
    b = a.copy()
    b[0].append(3)
    print("first", a, b, sep="|")
    if operation == "replace":
        b[1] = [4]
    else:
        b[1].append(4)
    print(operation, a, b, sep="|")
for n in (-7, -8):
    print("floor", n, n // 3, n % 3, (n // 3) * 3 + n % 3, sep="|")
CHECK
