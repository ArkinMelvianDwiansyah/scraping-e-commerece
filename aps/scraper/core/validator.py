"""Quality gate & anomaly validator for scraped products."""
from decimal import Decimal
from typing import Optional, Tuple
from aps.scraper.core.models import ScrapedProduct


class ProductValidator:
    """Memvalidasi keabsahan data hasil scraping sebelum disimpan ke database."""

    @staticmethod
    def validate_price(product: ScrapedProduct) -> Tuple[bool, Optional[str]]:
        """Memvalidasi bahwa harga produk adalah angka positif yang masuk akal."""
        if product.price_current is None or product.price_current <= 0:
            return False, "Harga bersih kosong atau kurang dari sama dengan Rp 0"
        return True, None

    @staticmethod
    def check_anomaly(
        current_price: Decimal,
        seven_day_moving_avg: Optional[Decimal]
    ) -> Tuple[bool, Optional[str], int]:
        """Mengecek deviasi lonjakan/penurunan harga terhadap moving average 7 hari.

        Return: (is_anomalous, reason, tier_level [0, 1, 2])
        Tier 1: Warning (>25%) untuk Procurement Alert
        Tier 2: Critical Anomaly (>50%) untuk Engineering Alert
        """
        if not seven_day_moving_avg or seven_day_moving_avg <= 0:
            return False, None, 0

        diff_ratio = abs(current_price - seven_day_moving_avg) / seven_day_moving_avg

        if diff_ratio >= Decimal("0.50"):
            pct = int(diff_ratio * 100)
            reason = f"CRITICAL ANOMALY: Harga berubah {pct}% dibanding rata-rata 7 hari (Rp {seven_day_moving_avg:,.0f} -> Rp {current_price:,.0f})"
            return True, reason, 2
        elif diff_ratio >= Decimal("0.25"):
            pct = int(diff_ratio * 100)
            reason = f"WARNING ALERT: Perubahan harga {pct}% terdeteksi (Rp {seven_day_moving_avg:,.0f} -> Rp {current_price:,.0f})"
            return False, reason, 1

        return False, None, 0
