from app.services.answer_graph import build_answer_graph, create_graph_query


def test_category_answer_uses_real_order_to_category_relationships():
    graph_query = create_graph_query(
        "MATCH (o:Order)-[:CONTAINS_CATEGORY]->(c:ProductCategory) "
        "RETURN c.name AS kategori, count(DISTINCT o) AS jumlah_transaksi",
        [{"kategori": "Celengan", "jumlah_transaksi": 5869}],
    )

    assert graph_query["kind"] == "category"
    assert graph_query["parameters"] == {"labels": ["Celengan"]}
    assert "CONTAINS_CATEGORY" in graph_query["query"]


def test_cancellation_answer_graph_contains_status_and_shipping_edges():
    graph_query = create_graph_query(
        "MATCH (o:Order)-[:HAS_STATUS]->(s:OrderStatus) "
        "MATCH (o)-[:USES_SHIPPING]->(ship:ShippingOption) "
        "WHERE s.name = 'Batal' RETURN ship.name AS opsi_pengiriman",
        [{"opsi_pengiriman": "Hemat Kargo"}],
    )

    assert graph_query["kind"] == "cancellation"
    assert "HAS_STATUS" in graph_query["query"]
    assert "USES_SHIPPING" in graph_query["query"]


def test_build_graph_deduplicates_nodes_and_keeps_real_relationship_types():
    graph = build_answer_graph(
        [
            {
                "orderId": "ORD_1",
                "category": "Celengan",
                "relationship": "CONTAINS_CATEGORY",
                "status": "Selesai",
            },
            {
                "orderId": "ORD_1",
                "category": "Mangkok",
                "relationship": "CONTAINS_CATEGORY",
                "status": "Selesai",
            },
        ],
        "category",
    )

    assert [node["type"] for node in graph["nodes"]] == [
        "Order",
        "ProductCategory",
        "ProductCategory",
    ]
    assert len(graph["relationships"]) == 2
    assert graph["relationships"][0]["type"] == "CONTAINS_CATEGORY"
    assert graph["layers"] == ["Order", "ProductCategory"]


def test_cancellation_graph_shows_order_status_and_shipping_relationships():
    graph = build_answer_graph(
        [
            {
                "orderId": "ORD_2",
                "status": "Batal",
                "shippingOption": "Hemat Kargo",
            }
        ],
        "cancellation",
    )

    assert {node["type"] for node in graph["nodes"]} == {
        "Order",
        "OrderStatus",
        "ShippingOption",
    }
    assert {relationship["type"] for relationship in graph["relationships"]} == {
        "HAS_STATUS",
        "USES_SHIPPING",
    }


def test_region_graph_keeps_province_as_region_detail():
    graph = build_answer_graph(
        [
            {
                "orderId": "ORD_3",
                "status": "Selesai",
                "city": "KOTA BANDUNG",
                "province": "JAWA BARAT",
            }
        ],
        "province",
    )

    region = next(node for node in graph["nodes"] if node["type"] == "Region")
    assert region["label"] == "KOTA BANDUNG"
    assert region["details"] == "JAWA BARAT"
    assert graph["relationships"][0]["type"] == "SHIPPED_TO"
