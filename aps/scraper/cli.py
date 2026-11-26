"""CLI interface for APS Scraper Core (FR-SCR-001)."""
import argparse
import asyncio
import sys
from pathlib import Path

# Add root folder to sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from aps.database.connection import init_db
from aps.scraper.core.engine import ScraperEngine


async def run_cli():
    parser = argparse.ArgumentParser(description="APS Scraper Core CLI (FR-SCR-001)")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Subcommand: run
    run_parser = subparsers.add_parser("run", help="Run scraping job for a watch item")
    run_parser.add_argument("--watch-item-id", required=True, help="UUID of the WatchItem to scrape")
    run_parser.add_argument("--trigger-type", default="MANUAL_CLI", help="Trigger type label")

    args = parser.parse_args()

    if args.command == "run":
        await init_db()
        engine = ScraperEngine()
        print(f"[*] Executing scrape job for WatchItem ID: {args.watch_item_id}")
        success, result, err = await engine.execute_job(
            watch_item_id=args.watch_item_id, trigger_type=args.trigger_type
        )
        if success and result:
            print(f"[+] Scraping SUCCESS: {result.product_name}")
            print(f"    Price: Rp {result.price_current:,.2f}")
            print(f"    Anomaly: {result.is_anomalous} (Reason: {result.anomaly_reason or 'None'})")
        else:
            print(f"[!] Scraping FAILED: {err}")
            sys.exit(1)


if __name__ == "__main__":
    asyncio.run(run_cli())
