"""Unit parser and size normalizer for commodity and e-commerce products.
Detects packaging sizes (kg, gram, liter, ml, pcs, butir) from product titles and variants,
flags sachet/bundle, and computes true price per standardized unit (KG, LITER, PCS).
"""
import re
from typing import Dict, Any, Optional, Tuple


# Regex patterns for unit extraction
# Matches e.g. 5kg, 5 kg, 0.5kg, 500g, 500 gram, 500gr, 2L, 2 liter, 2000 ml, 10 pcs, isi 10
WEIGHT_KG_RE = re.compile(r'(?<!\w)(\d+(?:[\.,]\d+)?)\s*(?:kg|kilo|kilogram)\b', re.IGNORECASE)
WEIGHT_GRAM_RE = re.compile(r'(?<!\w)(\d+(?:[\.,]\d+)?)\s*(?:gram|gr|g)\b', re.IGNORECASE)
VOLUME_LITER_RE = re.compile(r'(?<!\w)(\d+(?:[\.,]\d+)?)\s*(?:liter|ltr|lt|l)\b', re.IGNORECASE)
VOLUME_ML_RE = re.compile(r'(?<!\w)(\d+(?:[\.,]\d+)?)\s*(?:ml|mili|mililiter)\b', re.IGNORECASE)
COUNT_PCS_RE = re.compile(r'(?<!\w)(?:isi\s*)?(\d+)\s*(?:pcs|pc|butir|biji|buah|sachet|bungkus|pack|lembar|pouch)\b', re.IGNORECASE)

# Bundle patterns: e.g. "isi 2 pouch", "2x2L", "twin pack", "isi 3", "2 pouch"
MULTIPACK_RE = re.compile(r'(?<!\w)(\d+)\s*(?:x|\*)\s*(\d+(?:[\.,]\d+)?)\s*(kg|g|gram|gr|l|liter|ltr|ml)\b', re.IGNORECASE)
BUNDLE_KEYWORDS_RE = re.compile(r'\b(bundle|paket|twin\s*pack|triple\s*pack|isi\s*\d+\s*pouch|buy\s*\d+\s*get\s*\d+|beli\s*\d+\s*gratis\s*\d+)\b', re.IGNORECASE)
SACHET_KEYWORDS_RE = re.compile(r'\b(sachet|saset|celup|drip\s*bag|renceng)\b', re.IGNORECASE)


