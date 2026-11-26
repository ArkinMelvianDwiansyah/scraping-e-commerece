"""APS Multi-Marketplace Scraper - Enterprise Runner.
Mendukung Tokopedia & Shopee Indonesia:
  1. Komparasi Pasar Massal (Bulk Search): Mengambil puluhan hingga ratusan produk komparasi,
     menghitung harga satuan (Rp/Kg, Rp/Liter), komparasi harga antar-platform, dan ekspor ke Excel (CSV) & JSON.
  2. Ekstraksi Mendalam 7 Pilar Intelijen Pasar dari Link URL Langsung (Tokopedia / Shopee).
"""
import sys
import os
import asyncio
import json
import csv
from decimal import Decimal
from pathlib import Path

# Pastikan root folder SCRAPING-APS masuk ke PYTHONPATH
ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR))

from aps.scraper.adapters.tokopedia import TokopediaAdapter
from aps.scraper.adapters.shopee import ShopeeAdapter
from aps.scraper.core.models import ScrapedProduct

DEFAULT_SAMPLE_KEYWORD = "Beras Murah"

def print_separator(title=""):
    print("=" * 88)
    if title:
        print(f"   {title.upper()}")
        print("=" * 88)

def format_single_product_output(prod: ScrapedProduct):
    print_separator(f"HASIL EKSTRAKSI 7 PILAR INTELIJEN: {prod.marketplace_slug.upper()}")
    
    unit_qty = prod.specifications.get("unit_quantity", 1.0)
    unit_cat = prod.specifications.get("unit_category", "PCS")
    unit_price = prod.price_current / Decimal(str(unit_qty)) if unit_qty and unit_qty > 0 else prod.price_current
    
    print(f"\n[1. IDENTITAS PRODUK]")
    print(f"  • Platform        : {prod.marketplace_slug.title()}")
    print(f"  • Nama Barang     : {prod.product_name}")
    print(f"  • Platform ID     : {prod.platform_product_id or '-'}")
    print(f"  • Shop ID         : {prod.platform_shop_id or '-'}")
    print(f"  • Merek           : {prod.brand or '-'}")
    print(f"  • Kategori        : {' > '.join(prod.category_breadcrumb) if prod.category_breadcrumb else '-'}")
    print(f"  • Jumlah Gambar   : {len(prod.image_urls)} foto resolusi tinggi")
    
    print(f"\n[2. HARGA & STRATEGI GROSIR]")
    print(f"  • Harga Bersih    : Rp {prod.price_current:,.2f}")
    print(f"  • Harga/Satuan    : Rp {unit_price:,.2f} / {unit_cat}")
    print(f"  • Harga Coret     : Rp {prod.price_original:,.2f}" if prod.price_original and prod.price_original > prod.price_current else "  • Harga Coret     : Tidak ada promo coret")
    print(f"  • Diskon          : {prod.discount_pct}%" if prod.discount_pct > 0 else "  • Diskon          : 0%")
    print(f"  • Tiering Grosir  : {prod.wholesale_tiers if prod.wholesale_tiers else 'Tidak ada harga grosir bertingkat'}")
    
    print(f"\n[3. PENJUALAN & SENTIMEN PASAR]")
    print(f"  • Total Terjual   : {prod.units_sold:,} unit")
    print(f"  • Rating          : {prod.rating} ★ (dari {prod.review_count:,} ulasan)")
    
    print(f"\n[4. STOK & ATURAN PEMBELIAN]")
    print(f"  • Status Stok     : {prod.stock_status} (Tersedia)")
    print(f"  • Min. Pembelian  : {prod.min_order_qty} pcs")
    print(f"  • Maks. Pembelian : {prod.max_order_qty if prod.max_order_qty else 'Tidak dibatasi'} pcs")
    
    print(f"\n[5. PROFIL PENJUAL]")
    print(f"  • Nama Toko       : {prod.store_name or '-'}")
    print(f"  • Lokasi Toko     : {prod.store_city or '-'}")
    print(f"  • Tipe Toko       : {prod.store_type or '-'}")
    
    print(f"\n[6. LOGISTIK & PENGIRIMAN]")
    print(f"  • Berat Paket     : {prod.package_weight_gram:,} gram" if prod.package_weight_gram else "  • Berat Paket     : -")
    print(f"  • Kurir Didukung  : {', '.join(prod.supported_couriers) if prod.supported_couriers else '-'}")
    
    print_separator()
    print(f"Waktu Scraping: {prod.scraped_at.strftime('%d-%m-%Y %H:%M:%S UTC')}")
    print(f"URL Sumber    : {prod.product_url}")
    print_separator()

