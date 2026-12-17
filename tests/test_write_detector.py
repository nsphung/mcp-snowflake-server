import pytest

from mcp_snowflake_server.write_detector import SQLWriteDetector


_SCALAR_CALL_ARGS = {
    **dict.fromkeys(
        ("RANDOM", "UUID_STRING", "SYSDATE", "GETDATE", "LOCALTIMESTAMP")
        + ("CURRENT_ACCOUNT", "CURRENT_REGION", "CURRENT_SESSION", "CURRENT_VERSION"),
        "",
    ),
    "UNIFORM": "1, 10, RANDOM()",
    "NORMAL": "0, 1, RANDOM()",
    "ZIPF": "1, 10, RANDOM()",
    "RANDSTR": "5, RANDOM()",
    **dict.fromkeys(("HASH", "MD5", "MD5_HEX", "SHA1", "SHA1_HEX", "SHA2"), "'abc'"),
    "SHA2_HEX": "'abc', 256",
    "MOD": "7, 2",
    **dict.fromkeys(("POWER", "POW"), "2, 3"),
    **dict.fromkeys(("DIV0", "DIV0NULL"), "1, 0"),
    "TRUNC": "1.55, 1",
    "SIGN": "-1",
    "LN": "10",
    "LOG": "10, 100",
    "EXP": "1",
    "ZEROIFNULL": "NULL",
    "NULLIFZERO": "0",
    "WIDTH_BUCKET": "5, 0, 10, 2",
    **dict.fromkeys(("BITAND", "BITOR", "BITXOR"), "1, 3"),
    "DECODE": "1, 1, 'a', 'b'",
    "NVL2": "NULL, 2, 3",
    "EQUAL_NULL": "1, NULL",
    "TO_CHAR": "CURRENT_DATE(), 'YYYY-MM-DD'",
    **dict.fromkeys(("TO_BINARY", "TRY_TO_BINARY"), "'616263', 'HEX'"),
    **dict.fromkeys(
        ("TO_TIMESTAMP_LTZ", "TO_TIMESTAMP_TZ", "TRY_TO_TIMESTAMP", "TRY_TO_TIMESTAMP_NTZ"),
        "'2024-01-31 12:00:00'",
    ),
    "TRY_TO_BOOLEAN": "'true'",
    "TRY_TO_DECIMAL": "'1.5', 10, 2",
    "TRY_TO_DOUBLE": "'1.5'",
    "TRY_TO_TIME": "'12:30:00'",
    "INITCAP": "'hello world'",
    **dict.fromkeys(("CHARINDEX", "POSITION"), "'b', 'abc'"),
    "STARTSWITH": "'abc', 'a'",
    "ENDSWITH": "'abc', 'c'",
    **dict.fromkeys(("LPAD", "RPAD"), "'a', 3, '0'"),
    "REPEAT": "'a', 3",
    "REVERSE": "'abc'",
    "TRANSLATE": "'abc', 'a', 'b'",
    "EDITDISTANCE": "'abc', 'abd'",
    **dict.fromkeys(("REGEXP_COUNT", "REGEXP_INSTR"), "'abc', 'b'"),
    "STRTOK": "'a.b', '.', 1",
    "STRTOK_TO_ARRAY": "'a b', ' '",
    "ASCII": "'A'",
    "CONCAT_WS": "',', 'a', 'b'",
    "SOUNDEX": "'Snowflake'",
    **dict.fromkeys(("BASE64_ENCODE", "HEX_ENCODE"), "'abc'"),
    "BASE64_DECODE_STRING": "'YWJj'",
    "HEX_DECODE_STRING": "'616263'",
    **dict.fromkeys(("HOUR", "MINUTE", "SECOND"), "CURRENT_TIMESTAMP()"),
    **dict.fromkeys(
        ("WEEK", "WEEKOFYEAR", "QUARTER", "DAYOFWEEK", "DAYOFMONTH", "DAYOFYEAR")
        + ("MONTHNAME", "DAYNAME"),
        "CURRENT_DATE()",
    ),
    "ADD_MONTHS": "CURRENT_DATE(), 1",
    **dict.fromkeys(("NEXT_DAY", "PREVIOUS_DAY"), "CURRENT_DATE(), 'MO'"),
    "DATE_FROM_PARTS": "2024, 1, 31",
    "TIMESTAMP_FROM_PARTS": "2024, 1, 31, 12, 0, 0",
    **dict.fromkeys(("TIMEADD", "TIMESTAMPADD"), "'hour', 1, CURRENT_TIMESTAMP()"),
    **dict.fromkeys(
        ("TIMEDIFF", "TIMESTAMPDIFF"), "'hour', CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP()"
    ),
    "TIME_SLICE": "CURRENT_TIMESTAMP(), 4, 'HOUR'",
    "CONVERT_TIMEZONE": "'UTC', CURRENT_TIMESTAMP()",
    "ARRAY_APPEND": "ARRAY_CONSTRUCT(1), 2",
    "ARRAY_PREPEND": "ARRAY_CONSTRUCT(1), 0",
    **dict.fromkeys(
        ("ARRAY_CAT", "ARRAY_INTERSECTION", "ARRAYS_OVERLAP"),
        "ARRAY_CONSTRUCT(1, 2), ARRAY_CONSTRUCT(2, 3)",
    ),
    "ARRAY_COMPACT": "ARRAY_CONSTRUCT(1, NULL)",
    "ARRAY_FLATTEN": "ARRAY_CONSTRUCT(ARRAY_CONSTRUCT(1), ARRAY_CONSTRUCT(2))",
    "ARRAY_INSERT": "ARRAY_CONSTRUCT(1), 0, 2",
    **dict.fromkeys(("ARRAY_MAX", "ARRAY_MIN"), "ARRAY_CONSTRUCT(1, 2)"),
    **dict.fromkeys(("OBJECT_DELETE", "OBJECT_PICK"), "OBJECT_CONSTRUCT('a', 1, 'b', 2), 'a'"),
    "OBJECT_INSERT": "OBJECT_CONSTRUCT('a', 1), 'b', 2",
    "STRIP_NULL_VALUE": "PARSE_JSON('null')",
    # Documented Snowflake aliases of reviewed functions.
    "CHR": "65",
    "LEN": "'abc'",
    "TRUNCATE": "1.55, 1",
    **dict.fromkeys(("TO_NUMERIC", "TRY_TO_NUMERIC"), "'1.5', 10, 2"),
    **dict.fromkeys(("TRY_TO_TIMESTAMP_LTZ", "TRY_TO_TIMESTAMP_TZ"), "'2024-01-31 12:00:00'"),
    **dict.fromkeys(("YEAROFWEEK", "YEAROFWEEKISO", "DAYOFWEEKISO", "WEEKISO"), "CURRENT_DATE()"),
    "DATEFROMPARTS": "2024, 1, 31",
    **dict.fromkeys(
        ("TIMESTAMPFROMPARTS", "TIMESTAMP_LTZ_FROM_PARTS")
        + ("TIMESTAMP_NTZ_FROM_PARTS", "TIMESTAMP_TZ_FROM_PARTS"),
        "2024, 1, 31, 12, 0, 0",
    ),
    **dict.fromkeys(("BIT_AND", "BIT_OR", "BIT_XOR"), "1, 3"),
    **dict.fromkeys(("LOCALTIME", "SYSTIMESTAMP"), ""),
    "MONTHS_BETWEEN": "TO_DATE('2026-12-01'), TO_DATE('2026-06-01')",
}

