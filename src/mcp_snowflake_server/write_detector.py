import re
from functools import cache

import sqlglot
from sqlglot import exp
from sqlglot.errors import ErrorLevel, ParseError, TokenError
from sqlglot.tokenizer_core import TokenType


# Only reviewed, unqualified built-ins are permitted by read_query. This is a
# conservative compatibility filter, not a substitute for Snowflake privileges.
READ_FUNCTIONS = frozenset(
    """ABS APPROX_COUNT_DISTINCT ARRAY_AGG ARRAY_CONSTRUCT ARRAY_SIZE
    AVG CAST CEIL COALESCE CONCAT CONTAINS COUNT COUNT_IF CURRENT_DATABASE CURRENT_DATE
    CURRENT_ROLE CURRENT_SCHEMA CURRENT_TIME CURRENT_TIMESTAMP CURRENT_USER CURRENT_WAREHOUSE
    DATE DATEADD DATEDIFF DATE_TRUNC DAY DENSE_RANK EXTRACT FIRST_VALUE FLATTEN FLOOR GET GET_PATH
    GREATEST IFF IFNULL LAG LAST_VALUE LEAD LEAST LEFT LENGTH LISTAGG LOWER LTRIM MAX
    MEDIAN MIN MONTH NULLIF NVL OBJECT_AGG OBJECT_CONSTRUCT PARSE_JSON RANK REGEXP_LIKE
    REGEXP_REPLACE REPLACE RIGHT ROUND ROW_NUMBER RTRIM SPLIT SPLIT_PART STDDEV SUBSTR
    SUBSTRING SUM TABLE TO_ARRAY TO_BOOLEAN TO_DATE TO_DECIMAL TO_DOUBLE TO_NUMBER
    TO_OBJECT TO_TIME TO_TIMESTAMP TO_TIMESTAMP_NTZ TO_VARIANT TO_VARCHAR TRIM TRY_CAST
    TRY_PARSE_JSON TRY_TO_DATE TRY_TO_NUMBER UPPER YEAR
    BINARY CHAR DECIMAL NUMBER NUMERIC TIMESTAMP_NTZ VARCHAR
    AS_ARRAY AS_OBJECT ARRAY_CONSTRUCT_COMPACT ARRAY_CONTAINS ARRAY_DISTINCT ARRAY_POSITION
    ARRAY_SLICE ARRAY_SORT ARRAY_TO_STRING CHECK_JSON DATE_PART GET_IGNORE_CASE
    IS_ARRAY IS_BINARY IS_BOOLEAN IS_CHAR IS_DATE IS_DATE_VALUE IS_DECIMAL IS_DOUBLE IS_INTEGER
    IS_NULL_VALUE IS_OBJECT IS_REAL IS_TIME IS_TIMESTAMP_LTZ IS_TIMESTAMP_NTZ IS_TIMESTAMP_TZ
    IS_VARCHAR JSON_EXTRACT_PATH_TEXT LAST_DAY OBJECT_CONSTRUCT_KEEP_NULL OBJECT_KEYS
    PERCENTILE_CONT REGEXP_SUBSTR SQRT TO_JSON TYPEOF VARIANCE
    RANDOM UNIFORM NORMAL ZIPF RANDSTR UUID_STRING SEQ1 SEQ2 SEQ4 SEQ8 GENERATOR
    HASH HASH_AGG MD5 MD5_HEX SHA1 SHA1_HEX SHA2 SHA2_HEX
    MOD POWER POW DIV0 DIV0NULL TRUNC SIGN LN LOG EXP ZEROIFNULL NULLIFZERO WIDTH_BUCKET
    BITAND BITOR BITXOR DECODE NVL2 EQUAL_NULL
    TO_CHAR TO_BINARY TO_TIMESTAMP_LTZ TO_TIMESTAMP_TZ TRY_TO_BOOLEAN TRY_TO_DECIMAL
    TRY_TO_DOUBLE TRY_TO_TIMESTAMP TRY_TO_TIMESTAMP_NTZ TRY_TO_TIME TRY_TO_BINARY
    INITCAP CHARINDEX POSITION STARTSWITH ENDSWITH LPAD RPAD REPEAT REVERSE TRANSLATE
    EDITDISTANCE REGEXP_COUNT REGEXP_INSTR STRTOK STRTOK_TO_ARRAY ASCII CONCAT_WS SOUNDEX
    BASE64_ENCODE BASE64_DECODE_STRING HEX_ENCODE HEX_DECODE_STRING
    HOUR MINUTE SECOND WEEK WEEKOFYEAR QUARTER DAYOFWEEK DAYOFMONTH DAYOFYEAR MONTHNAME
    DAYNAME ADD_MONTHS NEXT_DAY PREVIOUS_DAY DATE_FROM_PARTS TIMESTAMP_FROM_PARTS TIMEADD
    TIMEDIFF TIMESTAMPADD TIMESTAMPDIFF TIME_SLICE CONVERT_TIMEZONE SYSDATE GETDATE
    LOCALTIMESTAMP CURRENT_ACCOUNT CURRENT_REGION CURRENT_SESSION CURRENT_VERSION
    ANY_VALUE BOOLAND_AGG BOOLOR_AGG MODE CORR COVAR_POP COVAR_SAMP REGR_SLOPE
    REGR_INTERCEPT KURTOSIS SKEW VAR_POP VAR_SAMP VARIANCE_POP VARIANCE_SAMP STDDEV_POP
    STDDEV_SAMP APPROX_PERCENTILE APPROX_TOP_K HLL MINHASH PERCENTILE_DISC
    NTILE CUME_DIST PERCENT_RANK NTH_VALUE RATIO_TO_REPORT CONDITIONAL_TRUE_EVENT
    CONDITIONAL_CHANGE_EVENT
    ARRAY_APPEND ARRAY_CAT ARRAY_COMPACT ARRAY_FLATTEN ARRAY_INSERT ARRAY_INTERSECTION
    ARRAY_MAX ARRAY_MIN ARRAY_PREPEND ARRAY_UNION_AGG ARRAY_UNIQUE_AGG ARRAYS_OVERLAP
    OBJECT_DELETE OBJECT_INSERT OBJECT_PICK STRIP_NULL_VALUE SPLIT_TO_TABLE
    COLLATE GROUPING TIME
    CHR LEN TRUNCATE TO_NUMERIC TRY_TO_NUMERIC TRY_TO_TIMESTAMP_LTZ TRY_TO_TIMESTAMP_TZ
    YEAROFWEEK YEAROFWEEKISO DAYOFWEEKISO WEEKISO DATEFROMPARTS TIMESTAMPFROMPARTS
    TIMESTAMP_LTZ_FROM_PARTS TIMESTAMP_NTZ_FROM_PARTS TIMESTAMP_TZ_FROM_PARTS
    ARRAYAGG OBJECTAGG GROUPING_ID BIT_AND BIT_OR BIT_XOR LOCALTIME SYSTIMESTAMP
    MIN_BY MAX_BY MONTHS_BETWEEN""".split()
)

