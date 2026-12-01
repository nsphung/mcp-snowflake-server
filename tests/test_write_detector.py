import pytest
import sqlparse

from mcp_snowflake_server.write_detector import SQLWriteDetector


@pytest.fixture
def detector() -> SQLWriteDetector:
    return SQLWriteDetector()


def test_select_not_write(detector: SQLWriteDetector) -> None:
    result = detector.analyze_query("SELECT 1")
    assert result["contains_write"] is False
    assert result["write_operations"] == set()
    assert result["has_cte_write"] is False


def test_execute_immediate_write(detector: SQLWriteDetector) -> None:
    result = detector.analyze_query('EXECUTE IMMEDIATE "DROP TABLE my_important_table";')
    assert result["contains_write"] is True
    assert "EXECUTE IMMEDIATE" in result["write_operations"]


def test_execute_with_variable_payload(detector: SQLWriteDetector) -> None:
    """EXECUTE IMMEDIATE using a variable is still flagged"""
    result = detector.analyze_query("SET @sql = 'DELETE'; EXECUTE IMMEDIATE @sql")
    assert result["contains_write"] is True
    assert "EXECUTE IMMEDIATE" in result["write_operations"]


def test_execute_immediate_dollar_dollar(detector: SQLWriteDetector) -> None:
    result = detector.analyze_query("EXECUTE IMMEDIATE $$INSERT INTO foo VALUES (1)$$")
    assert result["contains_write"] is True
    assert "EXECUTE IMMEDIATE" in result["write_operations"]


def test_execute_immediate_case_insensitive(detector: SQLWriteDetector) -> None:
    result = detector.analyze_query('execute immediate "DROP TABLE my_important_table";')
    assert result["contains_write"] is True
    assert "EXECUTE IMMEDIATE" in result["write_operations"]


def test_execute_task_write(detector: SQLWriteDetector) -> None:
    result = detector.analyze_query("EXECUTE TASK my_task")
    assert result["contains_write"] is True
    assert "EXECUTE TASK" in result["write_operations"]


def test_execute_without_qualifier_immediate(detector: SQLWriteDetector) -> None:
    """Test line 122: operations.add("EXECUTE") when EXECUTE has no IMMEDIATE/TASK qualifier"""
    result = detector.analyze_query("EXECUTE @sql_variable")
    assert result["contains_write"] is True
    assert "EXECUTE" in result["write_operations"]


def test_call_write(detector: SQLWriteDetector) -> None:
    result = detector.analyze_query("CALL my_stored_procedure()")
    assert result["contains_write"] is True
    assert "CALL" in result["write_operations"]


def test_call_case_insensitive(detector: SQLWriteDetector) -> None:
    result = detector.analyze_query("call my_proc(1, 2)")
    assert result["contains_write"] is True
    assert "CALL" in result["write_operations"]


def test_find_dynamic_execution_returns_empty_for_select(detector: SQLWriteDetector) -> None:
    statement = sqlparse.parse("SELECT 1")[0]
    assert detector._find_dynamic_execution(statement) == set()


def test_empty_query(detector: SQLWriteDetector) -> None:
    result = detector.analyze_query("")
    assert result["contains_write"] is False


def test_whitespace_query(detector: SQLWriteDetector) -> None:
    result = detector.analyze_query("   ")
    assert result["contains_write"] is False


@pytest.mark.parametrize("keyword", ["INSERT", "UPDATE", "DELETE", "MERGE", "UPSERT", "REPLACE"])
def test_dml_write_detected(detector: SQLWriteDetector, keyword: str) -> None:
    result = detector.analyze_query(f"{keyword} INTO foo VALUES (1)")
    assert result["contains_write"] is True
    assert keyword in result["write_operations"]


@pytest.mark.parametrize("keyword", ["CREATE", "ALTER", "DROP", "TRUNCATE", "RENAME"])
def test_ddl_detected(detector: SQLWriteDetector, keyword: str) -> None:
    result = detector.analyze_query(f"{keyword} TABLE foo (id INT)")
    assert result["contains_write"] is True


@pytest.mark.parametrize("keyword", ["GRANT", "REVOKE"])
def test_dcl_detected(detector: SQLWriteDetector, keyword: str) -> None:
    result = detector.analyze_query(f"{keyword} SELECT ON foo TO user1")
    assert result["contains_write"] is True
    assert keyword in result["write_operations"]


@pytest.mark.parametrize(
    "query",
    [
        "GRANT SELECT ON TABLE secret TO ROLE analyst",
        "REVOKE SELECT ON TABLE secret FROM ROLE analyst",
        "grant select on table secret to role analyst",
        "CALL dangerous_proc()",
        "USE ROLE ACCOUNTADMIN",
        "USE SECONDARY ROLES ALL",
        "SELECT 1; GRANT SELECT ON TABLE secret TO ROLE analyst",
    ],
)
def test_dcl_and_session_bypass_blocked(detector: SQLWriteDetector, query: str) -> None:
    """Regression for GHSA-vr4q-qmpf-6m9g."""
    assert detector.analyze_query(query)["contains_write"] is True


def test_cte_write_detected(detector: SQLWriteDetector) -> None:
    result = detector.analyze_query("WITH x AS (INSERT INTO foo VALUES (1)) SELECT * FROM x")
    assert result["has_cte_write"] is True
    assert result["contains_write"] is True
    assert result["write_operations"] == {"CTE_WRITE", "INSERT"}


