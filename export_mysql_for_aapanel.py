"""Export live MySQL `scraping_aps` database into an aaPanel-ready SQL file.

Produces `backups/aapanel_scraping_aps_ready.sql` without `CREATE DATABASE` or
`USE` statements so it can be imported directly into any database created in
aaPanel Databases without permission errors.
"""
import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse

import pymysql

from aps.config.settings import settings

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_SQL = BASE_DIR / "backups" / "aapanel_scraping_aps_ready.sql"

TABLE_ORDER = [
    "roles",
    "users",
    "api_keys",
    "marketplaces",
    "watch_items",
    "scrape_jobs",
    "scrape_results",
    "price_history",
    "own_products",
    "product_mappings",
    "research_runs",
    "research_run_items",
    "tracked_competitors",
    "alert_rules",
    "alert_events",
    "daily_schedule_configs",
    "user_sessions",
]

SKIP_DATA_TABLES = {"user_sessions"}


def sql_literal(conn: pymysql.Connection, value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float, Decimal)):
        return str(value)
    if isinstance(value, (datetime, date)):
        return "'" + value.strftime("%Y-%m-%d %H:%M:%S") + "'"
    if isinstance(value, (dict, list)):
        return conn.escape(json.dumps(value, ensure_ascii=False))
    return conn.escape(str(value))


def main() -> None:
    if not settings.database_url.startswith("mysql"):
        raise RuntimeError(f"Expected MySQL DATABASE_URL, got: {settings.database_url}")

    clean_url = settings.database_url.replace("mysql+aiomysql://", "mysql://").replace("mysql+pymysql://", "mysql://")
    parsed = urlparse(clean_url)
    db_name = (parsed.path or "/scraping_aps").lstrip("/") or "scraping_aps"

    conn = pymysql.connect(
        host=parsed.hostname or "127.0.0.1",
        port=parsed.port or 3306,
        user=parsed.username or "root",
        password=parsed.password or "",
        database=db_name,
        charset="utf8mb4",
    )

    OUTPUT_SQL.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "-- APS Intelligence MySQL Export (aaPanel Ready)",
        f"-- Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "SET NAMES utf8mb4;",
        "SET FOREIGN_KEY_CHECKS = 0;",
        "",
    ]

    try:
        with conn.cursor() as cur:
            cur.execute("SHOW TABLES")
            existing_tables = [r[0] for r in cur.fetchall()]
            ordered = [t for t in TABLE_ORDER if t in existing_tables]
            ordered.extend(t for t in existing_tables if t not in ordered)

            for table in ordered:
                cur.execute(f"SHOW CREATE TABLE `{table}`")
                create_sql = cur.fetchone()[1]
                lines.append(f"DROP TABLE IF EXISTS `{table}`;")
                lines.append(create_sql + ";")
                lines.append("")

                if table in SKIP_DATA_TABLES:
                    continue

                cur.execute(f"SELECT * FROM `{table}`")
                rows = cur.fetchall()
                if not rows:
                    continue

                cols = [desc[0] for desc in cur.description]
                col_list = ", ".join(f"`{c}`" for c in cols)

                for i in range(0, len(rows), 50):
                    batch = rows[i : i + 50]
                    val_groups = []
                    for row in batch:
                        vals = ", ".join(sql_literal(conn, v) for v in row)
                        val_groups.append(f"({vals})")
                    lines.append(f"INSERT INTO `{table}` ({col_list}) VALUES")
                    lines.append(",\n".join(val_groups) + ";")
                lines.append("")

        lines.append("SET FOREIGN_KEY_CHECKS = 1;")
        OUTPUT_SQL.write_text("\n".join(lines), encoding="utf-8")
        print(f"[OK] File SQL aaPanel siap di: {OUTPUT_SQL} ({OUTPUT_SQL.stat().st_size} bytes)")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
