import math
from numbers import Real


FIELD_LABELS = {
    "kategori": "kategori",
    "category": "kategori",
    "provinsi": "provinsi",
    "province": "provinsi",
    "kota": "kota/kabupaten",
    "city": "kota/kabupaten",
    "status": "status",
    "opsi_pengiriman": "opsi pengiriman",
    "shippingoption": "opsi pengiriman",
    "metode_pembayaran": "metode pembayaran",
    "paymentmethod": "metode pembayaran",
    "month": "bulan",
}


def build_answer_chart(rows: list[dict]) -> dict | None:
    if not rows:
        return None

    fields = list(rows[0])
    label_field = next(
        (
            field
            for field in fields
            if any(isinstance(row.get(field), str) for row in rows)
        ),
        None,
    )
    numeric_fields = [
        field
        for field in fields
        if any(_is_number(row.get(field)) for row in rows)
    ]
    if label_field is None or not numeric_fields:
        return None

    value_field = numeric_fields[-1]
    items = [
        {"label": str(row[label_field]), "value": row[value_field]}
        for row in rows[:20]
        if isinstance(row.get(label_field), str) and _is_number(row.get(value_field))
    ]
    if not items:
        return None

    dimension = FIELD_LABELS.get(label_field.lower(), label_field.replace("_", " "))
    measure = value_field.lower()
    if "payment" in measure or "pembayaran" in measure or "revenue" in measure:
        unit = "rupiah"
        metric = "nilai pembayaran"
    elif "qty" in measure or "kuantitas" in measure or "jumlah_unit" in measure:
        unit = "unit"
        metric = "jumlah unit"
    else:
        unit = "transaksi"
        metric = "jumlah transaksi"

    chart_type = "line" if dimension == "bulan" else "bar"
    title = (
        f"Tren {metric} per bulan"
        if chart_type == "line"
        else f"{metric.capitalize()} berdasarkan {dimension}"
    )
    return {
        "type": chart_type,
        "title": title,
        "labelField": label_field,
        "valueField": value_field,
        "unit": unit,
        "items": items,
    }


def _is_number(value: object) -> bool:
    return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value)
