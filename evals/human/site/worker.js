// 업무 글 읽기 조사 Worker. 정적 파일은 public/에서 나가고, /api/*만 여기로 온다.
// 판 이름과 정답은 survey.json에만 있고, 독자에게는 배정된 글과 질문만 보낸다.
import S from "./survey.json";

const ROLES = ["dev", "other"];
const QS = [...S.items.flatMap(it => it.qs), ...S.bench.map(b => ({ ...b, type: "choice" }))];
const SCHEMA = "CREATE TABLE IF NOT EXISTS resp (id TEXT PRIMARY KEY, mask TEXT NOT NULL, role TEXT NOT NULL, started_at TEXT NOT NULL, ans TEXT, memo TEXT, sec TEXT, done_at TEXT)";

const json = (d, status = 200) =>
  new Response(JSON.stringify(d), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
const code = id => id.replace(/-/g, "").slice(0, 6).toUpperCase();

let ready = null;
const ensure = db => (ready ??= db.exec(SCHEMA).catch(e => { ready = null; throw e; }));

// 독자마다 글 절반을 무작위로 kste판으로 준다. 한 독자는 한 메모의 두 판을 보지 않는다.
function newMask() {
  const m = S.items.map((_, i) => (i < S.items.length / 2 ? "1" : "0"));
  const r = crypto.getRandomValues(new Uint32Array(m.length));
  for (let i = m.length - 1; i > 0; i--) { const j = r[i] % (i + 1); [m[i], m[j]] = [m[j], m[i]]; }
  return m.join("");
}

const publicSurvey = mask => ({
  items: S.items.map((it, i) => ({
    scene: it.scene,
    text: it.text[mask[i] === "1" ? "kste" : "base"],
    qs: it.qs.map(({ n, q, type, opts }) => ({ n, q, type, opts })),
  })),
  bench: S.bench.map(({ n, s, q, opts }) => ({ n, s, q, opts })),
  na: S.na,
});

function validAnswers(ans) {
  if (!ans || typeof ans !== "object" || Object.keys(ans).length !== QS.length) return false;
  return QS.every(q => {
    const a = ans[q.n];
    if (q.type === "choice") return Number.isInteger(a) && a >= 0 && a < q.opts.length;
    if (q.type === "number") return a === "na" || (typeof a === "number" && a >= 0 && a <= 100);
    return typeof a === "string" && a.trim() !== "" && a.length <= 500;
  });
}
const flatStrings = (o, max) => o && typeof o === "object" && Object.values(o).every(v => typeof v === "string" && v.length <= max);
const flatNumbers = o => o && typeof o === "object" && Object.values(o).every(v => typeof v === "number" && v >= 0);

async function body(req) {
  const t = await req.text();
  if (t.length > 20000) throw new Error("too large");
  return JSON.parse(t);
}

function authorized(req, env) {
  const given = new TextEncoder().encode((req.headers.get("authorization") || "").replace(/^Bearer /, ""));
  const want = new TextEncoder().encode(env.RESULTS_KEY || "");
  return want.length > 0 && given.length === want.length && crypto.subtle.timingSafeEqual(given, want);
}

export default {
  async fetch(req, env) {
    const { pathname } = new URL(req.url);
    try {
      if (pathname === "/api/start" && req.method === "POST") {
        const { role } = await body(req);
        if (!ROLES.includes(role)) return json({ error: "role" }, 400);
        await ensure(env.DB);
        const id = crypto.randomUUID(), mask = newMask();
        await env.DB.prepare("INSERT INTO resp (id, mask, role, started_at) VALUES (?, ?, ?, ?)")
          .bind(id, mask, role, new Date().toISOString()).run();
        return json({ id, ...publicSurvey(mask) });
      }
      if (pathname === "/api/submit" && req.method === "POST") {
        const { id, ans, memo = {}, sec = {} } = await body(req);
        if (typeof id !== "string" || !validAnswers(ans) || !flatStrings(memo, 1000) || !flatNumbers(sec)) return json({ error: "invalid" }, 400);
        await ensure(env.DB);
        const r = await env.DB.prepare("UPDATE resp SET ans = ?, memo = ?, sec = ?, done_at = ? WHERE id = ? AND done_at IS NULL")
          .bind(JSON.stringify(ans), JSON.stringify(memo), JSON.stringify(sec), new Date().toISOString(), id).run();
        if (r.meta.changes !== 1) {
          const done = await env.DB.prepare("SELECT done_at FROM resp WHERE id = ?").bind(id).first();
          return done?.done_at ? json({ code: code(id) }) : json({ error: "unknown id" }, 404);  // 같은 제출을 다시 보내면 코드만 돌려준다.
        }
        return json({ code: code(id) });
      }
      if (pathname === "/api/export" && req.method === "GET") {
        if (!authorized(req, env)) return json({ error: "unauthorized" }, 401);
        await ensure(env.DB);
        const { results } = await env.DB.prepare("SELECT * FROM resp ORDER BY started_at").all();
        return json({ survey: S, rows: results.map(r => ({ ...r, code: code(r.id), ans: JSON.parse(r.ans || "null"), memo: JSON.parse(r.memo || "{}"), sec: JSON.parse(r.sec || "{}") })) });
      }
      return json({ error: "not found" }, 404);
    } catch (e) {
      return json({ error: e instanceof SyntaxError ? "bad json" : "server" }, e instanceof SyntaxError ? 400 : 500);
    }
  },
};
