from __future__ import annotations


GRAPH_SPECS = {
    "cancellation": {
        "layers": ["Order", "OrderStatus", "ShippingOption"],
        "title": "Pesanan batal, status, dan opsi pengiriman",
    },
    "province": {
        "layers": ["Order", "Region"],
        "title": "Pesanan dan wilayah tujuan",
    },
    "category": {
        "layers": ["Order", "ProductCategory"],
        "title": "Pesanan dan kategori produk",
    },
}


def create_graph_query(cypher: str, rows: list[dict]) -> dict | None:
    normalized = cypher.upper()
    if "HAS_STATUS" in normalized and "USES_SHIPPING" in normalized:
        kind = "cancellation"
        label_field = "opsi_pengiriman"
        query = """
            MATCH (o:Order)-[:HAS_STATUS]->(status:OrderStatus {name: 'Batal'})
            MATCH (o)-[:USES_SHIPPING]->(shipping:ShippingOption)
            WHERE shipping.name IN $labels
            RETURN o.orderId AS orderId, o.normalizedStatus AS status,
                   shipping.name AS shippingOption
            ORDER BY o.orderId
            LIMIT 12
        """
    elif "SHIPPED_TO" in normalized:
        kind = "province"
        label_field = "provinsi"
        query = """
            MATCH (o:Order)-[:SHIPPED_TO]->(region:Region)
            WHERE region.province IN $labels
            RETURN o.orderId AS orderId, o.normalizedStatus AS status,
                   region.city AS city, region.province AS province
            ORDER BY o.orderId
            LIMIT 12
        """
    elif "CONTAINS_CATEGORY" in normalized:
        kind = "category"
        label_field = "kategori"
        query = """
            MATCH (o:Order)-[:CONTAINS_CATEGORY]->(category:ProductCategory)
            WHERE category.name IN $labels
            RETURN o.orderId AS orderId, o.normalizedStatus AS status,
                   category.name AS category
            ORDER BY o.orderId
            LIMIT 12
        """
    else:
        return None

    labels = list(dict.fromkeys(
        row[label_field]
        for row in rows
        if isinstance(row.get(label_field), str) and row[label_field]
    ))
    if not labels:
        return None

    return {
        "kind": kind,
        "query": query,
        "parameters": {"labels": labels},
        **GRAPH_SPECS[kind],
    }


def build_answer_graph(rows: list[dict], kind: str) -> dict | None:
    if kind not in GRAPH_SPECS or not rows:
        return None

    nodes: dict[str, dict] = {}
    relationships: dict[tuple[str, str, str], dict] = {}

    def add_node(node_id: str, label: str, node_type: str, details: str = "") -> None:
        nodes.setdefault(
            node_id,
            {"id": node_id, "label": label, "type": node_type, "details": details},
        )

    def add_relationship(source: str, target: str, relation_type: str) -> None:
        key = (source, target, relation_type)
        relationships.setdefault(
            key,
            {
                "id": f"{source}|{relation_type}|{target}",
                "source": source,
                "target": target,
                "type": relation_type,
            },
        )

    for row in rows:
        order_id = row.get("orderId")
        if not isinstance(order_id, str) or not order_id:
            continue
        order_node_id = f"order:{order_id}"
        status = row.get("status")
        add_node(
            order_node_id,
            order_id,
            "Order",
            f"Status: {status}" if isinstance(status, str) else "",
        )

        if kind == "category":
            category = row.get("category")
            if not isinstance(category, str) or not category:
                continue
            category_node_id = f"category:{category}"
            add_node(category_node_id, category, "ProductCategory")
            add_relationship(order_node_id, category_node_id, "CONTAINS_CATEGORY")
        elif kind == "province":
            city = row.get("city") or "Kota tidak diketahui"
            province = row.get("province") or "Provinsi tidak diketahui"
            region_node_id = f"region:{province}|{city}"
            add_node(region_node_id, str(city), "Region", str(province))
            add_relationship(order_node_id, region_node_id, "SHIPPED_TO")
        else:
            shipping = row.get("shippingOption")
            if not isinstance(shipping, str) or not shipping:
                continue
            status_name = str(status or "Batal")
            status_node_id = f"status:{status_name}"
            shipping_node_id = f"shipping:{shipping}"
            add_node(status_node_id, status_name, "OrderStatus")
            add_node(shipping_node_id, shipping, "ShippingOption")
            add_relationship(order_node_id, status_node_id, "HAS_STATUS")
            add_relationship(order_node_id, shipping_node_id, "USES_SHIPPING")

    if not relationships:
        return None

    return {
        **GRAPH_SPECS[kind],
        "nodes": list(nodes.values()),
        "relationships": list(relationships.values()),
        "sampleLimit": 12,
    }
