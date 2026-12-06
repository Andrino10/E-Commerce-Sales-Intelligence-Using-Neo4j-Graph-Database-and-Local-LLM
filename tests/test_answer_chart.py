from app.services.answer_chart import build_answer_chart


def test_builds_bar_chart_from_categorical_query_results():
    rows = [
        {"kategori": "Celengan", "jumlah_transaksi": 5869},
        {"kategori": "Mangkok Sambal / Saus", "jumlah_transaksi": 3952},
    ]

    chart = build_answer_chart(rows)

    assert chart == {
        "type": "bar",
        "title": "Jumlah transaksi berdasarkan kategori",
        "labelField": "kategori",
        "valueField": "jumlah_transaksi",
        "unit": "transaksi",
        "items": [
            {"label": "Celengan", "value": 5869},
            {"label": "Mangkok Sambal / Saus", "value": 3952},
        ],
    }


def test_returns_no_chart_when_results_have_no_numeric_measure():
    assert build_answer_chart([{"pesan": "Tidak ada data"}]) is None


def test_skips_rows_with_non_numeric_measure():
    chart = build_answer_chart([
        {"provinsi": "JAWA BARAT", "jumlah": 10},
        {"provinsi": "BANTEN", "jumlah": None},
    ])

    assert chart["items"] == [{"label": "JAWA BARAT", "value": 10}]


def test_builds_line_chart_for_monthly_results():
    chart = build_answer_chart([
        {"month": "2025-10", "transactions": 120},
        {"month": "2025-11", "transactions": 135},
    ])

    assert chart["type"] == "line"
    assert chart["title"] == "Tren jumlah transaksi per bulan"
    assert chart["unit"] == "transaksi"


def test_ask_endpoint_includes_chart_built_from_query_rows(monkeypatch):
    import app.api.routes as routes
    from fastapi.testclient import TestClient

    from app.main import app

    class Neo4jStub:
        def verify(self):
            return True

        def run(self, query, parameters=None):
            if "AS orderId" in query:
                return [
                    {
                        "orderId": "ORD_1",
                        "status": "Selesai",
                        "category": "Celengan",
                    }
                ]
            return [
                {"kategori": "Celengan", "jumlah_transaksi": 5869},
                {"kategori": "Mangkok Sambal / Saus", "jumlah_transaksi": 3952},
            ]

        def close(self):
            pass

    class OllamaStub:
        def chat(self, question, cypher, rows):
            return "Celengan memiliki transaksi terbanyak."

    monkeypatch.setattr(routes, "Neo4jService", Neo4jStub)
    monkeypatch.setattr(routes, "OllamaService", OllamaStub)

    response = TestClient(app).post(
        "/api/ask",
        json={"question": "Kategori produk apa yang memiliki transaksi terbanyak?"},
    )

    assert response.status_code == 200
    assert response.json()["chart"]["items"][0] == {
        "label": "Celengan",
        "value": 5869,
    }
    assert response.json()["graph"]["relationships"][0]["type"] == "CONTAINS_CATEGORY"