_AGGREGATE_CALL_ARGS = {
    **dict.fromkeys(
        ("HASH_AGG", "ANY_VALUE", "MODE", "KURTOSIS", "SKEW", "VAR_POP", "VAR_SAMP")
        + ("VARIANCE_POP", "VARIANCE_SAMP", "STDDEV_POP", "STDDEV_SAMP", "APPROX_TOP_K")
        + ("HLL", "ARRAY_UNIQUE_AGG"),
        "v",
    ),
    **dict.fromkeys(("BOOLAND_AGG", "BOOLOR_AGG"), "v > 1"),
    **dict.fromkeys(
        ("CORR", "COVAR_POP", "COVAR_SAMP", "REGR_SLOPE", "REGR_INTERCEPT", "MIN_BY", "MAX_BY"),
        "v, ts",
    ),
    "APPROX_PERCENTILE": "v, 0.5",
    "MINHASH": "5, v",
    "ARRAY_UNION_AGG": "ARRAY_CONSTRUCT(v)",
    "ARRAYAGG": "v",
    "OBJECTAGG": "k, v",
    "GROUPING_ID": "k",
}

# Calls that Snowflake only accepts in a table, window or ordered-set context.
_CONTEXT_CALLS = {
    **{
        name: "SELECT {f}() FROM TABLE(GENERATOR(ROWCOUNT => 10))"
        for name in ("SEQ1", "SEQ2", "SEQ4", "SEQ8")
    },
    "GENERATOR": "SELECT * FROM TABLE({f}(ROWCOUNT => 10))",
    "SPLIT_TO_TABLE": "SELECT * FROM TABLE({f}('a,b', ','))",
    "PERCENTILE_DISC": "SELECT {f}(0.5) WITHIN GROUP (ORDER BY v) FROM t",
    "NTILE": "SELECT {f}(4) OVER (ORDER BY v) FROM t",
    "CUME_DIST": "SELECT {f}() OVER (ORDER BY v) FROM t",
    "PERCENT_RANK": "SELECT {f}() OVER (ORDER BY v) FROM t",
    "NTH_VALUE": "SELECT {f}(v, 2) OVER (ORDER BY ts) FROM t",
    "RATIO_TO_REPORT": "SELECT {f}(v) OVER (PARTITION BY k) FROM t",
    "CONDITIONAL_TRUE_EVENT": "SELECT {f}(v > 1) OVER (ORDER BY ts) FROM t",
    "CONDITIONAL_CHANGE_EVENT": "SELECT {f}(v) OVER (ORDER BY ts) FROM t",
}

