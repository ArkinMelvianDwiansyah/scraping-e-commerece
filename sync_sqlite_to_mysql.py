"""Sync historical data from aps_local.db to MySQL scraping_aps."""
import sqlite3
import pymysql

def sync():
    import os
    db_path = "aps_local.db" if os.path.exists("aps_local.db") else "SCRAPING-APS/aps_local.db"
    sqlite_conn = sqlite3.connect(db_path)
    sqlite_conn.row_factory = sqlite3.Row
    sqlite_cur = sqlite_conn.cursor()

    mysql_conn = pymysql.connect(
        host="127.0.0.1",
        port=3306,
        user="root",
        password="",
        database="scraping_aps",
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor
    )
    mysql_cur = mysql_conn.cursor()

    # 1. Fetch user ID and marketplace ID from MySQL
    mysql_cur.execute("SELECT id FROM users LIMIT 1")
    user_id = mysql_cur.fetchone()["id"]

    mysql_cur.execute("SELECT id, slug FROM marketplaces")
    mp_map = {r["slug"]: r["id"] for r in mysql_cur.fetchall()}
    tokopedia_id = mp_map.get("tokopedia")

    # 2. Get watch_item from MySQL
    mysql_cur.execute("SELECT id FROM watch_items LIMIT 1")
    watch_id = mysql_cur.fetchone()["id"]

    # 3. Create dummy scrape_job for the synced results
    job_id = "job-sync-001"
    mysql_cur.execute(
        """INSERT IGNORE INTO scrape_jobs (id, watch_item_id, idempotency_key, trigger_type, status)
           VALUES (%s, %s, %s, 'MANUAL_WEB', 'SUCCESS')""",
        (job_id, watch_id, "sync_initial_seed")
    )

    # 4. Fetch scrape_results from SQLite
    try:
        sqlite_cur.execute("SELECT * FROM scrape_results ORDER BY scraped_at DESC")
        results = sqlite_cur.fetchall()
        print(f"Found {len(results)} records in SQLite scrape_results.")

        inserted = 0
        for r in results:
            r_dict = dict(r)
            res_id = r_dict.get("id")
            prod_name = r_dict.get("product_name", "Produk")
            price = r_dict.get("price_current", 0)
            unit_price = r_dict.get("price_per_unit", price)
            unit_cat = r_dict.get("unit_category", "PCS")
            store_name = r_dict.get("store_name", "-")
            store_city = r_dict.get("store_city", "-")
            rating = r_dict.get("rating", 0.0)
            units_sold = r_dict.get("units_sold", 0)
            prod_url = r_dict.get("product_url", "https://tokopedia.com")
            scraped_at = r_dict.get("scraped_at")

            mysql_cur.execute(
                """INSERT IGNORE INTO scrape_results 
                   (id, job_id, watch_item_id, marketplace_id, product_name, price_current, 
                    price_per_unit, unit_category, store_name, store_city, rating, units_sold, product_url, scraped_at)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (res_id, job_id, watch_id, tokopedia_id, prod_name, price, unit_price, unit_cat, store_name, store_city, rating, units_sold, prod_url, scraped_at)
            )
            inserted += 1

        mysql_conn.commit()
        print(f"Successfully synced {inserted} records to MySQL scraping_aps.scrape_results!")

    except Exception as e:
        print(f"Error copying results: {e}")

    # 5. Populate initial tracked_competitors from unique stores
    try:
        mysql_cur.execute(
            """INSERT IGNORE INTO tracked_competitors (id, user_id, store_name, store_city, marketplace_slug, store_tier, is_starred)
               SELECT UUID(), %s, store_name, store_city, 'tokopedia', 'Power Merchant', 1 
               FROM scrape_results 
               WHERE store_name IS NOT NULL AND store_name != '' AND store_name != '-'
               GROUP BY store_name, store_city LIMIT 5""",
            (user_id,)
        )
        mysql_conn.commit()
        print("Populated initial tracked competitors in MySQL.")
    except Exception as e:
        print(f"Error populating competitors: {e}")

    sqlite_conn.close()
    mysql_conn.close()

if __name__ == "__main__":
    sync()
