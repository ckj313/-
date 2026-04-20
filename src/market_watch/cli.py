from __future__ import annotations

import argparse
import json

from .binance_client import BinancePublicClient
from .config import load_config
from .kol_sources import KOLSourceManager
from .scheduler import RefreshScheduler
from .server import create_server
from .service import DashboardService


def build_service():
    config = load_config()
    client = BinancePublicClient(config.binance_base_url)
    kol = KOLSourceManager(config.sample_signal_file, config.runtime_signal_file, config.source_config_file)
    service = DashboardService(config, client, kol)
    return config, service


def run(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(description="Crypto sentiment dashboard")
    sub = parser.add_subparsers(dest="command", required=False)
    sub.add_parser("serve", help="Run API + dashboard server")
    sub.add_parser("refresh", help="Refresh cached dashboard data")
    sub.add_parser("print-dashboard", help="Print cached or refreshed dashboard JSON")
    args = parser.parse_args(argv)

    config, service = build_service()
    command = args.command or "serve"

    if command == "refresh":
        print(json.dumps(service.refresh(), ensure_ascii=False, indent=2))
        return
    if command == "print-dashboard":
        print(json.dumps(service.get_dashboard(force_refresh=True), ensure_ascii=False, indent=2))
        return

    scheduler = RefreshScheduler(service, config.refresh_interval_sec)
    scheduler.start()
    server = create_server(service, config.host, config.port, config.web_dir)
    print(f"Server running at http://{config.host}:{config.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        scheduler.stop()
        server.server_close()


if __name__ == "__main__":
    run()
