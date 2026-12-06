from app.data_pipeline.preprocess import (
    normalize_status,
    parse_created_at,
    split_categories,
)


def test_split_categories_keeps_multiple_categories_separate():
    assert split_categories("Celengan, Perabotan Rumah") == [
        "Celengan",
        "Perabotan Rumah",
    ]


def test_split_categories_handles_empty_and_duplicate_values():
    assert split_categories(None) == []
    assert split_categories("Celengan, Celengan") == ["Celengan"]


def test_normalize_status_maps_cancelled_and_completed_values():
    assert normalize_status("Batal") == "Batal"
    assert normalize_status("Selesai") == "Selesai"


def test_normalize_status_maps_received_return_window_variants():
    status = (
        "Pesanan diterima, namun Pembeli masih dapat mengajukan "
        "pengembalian hingga 2025-12-08."
    )
    assert normalize_status(status) == "Pesanan Diterima"


def test_parse_created_at_returns_none_for_missing_value():
    assert parse_created_at(None) is None


def test_parse_created_at_returns_iso_datetime():
    assert parse_created_at("2024-04-01 00:15") == "2024-04-01T00:15:00"
