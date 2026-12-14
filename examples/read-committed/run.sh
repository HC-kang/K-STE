#!/bin/sh
# PostgreSQL 자습서의 두 계좌에 초기 잔액을 정하고 두 연결에서 이체와 조회를 실행한다.
set -eu

docker run --rm --network none -i --user postgres --entrypoint sh postgres:17-alpine -ec '
  export PGDATA="$(mktemp -d)"
  initdb -D "$PGDATA" --no-locale --encoding=UTF8 >/dev/null 2>&1
  pg_ctl -D "$PGDATA" -l "$PGDATA/server.log" -o "-h 127.0.0.1" -w start >/dev/null
  psql -X -qAt -v ON_ERROR_STOP=1 -d postgres
  pg_ctl -D "$PGDATA" -m fast -w stop >/dev/null
' <<'SQL'
SELECT 'PostgreSQL', current_setting('server_version');
CREATE TABLE accounts(name text PRIMARY KEY, balance int);
INSERT INTO accounts VALUES ('Alice', 500), ('Bob', 300);
CREATE VIEW balances AS
SELECT max(balance) FILTER (WHERE name = 'Alice') AS alice,
       max(balance) FILTER (WHERE name = 'Bob') AS bob, sum(balance) AS total
  FROM accounts;
SELECT 'before', * FROM balances;

CREATE PROCEDURE transfer() LANGUAGE SQL AS $$
  UPDATE accounts SET balance = balance - 100 WHERE name = 'Alice';
  UPDATE accounts SET balance = balance + 100 WHERE name = 'Bob';
$$;

CREATE PROCEDURE check_transfer() LANGUAGE plpgsql AS $$
BEGIN
  IF NOT EXISTS (SELECT FROM balances WHERE alice = 400 AND bob = 400) THEN
    RAISE EXCEPTION 'transfer failed';
  END IF;
END $$;

BEGIN ISOLATION LEVEL READ COMMITTED READ ONLY;
SELECT balance AS a FROM accounts WHERE name = 'Alice' \gset
\! psql -X -q -v ON_ERROR_STOP=1 -d postgres -c 'CALL transfer()'
SELECT balance AS b FROM accounts WHERE name = 'Bob' \gset
SELECT 'Read Committed', 'Alice first', :a, :b, :a + :b;
COMMIT;
SELECT 'after', * FROM balances;
CALL check_transfer();

UPDATE accounts SET balance = CASE name WHEN 'Alice' THEN 500 ELSE 300 END;
BEGIN ISOLATION LEVEL READ COMMITTED READ ONLY;
SELECT balance AS b FROM accounts WHERE name = 'Bob' \gset
\! psql -X -q -v ON_ERROR_STOP=1 -d postgres -c 'CALL transfer()'
SELECT balance AS a FROM accounts WHERE name = 'Alice' \gset
SELECT 'Read Committed', 'Bob first', :b, :a, :b + :a;
COMMIT;
SELECT 'after', * FROM balances;
CALL check_transfer();

UPDATE accounts SET balance = CASE name WHEN 'Alice' THEN 500 ELSE 300 END;
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SELECT balance AS a FROM accounts WHERE name = 'Alice' \gset
\! psql -X -q -v ON_ERROR_STOP=1 -d postgres -c 'CALL transfer()'
SELECT balance AS b FROM accounts WHERE name = 'Bob' \gset
SELECT 'Repeatable Read', 'Alice first', :a, :b, :a + :b;
COMMIT;
SELECT 'after', * FROM balances;
CALL check_transfer();
SQL
