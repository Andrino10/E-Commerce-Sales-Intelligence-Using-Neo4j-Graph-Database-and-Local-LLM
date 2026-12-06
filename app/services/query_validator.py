import re


class QueryValidationError(ValueError):
    pass


FORBIDDEN_KEYWORDS = (
    "CREATE",
    "MERGE",
    "SET",
    "DELETE",
    "DETACH",
    "REMOVE",
    "DROP",
    "CALL DB.",
    "CALL APOC.",
    "LOAD CSV",
)


def validate_read_query(query: str) -> str:
    text = query.strip()
    if not text:
        raise QueryValidationError("Query tidak boleh kosong")
    if ";" in text:
        raise QueryValidationError("Hanya satu pernyataan Cypher yang diizinkan")

    normalized = re.sub(r"\s+", " ", text).upper()
    for keyword in FORBIDDEN_KEYWORDS:
        if re.search(rf"(?<![\w]){re.escape(keyword)}(?![\w])", normalized):
            raise QueryValidationError(
                f"Operasi '{keyword.strip('.')}' tidak diizinkan"
            )
    if not re.search(r"\b(MATCH|WITH|UNWIND|OPTIONAL\s+MATCH|RETURN)\b", normalized):
        raise QueryValidationError("Query harus merupakan operasi baca Cypher")
    return text