# Built-ins only inside MATCH_RECOGNIZE; elsewhere these names may resolve to a UDF.
_MATCH_RECOGNIZE_FUNCTIONS = frozenset(
    "CLASSIFIER FIRST LAST MATCH_NUMBER MATCH_SEQUENCE_NUMBER NEXT".split()
)

_SNOWFLAKE = sqlglot.Dialect.get_or_raise("snowflake")
_UNQUOTED_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_$]*")
_UNREVIEWED_KNOWN_FUNCTIONS = (
    (frozenset(_SNOWFLAKE.parser_class.FUNCTIONS) | _SNOWFLAKE.parser_class.FUNCTION_PARSERS.keys())
    - READ_FUNCTIONS
    - _MATCH_RECOGNIZE_FUNCTIONS
    - {"EXISTS"}
    # Reserved operators, and type names whose call forms the AST pass still rejects.
    - {"AND", "OR", "LIKE", "ILIKE", "RLIKE", "CASE"}
    - {"TIMESTAMP", "DATETIME", "STRING", "MAP"}
)
# sqlglot models CAST, CASE and AND/OR as functions; they are syntax, not calls.
_SYNTAX_FUNCS = (exp.Cast, exp.TryCast, exp.Case, exp.Connector)
_WRITE_NODES = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Merge,
    exp.DDL,
    exp.Drop,
    exp.Alter,
    exp.TruncateTable,
    exp.Command,
    exp.Copy,
    exp.Put,
    exp.Get,
    exp.Use,
    exp.Grant,
    exp.Revoke,
    exp.Set,
    exp.Execute,
    exp.Into,
)