_REVIEWED_CALLS = {
    **{name: f"SELECT {{f}}({args})" for name, args in _SCALAR_CALL_ARGS.items()},
    **{name: f"SELECT {{f}}({args}) FROM t" for name, args in _AGGREGATE_CALL_ARGS.items()},
    **_CONTEXT_CALLS,
}


@pytest.fixture
def detector() -> SQLWriteDetector:
    return SQLWriteDetector()


def test_select_not_write(detector: SQLWriteDetector) -> None:
    result = detector.analyze_query("SELECT 1")
    assert result["contains_write"] is False
    assert result["write_operations"] == set()
    assert result["has_cte_write"] is False


@pytest.mark.parametrize(
    ("query", "operation"),
    [
        ("COPY INTO t FROM @stage", "COPY"),
        ("COPY INTO @stage/out FROM (SELECT 1)", "COPY"),
        ("COPY INTO 's3://example-bucket/out/' FROM (SELECT 1)", "COPY"),
        ("COPY FILES INTO @target FROM @source", "COPY"),
        ("PUT file:///tmp/input.csv @stage", "PUT"),
        ("GET @stage file:///tmp/output/", "GET"),
        ("REMOVE @stage/file", "REMOVE"),
        ("RM @stage/file", "RM"),
        # Defensive dialect coverage; Snowflake unloads through COPY INTO.
        ("UNLOAD example", "UNLOAD"),
    ],
)
@pytest.mark.parametrize("form", ["plain", "lowercase", "comments", "multiple", "cte"])
def test_file_transfer_commands_detected(
    detector: SQLWriteDetector, query: str, operation: str, form: str
) -> None:
    if form == "lowercase":
        query = query.lower()
    elif form == "comments":
        query = "-- transfer\n/* leading comment */ " + query.replace(" ", " /* gap */ ") + ";"
    elif form == "multiple":
        query = f"SELECT 1; {query};"
    elif form == "cte":
        # Parser regression only: transfer commands are not valid Snowflake CTE bodies.
        query = f"WITH changed AS ({query}) SELECT * FROM changed"

    result = detector.analyze_query(query)
    assert result["contains_write"] is True
    assert result["write_operations"] == (
        {operation, "CTE_WRITE"} if form == "cte" else {operation}
    )
    assert result["has_cte_write"] is (form == "cte")
    assert detector.is_allowed_read_query(query) is False


