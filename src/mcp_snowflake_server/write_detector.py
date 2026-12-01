import sqlparse
from sqlparse.sql import Token, TokenList
from sqlparse.tokens import Comment, Error, Keyword, Literal, Name


# Only reviewed, unqualified built-ins are permitted by read_query. This is a
# conservative compatibility filter, not a substitute for Snowflake privileges.
READ_FUNCTIONS = frozenset(
    """ABS APPROX_COUNT_DISTINCT ARRAY_AGG ARRAY_CONSTRUCT ARRAY_SIZE
    AVG CAST CEIL COALESCE CONCAT CONTAINS COUNT COUNT_IF CURRENT_DATABASE CURRENT_DATE
    CURRENT_ROLE CURRENT_SCHEMA CURRENT_TIME CURRENT_TIMESTAMP CURRENT_USER DATE DATEADD
    DATEDIFF DATE_TRUNC DAY DENSE_RANK EXTRACT FIRST_VALUE FLATTEN FLOOR GET GET_PATH
    GREATEST IFF IFNULL LAG LAST_VALUE LEAD LEAST LEFT LENGTH LISTAGG LOWER LTRIM MAX
    MEDIAN MIN MONTH NULLIF NVL OBJECT_AGG OBJECT_CONSTRUCT PARSE_JSON RANK REGEXP_LIKE
    REGEXP_REPLACE REPLACE RIGHT ROUND ROW_NUMBER RTRIM SPLIT SPLIT_PART STDDEV SUBSTR
    SUBSTRING SUM TABLE TO_ARRAY TO_BOOLEAN TO_DATE TO_DECIMAL TO_DOUBLE TO_NUMBER
    TO_OBJECT TO_TIME TO_TIMESTAMP TO_TIMESTAMP_NTZ TO_VARIANT TO_VARCHAR TRIM TRY_CAST
    TRY_PARSE_JSON TRY_TO_DATE TRY_TO_NUMBER UPPER YEAR
    BINARY CHAR DECIMAL NUMBER NUMERIC TIMESTAMP_NTZ VARCHAR""".split()
)

# These keywords can precede a parenthesized SQL expression, not a function.
_PARENTHESIS_KEYWORDS = frozenset(
    """ALL AND AS BY DISTINCT EXISTS FROM HAVING IN JOIN LATERAL NOT ON OR OVER
    QUALIFY SELECT WHEN WHERE""".split()
)


