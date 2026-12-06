from app.services.query_validator import QueryValidationError, validate_read_query


def test_accepts_simple_read_query():
    query = "MATCH (o:Order) RETURN o.orderId LIMIT 10"
    assert validate_read_query(query) == query


def test_rejects_write_query():
    try:
        validate_read_query("CREATE (o:Order {orderId: 'test'})")
        assert False, "Write query should be rejected"
    except QueryValidationError:
        pass


def test_rejects_multiple_statements():
    try:
        validate_read_query(
            "MATCH (o:Order) RETURN o; MATCH (c:ProductCategory) RETURN c"
        )
        assert False, "Multiple statements should be rejected"
    except QueryValidationError:
        pass
