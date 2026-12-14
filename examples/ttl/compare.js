// 같은 서버와 인덱스에서 두 문서의 기준 시각을 약 30초 벌린다.
const coll = db.getSiblingDB("kste_demo").examples
coll.createIndex({createdAt: 1}, {expireAfterSeconds: 60})
const index = coll.getIndexes().find(i => i.key.createdAt)
print(JSON.stringify({server: db.version(), index}))

function insert(_id) {
  const doc = {_id, createdAt: new Date()}
  coll.insertOne(doc)
  return doc
}

function waitForAge(doc, ms) {
  sleep(Math.max(0, doc.createdAt.getTime() + ms - Date.now()))
}

function observe(doc, targetMs) {
  waitForAge(doc, targetMs)
  const startMs = Date.now() - doc.createdAt.getTime()
  const row = coll.findOne({_id: doc._id})
  const endMs = Date.now() - doc.createdAt.getTime()
  print(JSON.stringify({doc, targetMs, startMs, endMs, row}))
}

const first = insert("A")
observe(first, 0)
waitForAge(first, 30000)
const second = insert("B")
observe(second, 0)
for (const targetMs of [61000, 100000]) {
  observe(first, targetMs)
  observe(second, targetMs)
}