class SQLWriteDetector:
    def __init__(self) -> None:
        # Define sets of keywords that indicate write operations
        self.dml_write_keywords = {
            "INSERT",
            "UPDATE",
            "DELETE",
            "MERGE",
            "UPSERT",
            "REPLACE",
        }

        self.ddl_keywords = {"CREATE", "ALTER", "DROP", "TRUNCATE", "RENAME"}

        self.dcl_keywords = {"GRANT", "REVOKE"}

        # USE ROLE / USE SECONDARY ROLES / USE WAREHOUSE mutate session state for later queries
        self.session_keywords = {"USE"}

        # Combine all write keywords
        self.write_keywords = (
            self.dml_write_keywords | self.ddl_keywords | self.dcl_keywords | self.session_keywords
        )

        # Keywords that trigger dynamic SQL execution; the actual payload lives in a
        # string literal or runtime variable that the parser cannot inspect, so we
        # treat their presence as a write operation (conservative / deny-by-default).
        self.dynamic_execution_keywords = {"EXECUTE", "CALL"}

    def analyze_query(self, sql_query: str) -> dict:
        """
        Analyze a SQL query to determine if it contains write operations.

        Args:
            sql_query: The SQL query string to analyze

        Returns:
            Dictionary containing analysis results
        """
        # Parse the SQL query
        parsed = sqlparse.parse(sql_query)
        if not parsed:
            return {
                "contains_write": False,
                "write_operations": set(),
                "has_cte_write": False,
            }

        # Initialize result tracking
        found_operations = set()
        has_cte_write = False

        # Analyze each statement in the query
        for statement in parsed:
            # Check for write operations in CTEs (WITH clauses)
            if self._has_cte(statement):
                cte_write = self._analyze_cte(statement)
                if cte_write:
                    has_cte_write = True
                    found_operations.add("CTE_WRITE")

            # Analyze the main query
            operations = self._find_write_operations(statement)
            found_operations.update(operations)

            # Detect dynamic execution commands (EXECUTE IMMEDIATE / EXECUTE TASK / CALL).
            # These can hide arbitrary write SQL in string literals or runtime variables
            # that the keyword scanner cannot inspect, so we block them unconditionally.
            dynamic_ops = self._find_dynamic_execution(statement)
            found_operations.update(dynamic_ops)

        return {
            "contains_write": bool(found_operations) or has_cte_write,
            "write_operations": found_operations,
            "has_cte_write": has_cte_write,
        }

    def _has_cte(self, statement: TokenList) -> bool:
        """Check if the statement has a WITH clause."""
        return any(token.is_keyword and token.normalized == "WITH" for token in statement.tokens)

    def _analyze_cte(self, statement: TokenList) -> bool:
        """
        Analyze CTEs (WITH clauses) for write operations.
        Returns True if any CTE contains a write operation.
        """
        return bool(self._find_write_operations(statement))

    def _find_dynamic_execution(self, statement: TokenList) -> set[str]:
        """
        Detect dynamic-SQL execution commands (EXECUTE IMMEDIATE, EXECUTE TASK, CALL).

        sqlparse hides the executed payload inside a string literal or a Name token
        that is resolved only at runtime, so keyword-based scanning is insufficient.
        This method flags the dynamic-execution command itself as a write operation.

        Returns a set of labels such as {"EXECUTE IMMEDIATE"} or {"CALL"}.
        """
        operations: set[str] = set()
        flat = self._significant_tokens(statement)
        i = 0
        while i < len(flat):
            token = flat[i]
            if token.ttype is Keyword and self._is_command_position(flat, i):
                normalized = token.normalized.upper()
                if normalized == "EXECUTE":
                    # Look ahead past whitespace for a qualifier (IMMEDIATE / TASK).
                    j = i + 1
                    while j < len(flat) and flat[j].is_whitespace:
                        j += 1
                    if j < len(flat) and flat[j].normalized.upper() in ("IMMEDIATE", "TASK"):
                        operations.add(f"EXECUTE {flat[j].normalized.upper()}")
                        i = j + 1
                        continue
                    operations.add("EXECUTE")
                elif normalized == "CALL":
                    operations.add("CALL")
            i += 1
        return operations

    def _find_write_operations(self, statement: TokenList) -> set[str]:
        """
        Find all write operations in a statement.
        Returns a set of found write operation keywords.
        """
        flat = self._significant_tokens(statement)
        return {
            token.normalized.upper()
            for i, token in enumerate(flat)
            if token.is_keyword
            and token.normalized.upper() in self.write_keywords
            and self._is_command_position(flat, i)
        }

    @staticmethod
    def _significant_tokens(statement: TokenList) -> list[Token]:
        return [
            token
            for token in statement.flatten()
            if not token.is_whitespace and token.ttype not in Comment
        ]

    @staticmethod
    def _is_command_position(tokens: list[Token], index: int) -> bool:
        return index == 0 or tokens[index - 1].normalized.upper() in {"(", ";", "WITH"}

    def is_allowed_read_query(self, sql_query: str) -> bool:
        """Apply a conservative SELECT and function policy; Snowflake enforces privileges."""
        try:
            parsed = sqlparse.parse(sql_query)
            if len(parsed) != 1 or parsed[0].get_type() != "SELECT":
                return False
            tokens = self._significant_tokens(parsed[0])
            if not tokens or any(token.ttype in Error for token in tokens):
                return False
            # Do not rely on sqlparse's statement splitter for nested or malformed SQL.
            semicolons = [i for i, token in enumerate(tokens) if token.value == ";"]
            if semicolons and semicolons != [len(tokens) - 1]:
                return False
            if self.analyze_query(sql_query)["contains_write"]:
                return False
            return self._has_only_allowed_calls(tokens)
        except (sqlparse.exceptions.SQLParseError, RecursionError, ValueError):
            return False

    @staticmethod
    def _has_only_allowed_calls(tokens: list[Token]) -> bool:
        for i, token in enumerate(tokens):
            # NEXTVAL mutates sequence state even though it does not use function syntax.
            if (
                token.normalized.strip('"').upper() == "NEXTVAL"
                and i
                and tokens[i - 1].value == "."
            ):
                return False
            if token.value != "(" or i == 0:
                continue
            previous = tokens[i - 1]
            if previous.value == ")":  # e.g. IDENTIFIER($name)()
                return False
            if (
                previous.ttype in Name
                or previous.ttype in Literal.String.Symbol
                or previous.is_keyword
            ):
                name = previous.normalized.upper()
                if name in _PARENTHESIS_KEYWORDS:
                    continue
                # Quoted and qualified calls can resolve to user-defined functions.
                if previous.ttype in Literal.String.Symbol or (
                    i > 1 and tokens[i - 2].value == "."
                ):
                    return False
                if name not in READ_FUNCTIONS:
                    return False
        return True