def parse_product_size(title: str, default_category: str = "PCS") -> Dict[str, Any]:
    """Parse size, unit, and pack details from product title or variant text.

    Returns dict with:
        - unit_category: 'KG', 'LITER', 'PCS' (standardized)
        - unit_quantity: float in standardized unit (e.g. 0.5 for 500g, 2.0 for 2L)
        - raw_quantity: original float number
        - raw_unit: original unit found ('gram', 'ml', etc.)
        - size_label: formatted human readable size (e.g. '500 Gram', '2 Liter')
        - is_sachet: bool
        - is_bundle: bool
        - pack_count: int
    """
    if not title:
        return {
            "unit_category": default_category,
            "unit_quantity": 1.0,
            "raw_quantity": 1.0,
            "raw_unit": "pcs",
            "size_label": "1 PCS",
            "is_sachet": False,
            "is_bundle": False,
            "pack_count": 1,
        }

    clean_text = title.replace("\xa0", " ").strip()
    is_sachet = bool(SACHET_KEYWORDS_RE.search(clean_text))
    is_bundle = bool(BUNDLE_KEYWORDS_RE.search(clean_text))
    pack_count = 1

    # 1. Check Multi-pack multiplier, e.g. "2 x 2 Liter", "2x500g", "3 x 1kg"
    multi_match = MULTIPACK_RE.search(clean_text)
    if multi_match:
        try:
            count = int(multi_match.group(1))
            val = float(multi_match.group(2).replace(",", "."))
            unit_raw = multi_match.group(3).lower()
            is_bundle = True
            pack_count = count

            if unit_raw in ("kg", "kilo", "kilogram"):
                total_kg = count * val
                return {
                    "unit_category": "KG",
                    "unit_quantity": round(total_kg, 4),
                    "raw_quantity": val,
                    "raw_unit": "kg",
                    "size_label": f"{count}x {val:g} Kg ({total_kg:g} Kg)",
                    "is_sachet": is_sachet,
                    "is_bundle": True,
                    "pack_count": count,
                }
            elif unit_raw in ("g", "gr", "gram"):
                total_kg = (count * val) / 1000.0
                return {
                    "unit_category": "KG",
                    "unit_quantity": round(total_kg, 4),
                    "raw_quantity": val,
                    "raw_unit": "gram",
                    "size_label": f"{count}x {val:g} Gram ({total_kg * 1000:g}g)",
                    "is_sachet": is_sachet,
                    "is_bundle": True,
                    "pack_count": count,
                }
            elif unit_raw in ("l", "liter", "ltr"):
                total_l = count * val
                return {
                    "unit_category": "LITER",
                    "unit_quantity": round(total_l, 4),
                    "raw_quantity": val,
                    "raw_unit": "liter",
                    "size_label": f"{count}x {val:g} Liter ({total_l:g} L)",
                    "is_sachet": is_sachet,
                    "is_bundle": True,
                    "pack_count": count,
                }
            elif unit_raw in ("ml", "mili", "mililiter"):
                total_l = (count * val) / 1000.0
                return {
                    "unit_category": "LITER",
                    "unit_quantity": round(total_l, 4),
                    "raw_quantity": val,
                    "raw_unit": "ml",
                    "size_label": f"{count}x {val:g} ml ({total_l * 1000:g}ml)",
                    "is_sachet": is_sachet,
                    "is_bundle": True,
                    "pack_count": count,
                }
        except Exception:
            pass

    # 2. Check KG
    m_kg = WEIGHT_KG_RE.search(clean_text)
    if m_kg:
        try:
            val = float(m_kg.group(1).replace(",", "."))
            if 0 < val <= 500:  # reasonable commodity range
                return {
                    "unit_category": "KG",
                    "unit_quantity": round(val, 4),
                    "raw_quantity": val,
                    "raw_unit": "kg",
                    "size_label": f"{val:g} Kg",
                    "is_sachet": is_sachet,
                    "is_bundle": is_bundle,
                    "pack_count": pack_count,
                }
        except ValueError:
            pass

    # 3. Check Liter
    m_l = VOLUME_LITER_RE.search(clean_text)
    if m_l:
        try:
            val = float(m_l.group(1).replace(",", "."))
            if 0 < val <= 200:
                return {
                    "unit_category": "LITER",
                    "unit_quantity": round(val, 4),
                    "raw_quantity": val,
                    "raw_unit": "liter",
                    "size_label": f"{val:g} Liter",
                    "is_sachet": is_sachet,
                    "is_bundle": is_bundle,
                    "pack_count": pack_count,
                }
        except ValueError:
            pass

    # 4. Check Gram (Normalized to KG: e.g. 500g = 0.5 KG, 100g = 0.1 KG)
    m_g = WEIGHT_GRAM_RE.search(clean_text)
    if m_g:
        try:
            val = float(m_g.group(1).replace(",", "."))
            if 0 < val <= 100000:
                kg_val = val / 1000.0
                return {
                    "unit_category": "KG",
                    "unit_quantity": round(kg_val, 4),
                    "raw_quantity": val,
                    "raw_unit": "gram",
                    "size_label": f"{val:g} Gram",
                    "is_sachet": is_sachet,
                    "is_bundle": is_bundle,
                    "pack_count": pack_count,
                }
        except ValueError:
            pass

    # 5. Check ML (Normalized to LITER: e.g. 500ml = 0.5 LITER)
    m_ml = VOLUME_ML_RE.search(clean_text)
    if m_ml:
        try:
            val = float(m_ml.group(1).replace(",", "."))
            if 0 < val <= 100000:
                l_val = val / 1000.0
                return {
                    "unit_category": "LITER",
                    "unit_quantity": round(l_val, 4),
                    "raw_quantity": val,
                    "raw_unit": "ml",
                    "size_label": f"{val:g} ml",
                    "is_sachet": is_sachet,
                    "is_bundle": is_bundle,
                    "pack_count": pack_count,
                }
        except ValueError:
            pass

    # 6. Check Count / Pcs / Butir
    m_pcs = COUNT_PCS_RE.search(clean_text)
    if m_pcs:
        try:
            val = float(m_pcs.group(1))
            if 0 < val <= 10000:
                return {
                    "unit_category": "PCS",
                    "unit_quantity": round(val, 2),
                    "raw_quantity": val,
                    "raw_unit": "pcs",
                    "size_label": f"{int(val)} PCS",
                    "is_sachet": is_sachet,
                    "is_bundle": is_bundle,
                    "pack_count": int(val),
                }
        except ValueError:
            pass

    # Default fallback
    return {
        "unit_category": default_category,
        "unit_quantity": 1.0,
        "raw_quantity": 1.0,
        "raw_unit": "pcs",
        "size_label": "1 PCS",
        "is_sachet": is_sachet,
        "is_bundle": is_bundle,
        "pack_count": 1,
    }


