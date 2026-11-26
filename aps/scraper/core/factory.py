"""Marketplace Adapter Registry & Factory."""
from typing import Dict, Any, Optional, List, TYPE_CHECKING

if TYPE_CHECKING:
    from aps.scraper.adapters.base import BaseMarketplaceAdapter


class AdapterFactory:
    """Registry and factory for marketplace adapters."""

    _instances: Dict[str, Any] = {}

    @classmethod
    def get_adapter(cls, slug: str):
        """Get or instantiate singleton adapter for given marketplace slug."""
        clean_slug = slug.strip().lower()

        if clean_slug in cls._instances:
            return cls._instances[clean_slug]

        if clean_slug == "tokopedia":
            from aps.scraper.adapters.tokopedia import TokopediaAdapter
            cls._instances[clean_slug] = TokopediaAdapter()
            return cls._instances[clean_slug]
        elif clean_slug == "shopee":
            from aps.scraper.adapters.shopee import ShopeeAdapter
            cls._instances[clean_slug] = ShopeeAdapter()
            return cls._instances[clean_slug]
        else:
            raise ValueError(f"Adapter untuk platform '{slug}' belum didukung.")

    @classmethod
    def detect_adapter_by_url(cls, url: str):
        """Detect and return suitable adapter based on URL domain."""
        for slug in ["tokopedia", "shopee"]:
            adapter = cls.get_adapter(slug)
            if adapter.validate_url(url):
                return adapter
        return None

    @classmethod
    def list_supported_slugs(cls) -> List[str]:
        return ["tokopedia", "shopee"]