def display_and_export_bulk(keyword: str, items: list):
    if not items:
        print(f"\n[!] Tidak ada produk relevan yang ditemukan untuk '{keyword}'.")
        return

    # Urutkan berdasarkan harga terendah ke tertinggi
    items.sort(key=lambda x: x["price_current"])

    print_separator(f"HASIL KOMPARASI PASAR: '{keyword}' ({len(items)} PRODUK)")
    
    header = f"{'No':<3} | {'Platform':<9} | {'Nama Produk':<38} | {'Harga (Rp)':<11} | {'Harga/Unit':<14} | {'Terjual':<10} | {'Rating':<6} | {'Toko & Kota':<24}"
    print(header)
    print("-" * len(header))
    
    for idx, it in enumerate(items):
        plat = it.get("marketplace", "tokopedia").capitalize()[:9]
        name_disp = it['name'][:38]
        price_disp = f"Rp {it['price_current']:>8,}"
        unit_disp = f"Rp {int(it['unit_price']):>6,}/{it['unit_category']}"
        sold_disp = it['sold_text'][:10]
        rating_disp = f"{it['rating']}★" if it['rating'] > 0 else "-"
        store_disp = f"{it['store_name'][:13]} ({it['store_city'][:8]})"
        
        print(f"#{idx+1:02d} | {plat:<9} | {name_disp:<38} | {price_disp:<11} | {unit_disp:<14} | {sold_disp:<10} | {rating_disp:<6} | {store_disp:<24}")
        
    print("-" * len(header))
    
    # Ringkasan Intelijen Harga Pasar Multichannel
    prices = [it["price_current"] for it in items]
    min_price = min(prices)
    max_price = max(prices)
    avg_price = sum(prices) / len(prices)
    top_sold = max(items, key=lambda x: x["units_sold"])

    tokopedia_items = [it for it in items if it.get("marketplace") == "tokopedia"]
    shopee_items = [it for it in items if it.get("marketplace") == "shopee"]

    print("\n[RINGKASAN INTELIJEN HARGA PASAR]")
    print(f"  • Total Produk Terkumpul : {len(items)} listing")
    if tokopedia_items:
        avg_tokped = sum(x["price_current"] for x in tokopedia_items) / len(tokopedia_items)
        min_tokped = min(x["price_current"] for x in tokopedia_items)
        print(f"  • Tokopedia ({len(tokopedia_items)} item)     : Rata-rata Rp {avg_tokped:,.2f} | Termurah Rp {min_tokped:,.2f}")
    if shopee_items:
        avg_shopee = sum(x["price_current"] for x in shopee_items) / len(shopee_items)
        min_shopee = min(x["price_current"] for x in shopee_items)
        print(f"  • Shopee ({len(shopee_items)} item)        : Rata-rata Rp {avg_shopee:,.2f} | Termurah Rp {min_shopee:,.2f}")

    print(f"  • Harga Termurah Pasar   : Rp {min_price:,.2f} ({items[0].get('marketplace', '').capitalize()} - {items[0]['name'][:40]})")
    print(f"  • Harga Tertinggi Pasar  : Rp {max_price:,.2f}")
    print(f"  • Rata-rata Pasar Total  : Rp {avg_price:,.2f}")
    print(f"  • Produk Terlaris        : {top_sold['name'][:50]}")
    print(f"    -> Penjualan: {top_sold['sold_text']} | Toko: {top_sold['store_name']} ({top_sold['store_city']}) | Platform: {top_sold.get('marketplace', '').capitalize()}")

    # 1. Ekspor ke CSV / Excel (UTF-8 BOM agar langsung rapi di Microsoft Excel)
    csv_path = ROOT_DIR / "hasil_komparasi_harga.csv"
    with open(csv_path, mode="w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow([
            "No", "Platform", "ID Produk", "Nama Produk", "Harga Bersih (Rp)", "Harga Coret", 
            "Diskon (%)", "Harga per Unit (Rp)", "Satuan", "Kuantitas Satuan",
            "Total Terjual", "Label Terjual", "Rating", "Jumlah Ulasan", 
            "Nama Toko", "Kota Toko", "Tipe Toko", "Kategori", "URL Produk"
        ])
        for idx, it in enumerate(items):
            writer.writerow([
                idx + 1,
                it.get("marketplace", "").capitalize(),
                it["id"],
                it["name"],
                it["price_current"],
                it.get("original_price") or "",
                it.get("discount_pct") or 0,
                int(it["unit_price"]),
                it["unit_category"],
                it["unit_quantity"],
                it["units_sold"],
                it["sold_text"],
                it["rating"],
                it.get("review_count", 0),
                it["store_name"],
                it["store_city"],
                it["store_type"],
                it["category_breadcrumb"],
                it["product_url"]
            ])
            
    # 2. Ekspor ke JSON
    json_path = ROOT_DIR / "hasil_scrape_terakhir.json"
    json_path.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
    
    print_separator("FILE HASIL EKSPOR BERHASIL DISIMPAN")
    print(f"  [+] File CSV Excel (Komparasi Pasar Siap Analisis):")
    print(f"      -> {csv_path.name}")
    print(f"  [+] File JSON Lengkap (Untuk Database / API):")
    print(f"      -> {json_path.name}")
    print_separator()