def _parse(sql: str) -> list[exp.Expr]:
    statements = sqlglot.parse(sql, read=_SNOWFLAKE, error_level=ErrorLevel.RAISE)
    return [s for s in statements if s is not None and not isinstance(s, exp.Semicolon)]


@cache
def _allowed_func_types() -> frozenset[type[exp.Func]]:
    # sqlglot renames built-ins (IFF -> If, GET -> GetExtract), so allow the types they parse to.
    types: set[type[exp.Func]] = {
        exp.StrToTime,
        exp.TimeToStr,
        exp.TsOrDsToDate,
        exp.TsOrDsToTime,
        exp.StarMap,
        exp.DateTrunc,
    }
    for name in READ_FUNCTIONS:
        for args in ("1", "1, 2", "1, 2, 3", "'a'", ""):
            try:
                tree = _parse(f"SELECT {name}({args})")[0]
            except ParseError:
                continue
            types.update(
                type(node)
                for node in tree.find_all(exp.Func)
                if not isinstance(node, exp.Anonymous)
            )
    return frozenset(types)


class SQLWriteDetector:
    # Labels for error messages; read_query_rejection() also rejects any write node it parses.
    # USE mutates session state, RM is REMOVE's alias, UNLOAD is defensive dialect coverage,
    # and CALL/EXECUTE run SQL hidden in a procedure, string or variable.
    write_keywords = frozenset(
        """INSERT UPDATE DELETE MERGE UPSERT REPLACE CREATE ALTER DROP TRUNCATE RENAME
        GRANT REVOKE USE COPY PUT GET REMOVE RM UNLOAD CALL""".split()
    )

    def analyze_query(self, sql_query: str) -> dict:
        """Label write commands that start a statement or a CTE body."""
        tokens = _SNOWFLAKE.tokenize(sql_query)
        operations: set[str] = set()
        has_cte_write = False
        for i, token in enumerate(tokens):
            previous = tokens[i - 1].token_type if i else TokenType.SEMICOLON
            in_cte = (
                previous is TokenType.L_PAREN
                and i > 1
                and tokens[i - 2].token_type is TokenType.ALIAS
            )
            if previous is not TokenType.SEMICOLON and not in_cte:
                continue
            label = token.text.upper()
            if label == "EXECUTE":
                # sqlglot emits the rest of a command statement as one string token.
                rest = tokens[i + 1].text.split(maxsplit=1) if i + 1 < len(tokens) else []
                if rest and rest[0].upper() in ("IMMEDIATE", "TASK"):
                    label = f"EXECUTE {rest[0].upper()}"
            elif label not in self.write_keywords:
                continue
            operations.add(label)
            has_cte_write = has_cte_write or in_cte
        if has_cte_write:
            operations.add("CTE_WRITE")
        return {
            "contains_write": bool(operations),
            "write_operations": operations,
            "has_cte_write": has_cte_write,
        }

    def is_allowed_read_query(self, sql_query: str) -> bool:
        """Apply a conservative SELECT and function policy; Snowflake enforces privileges."""
        return self.read_query_rejection(sql_query) is None

    def read_query_rejection(self, sql_query: str) -> str | None:
        """Return why read_query rejects the SQL, or None when it is allowed."""
        try:
            writes = self.analyze_query(sql_query)["write_operations"]
            if writes:
                return (
                    "must be a single SELECT without write operations "
                    f"(found: {', '.join(sorted(writes))})"
                )
            statements = _parse(sql_query)
            statement_error = self._statement_rejection(statements)
            if statement_error is not None:
                return statement_error
            call = self._unsupported_call(sql_query, statements[0])
            if call is None:
                return None
            return f"must be a single SELECT using only supported functions (unsupported: {call})"
        except (RecursionError, ParseError, TokenError, ValueError) as error:
            # sqlglot>=30.39 wraps RecursionError in ParseError (tobymao/sqlglot#9548).
            if isinstance(error, RecursionError) or isinstance(error.__cause__, RecursionError):
                return "must be a single SELECT (query is nested too deeply)"
            return "must be a single SELECT (could not parse the SQL)"

    @classmethod
    def _statement_rejection(cls, statements: list[exp.Expr]) -> str | None:
        if not statements:
            return "must be a single SELECT (query is empty; provide a SELECT statement)"
        if len(statements) > 1:
            return (
                f"must be a single SELECT (found {len(statements)} statements; "
                "split into separate read_query calls)"
            )
        stmt = statements[0]
        if not isinstance(stmt, exp.Query):
            # sqlglot parses unsupported SHOW variants (e.g. SHOW GRANTS) as a Command.
            if isinstance(stmt, (exp.Show, exp.Describe)) or (
                isinstance(stmt, exp.Command) and str(stmt.this).upper() == "SHOW"
            ):
                return (
                    "must be a single SELECT (only SELECT is supported; for database, schema, "
                    "table or column metadata use list_databases, list_schemas, list_tables, "
                    "or describe_table)"
                )
            return "must be a single SELECT (only SELECT is supported)"
        if not cls._is_read_only(stmt):
            return "must be a single SELECT without write operations or unsupported functions"
        return None

    @staticmethod
    def _is_read_only(root: exp.Expr) -> bool:
        if root.find(*_WRITE_NODES) is not None:
            return False
        # sqlglot also accepts CTE bodies like (UNLOAD x) and column lists like (1).
        return all(
            isinstance(cte.this, exp.Query)
            and all(
                column.quoted or _UNQUOTED_NAME.fullmatch(column.name)
                for column in cte.args["alias"].columns
            )
            for cte in root.find_all(exp.CTE)
        )

    @staticmethod
    def _unsupported_token_call(sql_query: str, root: exp.Expr) -> str | None:
        cte_name_starts = {
            cte.args["alias"].this.meta.get("start") for cte in root.find_all(exp.CTE)
        }
        tokens = _SNOWFLAKE.tokenize(sql_query)
        for token, following in zip(tokens, tokens[1:]):
            if (
                following.token_type is TokenType.L_PAREN
                and token.text.upper() in _UNREVIEWED_KNOWN_FUNCTIONS
                and token.start not in cte_name_starts
            ):
                return str(token.text)
        for token, following in zip(tokens, tokens[1:]):
            # sqlglot drops quotes from known functions, but "TYPEOF"(1) may resolve to a UDF.
            if (
                token.token_type is TokenType.IDENTIFIER
                and following.token_type is TokenType.L_PAREN
                and token.start not in cte_name_starts
            ):
                return str(token.text)
        return None

    @staticmethod
    def _unsupported_call(sql_query: str, root: exp.Expr) -> str | None:
        """Return the first call outside the read policy, or None."""
        # NEXTVAL mutates sequence state even though it does not use function syntax.
        if any(
            column.name.upper() == "NEXTVAL" and bool(column.table)
            for column in root.find_all(exp.Column)
        ):
            return "NEXTVAL"
        token_call = SQLWriteDetector._unsupported_token_call(sql_query, root)
        if token_call is not None:
            return token_call
        for node in root.find_all(exp.Func):
            # Qualified calls can resolve to user-defined functions.
            parent = node.parent
            if isinstance(parent, exp.Dot) and node is parent.expression:
                return str(node.name if isinstance(node, exp.Anonymous) else node.sql_name())
            if isinstance(node, exp.Exists):
                if isinstance(node.this, exp.Query):
                    continue
                return "EXISTS"
            if isinstance(node, _SYNTAX_FUNCS):
                continue
            if isinstance(node, exp.Anonymous):
                label = str(node.name)
                names = {label.upper()}
                allowed = bool(names & READ_FUNCTIONS)
            else:
                label = str(node.sql_name())
                names = set(type(node).sql_names())
                allowed = type(node) in _allowed_func_types()
            if allowed or (
                names & _MATCH_RECOGNIZE_FUNCTIONS
                and isinstance(
                    node.find_ancestor(exp.MatchRecognize, exp.Query), exp.MatchRecognize
                )
            ):
                continue
            return label
        return None
