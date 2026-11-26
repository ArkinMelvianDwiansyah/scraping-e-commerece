"""Data normalization utility for Indonesian e-commerce values."""
import re
from decimal import Decimal, InvalidOperation
from typing import Optional, Tuple
from aps.scraper.core.unit_parser import parse_product_size


def clean_currency_idr(raw_price: str) -> Optional[Decimal]:
    """Membersihkan string harga format Indonesia (misal: 'Rp 34.500', 'Rp1.250.000')
    menjadi objek Decimal('34500.00'). Mengembalikan None jika tidak valid.
    """
    if not raw_price:
        return None
    cleaned = re.sub(r"[^0-9.,]", "", str(raw_price).strip())
    if not cleaned:
        return None

    if "." in cleaned and "," in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "." in cleaned:
        parts = cleaned.split(".")
        if all(len(p) == 3 for p in parts[1:]):
            cleaned = cleaned.replace(".", "")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")

    try:
        val = Decimal(cleaned)
        return val if val > 0 else None
    except InvalidOperation:
        return None


def parse_sold_count(raw_sold: str) -> int:
    """Mengubah teks jumlah terjual Indonesia (misal: 'Terjual 1,5 rb+', '250 terjual')
    menjadi nilai integer 1500 atau 250.
    """
    if not raw_sold:
        return 0
    text = str(raw_sold).lower().replace("terjual", "").replace("+", "").strip()

    if "rb" in text or "ribu" in text or "k" in text:
        num_str = re.sub(r"[^0-9.,]", "", text).replace(",", ".")
        try:
            return int(float(num_str) * 1000)
        except ValueError:
            return 0

    digits = re.sub(r"[^0-9]", "", text)
    return int(digits) if digits else 0


def normalize_unit(raw_text: str) -> Tuple[Decimal, str]:
    """Mengekstrak kuantitas dan kategori satuan standar ('KG', 'LITER', 'PCS')
    menggunakan unit_parser cerdas.
    """
    meta = parse_product_size(raw_text)
    qty = meta.get("unit_quantity", 1.0)
    cat = meta.get("unit_category", "PCS")
    return Decimal(f"{qty:.4f}").normalize(), cat
