from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.config import settings
from app.services.answer_chart import build_answer_chart
from app.services.answer_graph import build_answer_graph, create_graph_query
from app.services.cypher_generator import generate_cypher
from app.services.neo4j_service import Neo4jService
from app.services.ollama_service import OllamaService
from app.services.query_validator import QueryValidationError, validate_read_query


router = APIRouter(prefix="/api")


class QuestionRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@router.get("/health")
def health() -> dict:
    neo4j = Neo4jService()
    ollama = OllamaService()
    neo4j_ok = neo4j.verify()
    neo4j.close()
    return {
        "status": "ok",
        "neo4j": neo4j_ok,
        "ollama": ollama.is_available(),
        "model": settings.ollama_model,
    }


@router.get("/dashboard")
def dashboard() -> dict:
    neo4j = Neo4jService()
    if not neo4j.verify():
        neo4j.close()
        raise HTTPException(
            status_code=503,
            detail="Neo4j tidak dapat dihubungi. Jalankan database terlebih dahulu.",
        )

    queries = {
        "summary": """
            MATCH (o:Order)
            RETURN count(o) AS totalOrders,
                   sum(o.totalPayment) AS totalRevenue,
                   avg(o.totalPayment) AS averageOrderValue,
                   count(CASE WHEN o.normalizedStatus = 'Batal' THEN 1 END) AS cancelledOrders,
                   sum(o.returnedQty) AS returnedQty,
                   count(o.createdAt) AS datedOrders
        """,
        "coverage": """
            CALL () {
                OPTIONAL MATCH (r:Region)
                RETURN count(DISTINCT r.province) AS provinceCount,
                       count(DISTINCT r.city) AS cityCount
            }
            CALL () {
                OPTIONAL MATCH (c:ProductCategory)
                RETURN count(c) AS categoryCount
            }
            CALL () {
                OPTIONAL MATCH (p:PaymentMethod)
                RETURN count(p) AS paymentMethodCount
            }
            CALL () {
                OPTIONAL MATCH (s:ShippingOption)
                RETURN count(s) AS shippingOptionCount
            }
            RETURN provinceCount, cityCount, categoryCount,
                   paymentMethodCount, shippingOptionCount
        """,
        "monthlyTrend": """
            MATCH (o:Order)-[:CREATED_IN]->(m:Month)
            RETURN m.key AS month, count(DISTINCT o) AS transactions,
                   sum(o.totalPayment) AS revenue
            ORDER BY month
        """,
        "topCategories": """
            MATCH (o:Order)-[:CONTAINS_CATEGORY]->(c:ProductCategory)
            RETURN c.name AS category, count(DISTINCT o) AS transactions
            ORDER BY transactions DESC
            LIMIT 8
        """,
        "topProvinces": """
            MATCH (o:Order)-[:SHIPPED_TO]->(r:Region)
            RETURN r.province AS province, count(DISTINCT o) AS transactions
            ORDER BY transactions DESC
            LIMIT 8
        """,
        "provinces": """
            MATCH (o:Order)-[:SHIPPED_TO]->(r:Region)
            RETURN r.province AS province, count(DISTINCT o) AS transactions
            ORDER BY transactions DESC
        """,
        "orderStatuses": """
            MATCH (o:Order)
            RETURN o.normalizedStatus AS status, count(o) AS transactions
            ORDER BY transactions DESC
        """,
        "cancellationsByShipping": """
            MATCH (o:Order)-[:USES_SHIPPING]->(s:ShippingOption)
            WHERE o.normalizedStatus = 'Batal'
            RETURN s.name AS shippingOption, count(DISTINCT o) AS transactions
            ORDER BY transactions DESC
            LIMIT 5
        """,
    }

    try:
        results = {
            key: neo4j.run(query)
            for key, query in queries.items()
        }
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Gagal mengambil statistik Neo4j: {exc}"
        ) from exc
    finally:
        neo4j.close()

    summary = results["summary"][0] if results["summary"] else {}
    coverage = results["coverage"][0] if results["coverage"] else {}
    return {
        "summary": {
            "totalOrders": summary.get("totalOrders", 0) or 0,
            "totalRevenue": summary.get("totalRevenue", 0) or 0,
            "averageOrderValue": summary.get("averageOrderValue", 0) or 0,
            "cancelledOrders": summary.get("cancelledOrders", 0) or 0,
            "returnedQty": summary.get("returnedQty", 0) or 0,
            "datedOrders": summary.get("datedOrders", 0) or 0,
        },
        "coverage": {
            "provinceCount": coverage.get("provinceCount", 0) or 0,
            "cityCount": coverage.get("cityCount", 0) or 0,
            "categoryCount": coverage.get("categoryCount", 0) or 0,
            "paymentMethodCount": coverage.get("paymentMethodCount", 0) or 0,
            "shippingOptionCount": coverage.get("shippingOptionCount", 0) or 0,
        },
        "monthlyTrend": results["monthlyTrend"],
        "topCategories": results["topCategories"],
        "topProvinces": results["topProvinces"],
        "provinces": results["provinces"],
        "orderStatuses": results["orderStatuses"],
        "cancellationsByShipping": results["cancellationsByShipping"],
    }


@router.post("/ask")
def ask(request: QuestionRequest) -> dict:
    cypher = generate_cypher(request.question)
    try:
        cypher = validate_read_query(cypher)
    except QueryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    neo4j = Neo4jService()
    if not neo4j.verify():
        neo4j.close()
        raise HTTPException(
            status_code=503,
            detail="Neo4j tidak dapat dihubungi. Jalankan database terlebih dahulu.",
        )
    try:
        rows = neo4j.run(cypher)
        graph_spec = create_graph_query(cypher, rows)
        graph = None
        if graph_spec:
            graph_rows = neo4j.run(
                graph_spec["query"], graph_spec["parameters"]
            )
            graph = build_answer_graph(graph_rows, graph_spec["kind"])
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Query Neo4j gagal: {exc}") from exc
    finally:
        neo4j.close()

    ollama = OllamaService()
    answer = ollama.chat(request.question, cypher, rows)
    return {
        "answer": answer,
        "cypher": cypher,
        "rows": rows[:50],
        "chart": build_answer_chart(rows),
        "graph": graph,
    }