def test_case_insensitive(detector: SQLWriteDetector) -> None:
    result = detector.analyze_query("insert into foo values (1)")
    assert result["contains_write"] is True


def test_has_cte_detected(detector: SQLWriteDetector) -> None:
    statement = sqlparse.parse("WITH c AS (SELECT 1) SELECT * FROM c")[0]
    assert detector._has_cte(statement) is True


def test_analyze_query_adds_cte_write_when_helpers_report_it(
    detector: SQLWriteDetector, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(detector, "_has_cte", lambda _stmt: True)
    monkeypatch.setattr(detector, "_analyze_cte", lambda _stmt: True)
    monkeypatch.setattr(detector, "_find_write_operations", lambda _stmt: set())

    result = detector.analyze_query("SELECT 1")
    assert result["has_cte_write"] is True
    assert result["contains_write"] is True
    assert "CTE_WRITE" in result["write_operations"]


def test_analyze_cte_returns_false_without_write(detector: SQLWriteDetector) -> None:
    statement = sqlparse.parse("WITH c AS (SELECT 1) SELECT * FROM c")[0]
    assert detector._analyze_cte(statement) is False


def test_analyze_cte_returns_true_with_write(detector: SQLWriteDetector) -> None:
    """Test line 93: _analyze_cte returns True when a write keyword is found in CTE"""
    statement = sqlparse.parse("WITH DELETE AS (SELECT 1) SELECT * FROM c")[0]
    assert detector._analyze_cte(statement) is True


@pytest.mark.parametrize(
    "query",
    [
        "WITH dup AS (SELECT k FROM t), n AS (SELECT a FROM u WHERE DELETE_FLAG = 0) "
        "SELECT COUNT(*) FROM n",
        "WITH dup AS (SELECT k FROM t), n AS (SELECT REPLACE(a, 'b', 'c') AS v FROM u) "
        "SELECT COUNT(*) FROM n",
        "WITH x AS (SELECT a FROM t) SELECT 'CREATED' AS s FROM x",
        "WITH x AS (SELECT a FROM t) SELECT CASE WHEN a IS NULL "
        "THEN 'no row (or DELETE_FLAG)' ELSE 'ok' END AS f FROM x",
        "WITH dup AS (SELECT k FROM t), n AS (SELECT UPPER(a) AS v FROM u) SELECT COUNT(*) FROM n",
        "WITH n AS (SELECT REPLACE(a, 'b', 'c') AS v FROM t) SELECT * FROM n",
    ],
)
def test_read_only_cte_does_not_match_write_substrings(
    detector: SQLWriteDetector, query: str
) -> None:
    result = detector.analyze_query(query)

    assert result["contains_write"] is False
    assert result["has_cte_write"] is False
    assert result["write_operations"] == set()


@pytest.mark.parametrize(
    "query",
    [
        "SELECT v:use, v:grant, v:revoke FROM t",
        "SELECT 1 AS use",
        "WITH x AS (SELECT v:use FROM t) SELECT * FROM x",
        "SELECT (REPLACE('a', 'a', 'b'))",
        "SELECT COUNT(*), UPPER('x') FROM t",
        "SELECT CAST(1 AS NUMBER(10, 2))",
        "SELECT * FROM TABLE(FLATTEN(INPUT => PARSE_JSON('{}')))",
        "SELECT * FROM t WHERE x IN (SELECT x FROM b)",
        "SELECT * FROM t WHERE (x = 1)",
        "SELECT * FROM t JOIN u ON (t.id = u.id)",
        "SELECT ';' AS value; -- a comment containing ; GRANT",
    ],
)
def test_read_policy_accepts_supported_reads(detector: SQLWriteDetector, query: str) -> None:
    assert detector.analyze_query(query)["contains_write"] is False
    assert detector.is_allowed_read_query(query) is True


@pytest.mark.parametrize(
    "query",
    [
        "",
        "-- just a comment",
        "COPY INTO t FROM @mystage",
        "REMOVE @mystage",
        "SET x = 1",
        "USE ROLE ACCOUNTADMIN",
        "GRANT SELECT ON TABLE t TO ROLE analyst",
        "CALL dangerous_proc()",
        "EXECUTE IMMEDIATE 'DELETE FROM t'",
        "SELECT 1; SELECT 2",
        "SELECT (1; REMOVE @mystage)",
        "SELECT SYSTEM$CANCEL_QUERY('query-id')",
        "SELECT COALESCE(SYSTEM$CANCEL_QUERY('query-id'), 'x')",
        "SELECT db.schema.system$cancel_query('query-id')",
        "SELECT \"SYSTEM$CANCEL_QUERY\"('query-id')",
        "SELECT unknown_udf(1)",
        "SELECT db.schema.count(1)",
        "SELECT IDENTIFIER($name)()",
        "SELECT my_sequence.NEXTVAL",
        'SELECT my_sequence."NEXTVAL"',
    ],
)
def test_read_policy_rejects_unsupported_queries(detector: SQLWriteDetector, query: str) -> None:
    assert detector.is_allowed_read_query(query) is False


def test_read_policy_rejects_parse_error(
    detector: SQLWriteDetector, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail_parse(_query: str) -> None:
        raise sqlparse.exceptions.SQLParseError("invalid SQL")

    monkeypatch.setattr(sqlparse, "parse", fail_parse)
    assert detector.is_allowed_read_query("SELECT 1") is False
