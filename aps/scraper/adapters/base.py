"""Abstract base marketplace adapter."""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from aps.scraper.core.models import ScrapedProduct


class BaseMarketplaceAdapter(ABC):
    """Antarmuka wajib untuk seluruh adapter platform e-commerce (Tokopedia, Shopee, PIHPS)."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.marketplace_slug = self.config.get("slug", "unknown")

    @abstractmethod
    async def fetch(self, target_url_or_keyword: str) -> str:
        """Mengambil konten mentah (HTML atau JSON string) dari target publik."""
        pass

    @abstractmethod
    def parse(self, raw_content: str, source_url: str) -> ScrapedProduct:
        """Mengekstraksi model ScrapedProduct dari konten mentah."""
        pass

    @abstractmethod
    def validate_url(self, url: str) -> bool:
        """Memvalidasi apakah URL sesuai dengan format domain yang didukung."""
        pass