@pytest.mark.parametrize(
    "query",
    [
        "SELECT GET(v, 'key') FROM t",
        "SELECT (GET(v, 'key')) FROM t",
        "SELECT (GET (v, 'key')) FROM t",
        "SELECT COALESCE(GET(v, 'key'), GET_PATH(v, 'key')) FROM t",
        "SELECT 'COPY PUT GET REMOVE RM UNLOAD' AS value",
        "SELECT $$COPY INTO @stage FROM t; REMOVE @stage$$ AS value",
        'SELECT "COPY", "PUT", "GET", "REMOVE", "RM", "UNLOAD" FROM t',
        "SELECT t.put, t.remove, t.unload, v:remove, remove_flag FROM t",
        "SELECT (put), (remove), (unload) FROM t",
        "SELECT 1 AS put, 2 AS remove, 3 AS unload",
        "WITH put AS (SELECT 1 AS n), remove AS (SELECT n FROM put) SELECT * FROM remove",
        "WITH x AS (SELECT GET(v, 'key') FROM t) SELECT * FROM x",
        "SELECT 1 /* COPY PUT GET REMOVE RM UNLOAD */; -- REMOVE @stage",
    ],
)
def test_file_transfer_words_in_reads_are_not_commands(
    detector: SQLWriteDetector, query: str
) -> None:
    assert detector.analyze_query(query) == {
        "contains_write": False,
        "write_operations": set(),
        "has_cte_write": False,
    }
    assert detector.is_allowed_read_query(query) is True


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
        "WITH x(n) AS (SELECT 1) SELECT * FROM x",
        'WITH "x"("n", "other") AS (SELECT 1, 2) SELECT * FROM "x"',
        "WITH first AS (SELECT 1), second(n) AS (SELECT 2) SELECT * FROM second",
        "WITH x(n) AS (SELECT 1), y(m) AS (SELECT n FROM x) SELECT * FROM y",
        "WITH RECURSIVE x(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM x WHERE n < 3) "
        "SELECT * FROM x",
        "SELECT * FROM (WITH x(n) AS (SELECT 1) SELECT * FROM x)",
        "WITH x(n) AS (WITH y(m) AS (SELECT 1) SELECT m FROM y) SELECT * FROM x",
        "WITH x /* name */ (n /* column */) AS (SELECT 1) SELECT * FROM x",
        "WITH x(replace) AS (SELECT 1) SELECT * FROM x",
    ],
)
def test_read_policy_accepts_cte_column_lists(detector: SQLWriteDetector, query: str) -> None:
    assert detector.is_allowed_read_query(query) is True


@pytest.mark.parametrize(
    "query",
    [
        "SELECT db.public.lateral(1)",
        "SELECT db.public.over(1)",
        "SELECT db.public.select(1)",
        "WITH x(n) AS (SELECT db.public.lateral(1)) SELECT * FROM x",
        "WITH x(n) AS (SELECT unknown_udf(1)) SELECT * FROM x",
        "WITH x(n) AS (SELECT my_sequence.NEXTVAL) SELECT * FROM x",
        "WITH x(n) AS (SELECT 1) SELECT x(n) FROM x",
        "WITH x(n) AS (DELETE FROM t RETURNING *) SELECT * FROM x",
        "WITH db.public.x(n) AS (SELECT 1) SELECT * FROM x",
        "WITH COUNT(1) AS (SELECT 1) SELECT 1",
        "WITH x(unknown_udf(1)) AS (SELECT 1) SELECT * FROM x",
        "WITH x(n + 1) AS (SELECT 1) SELECT * FROM x",
    ],
)
def test_read_policy_ctes_do_not_bypass_call_checks(detector: SQLWriteDetector, query: str) -> None:
    assert detector.is_allowed_read_query(query) is False


