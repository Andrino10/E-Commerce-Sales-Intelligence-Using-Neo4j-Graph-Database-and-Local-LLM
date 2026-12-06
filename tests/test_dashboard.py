from fastapi.testclient import TestClient

import app.api.routes as routes
from app.main import app


class DashboardNeo4j:
    def __init__(self, *, available=True):
        self.available = available

    def verify(self):
        return self.available

    def run(self, query, parameters=None):
        if "AS totalOrders" in query:
            return [{
                "totalOrders": 20_848,
                "totalRevenue": 12_500_000,
                "averageOrderValue": 599_578.37,
                "cancelledOrders": 2_830,
                "returnedQty": 14,
                "datedOrders": 18_868,
            }]
        if "AS provinceCount" in query:
            return [{
                "provinceCount": 34,
                "cityCount": 424,
                "categoryCount": 38,
                "paymentMethodCount": 12,
                "shippingOptionCount": 45,
            }]
        if "AS province" in query and "LIMIT 8" in query:
            return [{"province": "JAWA BARAT", "transactions": 4_000}]
        if "AS province" in query:
            return [
                {"province": "JAWA BARAT", "transactions": 4_000},
                {"province": "BANTEN", "transactions": 2_000},
            ]
        if "AS month" in query:
            return [{"month": "2025-11", "transactions": 125, "revenue": 750_000}]
        if "AS category" in query:
            return [{"category": "Celengan", "transactions": 5_869}]
        if "AS province" in query:
            return [{"province": "JAWA BARAT", "transactions": 4_000}]
        if "AS status" in query:
            return [{"status": "Selesai", "transactions": 17_768}]
        if "AS shippingOption" in query:
            return [{"shippingOption": "Ekonomi", "transactions": 500}]
        raise AssertionError(f"Unexpected dashboard query: {query}")

    def close(self):
        pass


def test_dashboard_returns_data_backed_summary_and_chart_series(monkeypatch):
    monkeypatch.setattr(routes, "Neo4jService", DashboardNeo4j)
    response = TestClient(app).get("/api/dashboard")

    assert response.status_code == 200
    data = response.json()
    assert data["summary"]["totalOrders"] == 20_848
    assert data["summary"]["cancelledOrders"] == 2_830
    assert data["coverage"]["provinceCount"] == 34
    assert data["coverage"]["cityCount"] == 424
    assert [row["province"] for row in data["provinces"]] == [
        "JAWA BARAT",
        "BANTEN",
    ]
    assert data["monthlyTrend"][0]["month"] == "2025-11"
    assert data["topCategories"][0]["category"] == "Celengan"
    assert data["topProvinces"][0]["province"] == "JAWA BARAT"
    assert data["orderStatuses"][0]["status"] == "Selesai"
    assert data["cancellationsByShipping"][0]["shippingOption"] == "Ekonomi"


def test_dashboard_returns_service_unavailable_when_neo4j_is_offline(monkeypatch):
    monkeypatch.setattr(
        routes, "Neo4jService", lambda: DashboardNeo4j(available=False)
    )
    response = TestClient(app).get("/api/dashboard")

    assert response.status_code == 503