async def main():
    print_separator("APS MULTI-MARKETPLACE SCRAPER (TOKOPEDIA & SHOPEE)")
    print("Sistem ini mendukung 2 jenis analisis:")
    print("  [A] Nama Barang / Kata Kunci  (Contoh: 'Beras Murah', 'Beras 5kg', 'Minyak Bimoli 2L')")
    print("      -> Komparasi harga massal, hitung Rp/satuan, analisis komparasi pasar Tokopedia & Shopee.")
    print("  [B] Link URL Produk           (Contoh: 'https://www.tokopedia.com/...' atau 'https://shopee.co.id/...')")
    print("      -> Ekstraksi lengkap 7 Pilar Intelijen Pasar produk spesifik.")
    print_separator()
    
    tokopedia_adapter = TokopediaAdapter()
    shopee_adapter = ShopeeAdapter()

    if len(sys.argv) > 1:
        user_input = " ".join(sys.argv[1:]).strip()
    else:
        user_input = input("\nMasukkan Nama Produk ATAU Link URL Tokopedia/Shopee\n(Tekan ENTER langsung untuk coba 'Beras Murah'): ").strip()
        if not user_input:
            user_input = DEFAULT_SAMPLE_KEYWORD

    # 1. MODE URL PRODUK SPESIFIK
    if tokopedia_adapter.is_url(user_input) or shopee_adapter.is_url(user_input):
        target_url = user_input
        adapter = shopee_adapter if shopee_adapter.validate_url(target_url) else tokopedia_adapter
        print(f"\n[*] Mode Terdeteksi: URL PRODUK SPESIFIK ({adapter.marketplace_slug.upper()})")
        print(f"    Target URL: {target_url}")
        print(f"[*] Meluncurkan Headless Engine...")
        
        try:
            raw_content = await adapter.fetch(target_url)
            print(f"[+] Konten berhasil diambil ({len(raw_content):,} bytes)")
            print(f"[*] Mengekstrak 7 pilar data intelijen pasar...")
            
            product = adapter.parse(raw_content, target_url)
            format_single_product_output(product)
            
            out_json_path = ROOT_DIR / "hasil_scrape_terakhir.json"
            prod_dict = {
                "product_name": product.product_name,
                "price_current": float(product.price_current),
                "product_url": product.product_url,
                "marketplace": product.marketplace_slug,
                "platform_product_id": product.platform_product_id,
                "platform_shop_id": product.platform_shop_id,
                "brand": product.brand,
                "specifications": product.specifications,
                "stock_status": product.stock_status,
                "min_order": product.min_order_qty,
                "max_order": product.max_order_qty,
                "store_name": product.store_name,
                "store_city": product.store_city,
                "package_weight_gram": product.package_weight_gram,
                "scraped_at": product.scraped_at.isoformat(),
            }
            out_json_path.write_text(json.dumps(prod_dict, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"[+] File JSON hasil lengkap disimpan di: {out_json_path.name}\n")
            
        except Exception as e:
            print(f"\n[!] TERJADI KESALAHAN SAAT SCRAPING: {e}")
            import traceback
            traceback.print_exc()

    # 2. MODE KOMPARASI MASSAL (BULK SEARCH)
    else:
        keyword = user_input
        target_qty = 30
        
        if len(sys.argv) <= 1:
            print("\nPilih Lingkup Platform:")
            print("  [1] Komparasi Multi-Platform (Tokopedia & Shopee)")
            print("  [2] Tokopedia Saja (Bebas Akses / Tanpa Login)")
            print("  [3] Shopee Saja")
            plat_choice = input("Pilihan Anda [Default 1, tekan ENTER]: ").strip()
            
            qty_input = input("Jumlah produk yang ingin dibandingkan [Default 30, tekan ENTER, atau ketik 50 / 100]: ").strip()
            if qty_input.isdigit() and int(qty_input) > 0:
                target_qty = min(100, int(qty_input))
        else:
            plat_choice = "1"

        print(f"\n[*] Mode Terdeteksi: PENCARIAN & KOMPARASI BULK PASAR")
        print(f"    Kata Kunci : \"{keyword}\"")
        print(f"    Target     : Mengambil hingga {target_qty} produk komparasi...")

        combined_items = []

        # A. Ambil dari Tokopedia
        if plat_choice in ["1", "2", ""]:
            print(f"\n[*] [1/2] Menghubungi Tokopedia Search Engine...")
            try:
                tokped_target = target_qty if plat_choice == "2" else max(15, target_qty // 2)
                tokped_items = await tokopedia_adapter.search_bulk(keyword, limit=tokped_target)
                for it in tokped_items:
                    it["marketplace"] = "tokopedia"
                combined_items.extend(tokped_items)
                print(f"    [+] Ditemukan {len(tokped_items)} produk relevan dari Tokopedia.")
            except Exception as e:
                print(f"    [!] Peringatan Tokopedia: {e}")

        # B. Ambil dari Shopee
        if plat_choice in ["1", "3"]:
            print(f"\n[*] [2/2] Menghubungi Shopee Indonesia Engine...")
            try:
                shopee_target = target_qty if plat_choice == "3" else max(15, target_qty // 2)
                shopee_items = await shopee_adapter.search_bulk(keyword, limit=shopee_target)
                for it in shopee_items:
                    it["marketplace"] = "shopee"
                combined_items.extend(shopee_items)
                if shopee_items:
                    print(f"    [+] Ditemukan {len(shopee_items)} produk relevan dari Shopee.")
                else:
                    print("    [i] Info: Live search Shopee saat ini membutuhkan cookie sesi login aktif (Traffic Shield).")
                    print("        Jika ingin mengaktifkan data live Shopee, letakkan cookie akun di 'shopee_cookies.json'.")
            except Exception as e:
                print(f"    [!] Info Shopee: {e}")

        display_and_export_bulk(keyword, combined_items)

if __name__ == "__main__":
    asyncio.run(main())