@pytest.mark.parametrize(
    "query",
    [
        "SELECT v:use, v:grant, v:revoke FROM t",
        "SELECT 1 AS use",
        "SELECT nextval FROM t",
        "SELECT 1 AS nextval",
        "SELECT nextval.id FROM t AS nextval",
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
        "SELECT CURRENT_USER(), CURRENT_ROLE(), CURRENT_WAREHOUSE(), "
        "CURRENT_DATABASE(), CURRENT_SCHEMA()",
        "SELECT current_warehouse()",
        "SELECT CURRENT_WAREHOUSE /* session context */ () AS warehouse;",
    ],
)
def test_read_policy_accepts_current_warehouse(detector: SQLWriteDetector, query: str) -> None:
    assert detector.analyze_query(query)["contains_write"] is False
    assert detector.is_allowed_read_query(query) is True


@pytest.mark.parametrize(
    ("function", "arguments"),
    [
        (name, "PARSE_JSON('[1,2]')")
        for name in (
            "TYPEOF",
            "IS_ARRAY",
            "IS_BINARY",
            "IS_BOOLEAN",
            "IS_CHAR",
            "IS_VARCHAR",
            "IS_DATE",
            "IS_DATE_VALUE",
            "IS_DECIMAL",
            "IS_DOUBLE",
            "IS_REAL",
            "IS_INTEGER",
            "IS_NULL_VALUE",
            "IS_OBJECT",
            "IS_TIME",
            "IS_TIMESTAMP_LTZ",
            "IS_TIMESTAMP_NTZ",
            "IS_TIMESTAMP_TZ",
            "AS_ARRAY",
            "AS_OBJECT",
            "TO_JSON",
            "ARRAY_DISTINCT",
            "ARRAY_SORT",
        )
    ]
    + [
        ("OBJECT_KEYS", "PARSE_JSON('{\"a\":1}')"),
        ("GET_IGNORE_CASE", "PARSE_JSON('{\"a\":1}'), 'A'"),
        ("CHECK_JSON", "'{\"a\":1}'"),
        ("JSON_EXTRACT_PATH_TEXT", "'{\"a\":1}', 'a'"),
        ("ARRAY_CONTAINS", "1::VARIANT, ARRAY_CONSTRUCT(1, 2)"),
        ("ARRAY_POSITION", "1::VARIANT, ARRAY_CONSTRUCT(1, 2)"),
        ("ARRAY_SLICE", "ARRAY_CONSTRUCT(1, 2), 0, 1"),
        ("ARRAY_TO_STRING", "ARRAY_CONSTRUCT(1, 2), ','"),
        ("ARRAY_CONSTRUCT_COMPACT", "1, NULL"),
        ("OBJECT_CONSTRUCT_KEEP_NULL", "'a', NULL"),
        ("SQRT", "4"),
        ("REGEXP_SUBSTR", "'abc', 'a'"),
        ("DATE_PART", "'year', CURRENT_DATE()"),
        ("LAST_DAY", "CURRENT_DATE()"),
        ("VARIANCE", "1"),
    ],
)
@pytest.mark.parametrize("lowercase", [False, True])
def test_read_policy_accepts_reviewed_functions(
    detector: SQLWriteDetector, function: str, arguments: str, lowercase: bool
) -> None:
    name = function.lower() if lowercase else function
    assert detector.is_allowed_read_query(f"SELECT {name}({arguments})") is True


@pytest.mark.parametrize(("function", "query"), _REVIEWED_CALLS.items())
@pytest.mark.parametrize("lowercase", [False, True])
def test_read_policy_accepts_reviewed_function_calls(
    detector: SQLWriteDetector, function: str, query: str, lowercase: bool
) -> None:
    name = function.lower() if lowercase else function
    assert detector.is_allowed_read_query(query.format(f=name)) is True


