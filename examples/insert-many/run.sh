#!/bin/sh
# MongoDB 매뉴얼의 영화 세 편을 두 개의 빈 컬렉션에 각각 넣는다.
# https://www.mongodb.com/ko-kr/docs/manual/reference/method/db.collection.insertmany/#insert-several-document-specifying-an-_id-field
set -eu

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

docker exec -i "$id" mongosh --norc --quiet --file /dev/stdin <<'JS'
const movies = [
  { _id: 13, title: "Inception", year: 2010 },
  { _id: 13, title: "The Dark Knight", year: 2008 },
  { _id: 14, title: "Interstellar", year: 2014 }
]
const demo = db.getSiblingDB("kste")
print(JSON.stringify({server: demo.version(), movies}))

for (const [name, options] of [["byDefault", {}], ["unordered", {ordered: false}]]) {
  const collection = demo.getCollection(name)
  try {
    collection.insertMany(movies, options)
    throw new Error("중복 키 오류가 발생하지 않았습니다.")
  } catch (error) {
    if (error.code !== 11000) throw error
    const stored = collection.find().sort({_id: 1}).toArray()
    const failedTitles = error.writeErrors.map(entry => movies[entry.index].title)
    print(JSON.stringify({options, code: error.code, failedTitles, insertedCount: error.result.insertedCount, stored}))
  }
}
JS
