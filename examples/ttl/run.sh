#!/bin/sh
# 공개 포트와 호스트 디렉터리 없이 새 인스턴스 안에서만 실행한다.
set -eu

case "${1-}" in
  ''|--compare) ;;
  *) echo "사용법: sh examples/ttl/run.sh [--compare]" >&2; exit 2 ;;
esac
if [ "$#" -gt 1 ]; then
  echo "사용법: sh examples/ttl/run.sh [--compare]" >&2
  exit 2
fi

id=$(docker run --rm --detach --network none --tmpfs /data/db --tmpfs /data/configdb \
  mongo:8.0.34 --bind_ip 127.0.0.1)
trap 'docker stop --time 12 "$id" >/dev/null' EXIT
trap 'exit 1' HUP INT TERM

tries=0
until docker exec "$id" mongosh --norc --quiet --eval 'db.runCommand({ping: 1}).ok' 2>/dev/null | grep -qx 1; do
  tries=$((tries + 1))
  if [ "$tries" -ge 15 ]; then
    echo "임시 MongoDB가 시작하지 않았습니다." >&2
    exit 1
  fi
  sleep 1
done

if [ "${1-}" = --compare ]; then
  docker exec -i "$id" mongosh --norc --quiet --file /dev/stdin < "$(dirname "$0")/compare.js"
  exit 0
fi

docker exec "$id" mongosh --norc --quiet --eval '
const coll = db.getSiblingDB("kste_demo").examples
coll.createIndex({createdAt: 1}, {expireAfterSeconds: 60})
const createdAt = new Date()
const age = () => Date.now() - createdAt.getTime()
const waitUntil = ms => sleep(Math.max(0, ms - age()))
const observe = () => {
  const elapsedMs = age()
  const rows = coll.find({}, {_id: 1, updated: 1, createdAt: 1}).sort({_id: 1}).toArray()
  print(JSON.stringify({elapsedMs, rows}))
  return rows.length
}
coll.insertMany([{_id: "untouched", createdAt}, {_id: "edited", createdAt}])
print(JSON.stringify({server: db.version(), index: coll.getIndexes().find(i => i.key.createdAt)}))
observe()
waitUntil(50000)
const edit = coll.updateOne({_id: "edited"}, {$set: {updated: true}})
if (edit.modifiedCount !== 1) throw Error("문서 한 건을 바꾸지 못했습니다.")
observe()
waitUntil(61000)
if (observe()) {
  while (age() < 150000 && coll.countDocuments({}) > 0) sleep(500)
  observe()
}
void 0
'