@pytest.mark.parametrize(
    "query",
    [
        "SELECT TYPEOF(BB_ID) AS bb_id_type, ARRAY_SIZE(BB_ID) AS bb_id_count "
        "FROM MY_DB.MY_SCH.MY_TABLE "
        "WHERE BB_ID IS NOT NULL LIMIT 5",
        "SELECT v, TYPEOF(v) AS json_type, OBJECT_KEYS(v) AS top_level_keys "
        "FROM db.schema.t WHERE v IS NOT NULL LIMIT 5",
        "WITH x AS (SELECT PARSE_JSON('[1,2]') AS v) "
        "SELECT TYPEOF /* type */ (v), ARRAY_SIZE(AS_ARRAY(v)) FROM x",
        "SELECT PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY value) FROM t",
        "SELECT * FROM t ORDER BY RANDOM() LIMIT 10",
        "SELECT SEQ4() FROM TABLE(GENERATOR(ROWCOUNT => 10))",
        "SELECT * FROM t SAMPLE (10)",
        "SELECT * FROM t SAMPLE ROW (10) SEED (42)",
        "SELECT * FROM t TABLESAMPLE BERNOULLI (10)",
        "SELECT * FROM t TABLESAMPLE SYSTEM (10) REPEATABLE (42)",
        "SELECT * FROM t SAMPLE BLOCK (10)",
        "SELECT * FROM a JOIN b USING (id)",
        "SELECT * FROM t PIVOT (SUM(x) FOR k IN ('a', 'b')) p",
        "SELECT * FROM t UNPIVOT (v FOR k IN (a, b))",
        "SELECT * FROM (VALUES (1), (2))",
        "SELECT x = ANY (SELECT 1)",
        "SELECT x = SOME (SELECT 1)",
        "SELECT * FROM t AT(OFFSET => -60)",
        "SELECT * FROM db.s.t x BEFORE(STATEMENT => 'id')",
        "SELECT * FROM t CHANGES(INFORMATION => DEFAULT) AT(OFFSET => -60)",
        "SELECT * FROM t MATCH_RECOGNIZE (ORDER BY a PATTERN (A) DEFINE A AS TRUE)",
        "SELECT * FROM t MATCH_RECOGNIZE (ORDER BY a ONE ROW PER MATCH "
        "AFTER MATCH SKIP PAST LAST ROW PATTERN (A) DEFINE A AS TRUE)",
        "SELECT * FROM t MATCH_RECOGNIZE (PARTITION BY k ORDER BY ts DESC "
        "MEASURES MATCH_NUMBER() AS m, CLASSIFIER() AS c PATTERN (A B+) "
        "DEFINE B AS ABS(p - LAG(p)) > 1)",
        "SELECT * FROM t MATCH_RECOGNIZE (ORDER BY ts NULLS LAST PATTERN (A) DEFINE A AS TRUE)",
        "SELECT * FROM t CHANGES(INFORMATION => DEFAULT) AT(OFFSET => -60) END(OFFSET => -30)",
        "SELECT 1 WHERE EXISTS (SELECT 1)",
        "SELECT 1 WHERE NOT EXISTS (SELECT 1)",
        "SELECT * FROM t MATCH_RECOGNIZE (ORDER BY a MEASURES FIRST(a) AS f, LAST(a) AS l "
        "PATTERN (A B) DEFINE B AS a > FIRST(a))",
        "SELECT TO_DATE('2024-01-01', 'YYYY-MM-DD')",
        "SELECT TRY_TO_DATE('2024-01-01', 'YYYY-MM-DD')",
        "SELECT TO_TIME('12:30', 'HH24:MI')",
        "SELECT TRY_TO_TIME('12:30', 'HH24:MI')",
        "SELECT TO_TIMESTAMP('2024-01-01', 'YYYY-MM-DD')",
        "SELECT TO_TIMESTAMP_NTZ('2024-01-01', 'YYYY-MM-DD')",
        "SELECT TO_TIMESTAMP_LTZ('2024-01-01', 'YYYY-MM-DD')",
        "SELECT TO_TIMESTAMP_TZ('2024-01-01', 'YYYY-MM-DD')",
        "SELECT TRY_TO_TIMESTAMP('2024-01-01', 'YYYY-MM-DD')",
        "SELECT TRY_TO_TIMESTAMP_NTZ('2024-01-01', 'YYYY-MM-DD')",
        "SELECT OBJECT_CONSTRUCT(*) FROM VALUES (1, 'x')",
        "SELECT TRUNC('2024-05-10'::DATE, 'MONTH')",
        "SELECT 1 AS result WHERE TRUE AND ('AB' <> 'PQ' OR '02' = '02')",
        "SELECT 1 WHERE 1 BETWEEN (1) AND (2)",
        "SELECT IFF(TRUE AND (1 = 1), 1, 2)",
        "SELECT 1 WHERE 'a' NOT LIKE ('a') OR 'a' ILIKE ('a') OR 'a' RLIKE ('a')",
        "SELECT CASE (1) WHEN 1 THEN 2 END",
        "SELECT '2024-01-01'::TIMESTAMP(9), '2024-01-01'::DATETIME(9)",
        "SELECT CAST('12:00' AS TIME(3)), TRY_CAST('2024-01-01' AS TIMESTAMP(3))",
        "SELECT 'a'::STRING(10), {'a': 1}::MAP(VARCHAR, INT)",
        "SELECT 'a' COLLATE 'en-ci', COLLATE('a', 'en-ci')",
        "SELECT GROUPING(a) FROM t GROUP BY ROLLUP (a)",
        "SELECT TIME('13:30:00')",
        "SELECT MIN_BY(v, ts, 3), MAX_BY(v, ts, 3) FROM t",
    ],
)
def test_read_policy_accepts_expanded_read_queries(detector: SQLWriteDetector, query: str) -> None:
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
        "SELECT db.schema.typeof(1)",
        'SELECT "TYPEOF"(1)',
        "SELECT TYPEOF(unknown_udf(1))",
        "SELECT TYPEOF(SYSTEM$CANCEL_QUERY('query-id'))",
        "SELECT TYPEOF(my_sequence.NEXTVAL)",
        "SELECT TYPEOF(1); DELETE FROM t",
        "SELECT GROUP(1)",
        "SELECT PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY unknown_udf(1)) FROM t",
        "SELECT IDENTIFIER($name)()",
        "SELECT my_sequence.NEXTVAL",
        'SELECT my_sequence."NEXTVAL"',
        "SELECT AT(1)",
        "SELECT PIVOT(1)",
        "SELECT 1 + MATCH_RECOGNIZE(1)",
        "SELECT BERNOULLI(1)",
        "SELECT SYSTEM(1)",
        "SELECT INSERT('abc', 1, 1, 'x')",
        "SELECT PREV(1)",
        "SELECT FIRST(1)",
        "SELECT LAST(1)",
        "SELECT * FROM (SELECT FIRST(1) AS a) "
        "MATCH_RECOGNIZE (ORDER BY a PATTERN (A) DEFINE A AS TRUE)",
        "SELECT EXISTS(1)",
        "SELECT db.schema.exists(SELECT 1)",
        "SELECT EXISTS(SELECT unknown_udf(1))",
        "SELECT * INTO t2 FROM t",
        "SELECT STRING_AGG('a', ',')",
        "SELECT string_agg('a', ',')",
        "SELECT TRY_CONVERT('1', NUMBER) FROM (SELECT 2 AS NUMBER)",
        "SELECT JSON_OBJECT('a', 1)",
        "SELECT SAFE_CAST('1' AS NUMBER)",
        "SELECT SEMANTIC_VIEW('a')",
        "SELECT * FROM DIRECTORY(@my_stage)",
        "SELECT COALESCE(STRING_AGG('a', ','), 'x')",
        "SELECT \"STRING_AGG\"('a', ',')",
        "SELECT db.schema.string_agg('a', ',')",
        "SELECT TO_TIMESTAMP(unknown_udf(1), 'YYYY-MM-DD')",
        "SELECT db.schema.to_timestamp('2024-01-01', 'YYYY-MM-DD')",
        "SELECT MATCH_NUMBER() FROM t MATCH_RECOGNIZE (ORDER BY a PATTERN (A) DEFINE A AS TRUE)",
        # Snowflake has no built-in PREV, so it may resolve to a UDF.
        "SELECT * FROM t MATCH_RECOGNIZE (ORDER BY a PATTERN (A B) DEFINE B AS a > PREV(a))",
        "SELECT END(1)",
        # RESULT_SCAN is user-scoped and skips the active role's privileges.
        "SELECT * FROM TABLE(RESULT_SCAN('01b71944-0001-b181-0000-0129032279f6'))",
        "SELECT * FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()))",
        "SELECT TIMESTAMP(y) FROM t",
        "SELECT MAP(y) FROM t",
        "SELECT ARRAY(y) FROM t",
        'SELECT "AND"(1)',
        "SELECT s.COLLATE('a', 'b')",
        "SELECT s.LEN('a')",
        'SELECT "LEN"(1)',
        # Snowflake has no built-in INSTR (use POSITION/CHARINDEX), so it may resolve to a UDF.
        "SELECT INSTR('abc', 'b')",
        "SELECT ARG_MIN(v, ts) FROM t",
        "SELECT ARG_MAX(v, ts) FROM t",
        "SELECT GET_DDL('TABLE', 't')",
        "SELECT 1; TRUNCATE t",
    ],
)
def test_read_policy_rejects_unsupported_queries(detector: SQLWriteDetector, query: str) -> None:
    assert detector.is_allowed_read_query(query) is False


