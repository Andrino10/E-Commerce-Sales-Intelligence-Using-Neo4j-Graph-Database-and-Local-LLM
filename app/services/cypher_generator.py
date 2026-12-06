from app.services.ollama_service import OllamaService


SCHEMA = """
Node: Order(orderId, totalQty, totalPayment, normalizedStatus, cancellationReason, createdAt)
Node: ProductCategory(name)
Node: Region(city, province)
Node: PaymentMethod(name)
Node: ShippingOption(name)
Node: OrderStatus(name)
Relationships: CONTAINS_CATEGORY, SHIPPED_TO, PAID_USING, USES_SHIPPING, HAS_STATUS, CREATED_IN
"""


def generate_cypher(question: str) -> str:
    text = question.lower()
    if "kategori" in text and "terbanyak" in text:
        return (
            "MATCH (o:Order)-[:CONTAINS_CATEGORY]->(c:ProductCategory) "
            "RETURN c.name AS kategori, count(DISTINCT o) AS jumlah_transaksi "
            "ORDER BY jumlah_transaksi DESC LIMIT 10"
        )
    if "provinsi" in text and ("tertinggi" in text or "terbanyak" in text):
        return (
            "MATCH (o:Order)-[:SHIPPED_TO]->(r:Region) "
            "RETURN r.province AS provinsi, count(DISTINCT o) AS jumlah_transaksi "
            "ORDER BY jumlah_transaksi DESC LIMIT 10"
        )
    if "batal" in text:
        return (
            "MATCH (o:Order)-[:HAS_STATUS]->(s:OrderStatus) "
            "MATCH (o)-[:USES_SHIPPING]->(ship:ShippingOption) "
            "WHERE s.name = 'Batal' "
            "RETURN ship.name AS opsi_pengiriman, "
            "count(DISTINCT o) AS jumlah_transaksi "
            "ORDER BY jumlah_transaksi DESC LIMIT 10"
        )
    return (
        "MATCH (o:Order)-[:CONTAINS_CATEGORY]->(c:ProductCategory) "
        "RETURN c.name AS kategori, count(DISTINCT o) AS jumlah_transaksi "
        "ORDER BY jumlah_transaksi DESC LIMIT 10"
    )