def calculate_normalized_price(price: float, title: str, default_category: str = "PCS") -> Tuple[float, str, Dict[str, Any]]:
    """Calculate price per normalized unit (Rp/KG, Rp/LITER, Rp/PCS) based on parsed title.

    Returns:
        (price_per_unit, unit_category, size_meta)
    """
    meta = parse_product_size(title, default_category=default_category)
    qty = meta.get("unit_quantity", 1.0)
    category = meta.get("unit_category", "PCS")

    if qty and qty > 0 and price > 0:
        price_per_unit = round(price / qty, 2)
    else:
        price_per_unit = price

    return price_per_unit, category, meta


_MEASURE_SYNONYM_RE = re.compile(r'^(\d+(?:[\.,]\d+)?)\s*(gram|gr|g|kg|kilo|kilogram|liter|ltr|lt|l|ml|mililiter)$', re.IGNORECASE)


def matches_must_include(title_lower: str, must_terms: list) -> bool:
    """Match required terms in product title, treating weight/volume unit variants (250g, 250 gr, 250 gram) uniformly."""
    if not must_terms:
        return True
    text = (title_lower or "").lower()
    for raw_w in must_terms:
        w = (raw_w or "").strip().lower()
        if not w:
            continue
        if w in text:
            continue
        m = _MEASURE_SYNONYM_RE.match(w)
        if not m:
            return False
        num = m.group(1).replace(",", ".")
        unit = m.group(2).lower()
        if unit in ("g", "gr", "gram"):
            alt_re = rf'(?<!\d){re.escape(num)}\s*(?:gram|gr|g)\b'
        elif unit in ("kg", "kilo", "kilogram"):
            alt_re = rf'(?<!\d){re.escape(num)}\s*(?:kilogram|kilo|kg)\b'
        elif unit in ("l", "lt", "ltr", "liter"):
            alt_re = rf'(?<!\d){re.escape(num)}\s*(?:liter|ltr|lt|l)\b'
        else:
            alt_re = rf'(?<!\d){re.escape(num)}\s*(?:mililiter|mili|ml)\b'
        if not re.search(alt_re, text):
            return False
    return True


def matches_target_unit(unit_cat: str, unit_qty: float, target_unit: Optional[str]) -> bool:
    """Check whether normalized unit matches filter target, mapping GRAM to sub-kilogram weights (< 1 KG)."""
    if not target_unit or target_unit.upper() in ("ALL", "SEMUA", ""):
        return True
    target = target_unit.upper()
    cat = (unit_cat or "").upper()
    if target == "GRAM":
        return cat == "GRAM" or (cat == "KG" and 0 < float(unit_qty or 0) < 1.0)
    return cat == target