@pytest.mark.parametrize(
    ("query", "reason"),
    [
        ("SELECT RANDOM()", None),
        ("SELECT unknown_udf(1)", "unsupported: unknown_udf"),
        ("SELECT schema1.myudf(1)", "unsupported: myudf"),
        ("SELECT my_sequence.NEXTVAL", "unsupported: NEXTVAL"),
        ("SELECT LOCATE('a', 'b'), my_sequence.NEXTVAL", "unsupported: NEXTVAL"),
        ("SELECT \"TYPEOF\"(1), LOCATE('a', 'b')", "unsupported: LOCATE"),
        ("DELETE FROM t", "write operations (found: DELETE)"),
        ("SELECT 1; DELETE FROM t", "write operations (found: DELETE)"),
        ("SELECT 1; SELECT 2", "found 2 statements; split into separate read_query calls"),
        ("SELEKT 1 FROM", "(could not parse the SQL)"),
        ("SELECT 'unterminated", "(could not parse the SQL)"),
        ("", "query is empty; provide a SELECT statement"),
        ("-- just a comment", "query is empty; provide a SELECT statement"),
        ("SHOW DATABASES", "only SELECT is supported; for database, schema, table"),
        ("SHOW", "use list_databases, list_schemas, list_tables, or describe_table"),
        ("SHOW GRANTS TO ROLE r", "use list_databases, list_schemas, list_tables"),
        ("DESCRIBE TABLE my_table", "use list_databases, list_schemas, list_tables"),
        ("DESC my_table", "use list_databases, list_schemas, list_tables"),
        ("EXPLAIN SELECT 1", "(only SELECT is supported)"),
        ("SET x = 1", "(only SELECT is supported)"),
        ("1 + 1", "(only SELECT is supported)"),
        ("SELECT * INTO t2 FROM t", "without write operations or unsupported functions"),
        ("WITH a AS (1) SELECT 1", "without write operations or unsupported functions"),
        ("SELECT " + "(" * 1000 + "1" + ")" * 1000, "query is nested too deeply"),
    ],
)
def test_read_query_rejection_names_reason(
    detector: SQLWriteDetector, query: str, reason: str | None
) -> None:
    rejection = detector.read_query_rejection(query)
    if reason is None:
        assert rejection is None
    else:
        assert rejection is not None and reason in rejection


@pytest.mark.parametrize(
    "query",
    [
        "SELECT (",
        "SELECT 'unterminated",
        "SELECT MOD(1)",
        "SELECT LOCATE('a', 'b')",
        "SELECT IIF(1, 2, 3)",
        "SELECT EXPLODE(1)",
        'WITH "TYPEOF"(n) AS (SELECT 1) SELECT "TYPEOF"(1)',
        "WITH changed AS (UNLOAD example) SELECT * FROM changed",
    ],
)
def test_read_policy_rejects_parse_errors_and_lenient_parses(
    detector: SQLWriteDetector, query: str
) -> None:
    assert detector.is_allowed_read_query(query) is False
