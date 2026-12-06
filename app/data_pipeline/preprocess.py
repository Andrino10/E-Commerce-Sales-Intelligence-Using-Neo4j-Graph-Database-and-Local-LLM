from __future__ import annotations

import math
from datetime import datetime
from pathlib import Path
from typing import Iterable

import pandas as pd


def split_categories(value: object) -> list[str]:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return []
    text = str(value).strip()
    if not text:
        return []
    categories = []
    seen = set()
    for item in text.split(","):
        name = item.strip()
        if name and name not in seen:
            seen.add(name)
            categories.append(name)
    return categories


def normalize_status(value: object) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "Tidak Diketahui"
    text = str(value).strip()
    if not text:
        return "Tidak Diketahui"
    if text == "Batal":
        return "Batal"
    if text == "Selesai":
        return "Selesai"
    if text.startswith("Pesanan diterima, namun Pembeli masih dapat mengajukan"):
        return "Pesanan Diterima"
    if text in {"Sedang Dikirim", "Telah Dikirim"}:
        return text
    return text


def parse_created_at(value: object) -> str | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        parsed = pd.to_datetime(text, errors="raise")
        return parsed.isoformat()
    except (ValueError, TypeError, OverflowError):
        return None


def safe_text(value: object) -> str | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    text = str(value).strip()
    return text or None


def safe_number(value: object) -> float | int | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    try:
        number = float(value)
        if not math.isfinite(number):
            return None
        if number.is_integer():
            return int(number)
        return number
    except (ValueError, TypeError):
        return None


def row_to_graph_data(row: dict) -> dict:
    created_at = parse_created_at(row.get("Waktu Pesanan Dibuat"))
    raw_status = safe_text(row.get("Status Pesanan"))
    return {
        "orderId": str(row["order_id"]),
        "totalQty": safe_number(row.get("total_qty")),
        "totalWeightGr": safe_number(row.get("total_weight_gr")),
        "returnedQty": safe_number(row.get("total_returned_qty")),
        "discount": safe_number(row.get("Total Diskon")),
        "rawStatus": raw_status,
        "normalizedStatus": normalize_status(raw_status),
        "cancellationReason": safe_text(row.get("Alasan Pembatalan")),
        "buyerShippingCost": safe_number(
            row.get("Ongkos Kirim Dibayar oleh Pembeli")
        ),
        "shippingDiscount": safe_number(
            row.get("Estimasi Potongan Biaya Pengiriman")
        ),
        "totalPayment": safe_number(row.get("Total Pembayaran")),
        "estimatedShippingCost": safe_number(
            row.get("Perkiraan Ongkos Kirim")
        ),
        "createdAt": created_at,
        "sourceFile": safe_text(row.get("source_file")),
        "categories": split_categories(row.get("product_categories")),
        "city": safe_text(row.get("Kota/Kabupaten")),
        "province": safe_text(row.get("Provinsi")),
        "paymentMethod": safe_text(row.get("Metode Pembayaran")),
        "shippingOption": safe_text(row.get("Opsi Pengiriman")),
    }


def load_csv(csv_path: str | Path) -> list[dict]:
    frame = pd.read_csv(csv_path, sep=";", low_memory=False)
    required = {"order_id"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan: {sorted(missing)}")
    return [row_to_graph_data(row.to_dict()) for _, row in frame.iterrows()]
