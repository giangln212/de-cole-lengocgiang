"""Tạo báo cáo doanh thu và đối soát bằng thư viện chuẩn Python."""

import argparse
import csv
from collections import Counter
from decimal import InvalidOperation
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from ai_generated_etl import load_orders, load_payments, reconcile

MODULE = Path(__file__).resolve().parent
CITY_NAMES = {"tp hcm": "TP HCM"}


def build_report(data_dir: Path, max_order_year: int) -> str:
    """Tổng hợp doanh thu và thống kê đối soát cho đơn hợp lệ."""
    city_revenue: Counter[str] = Counter()
    with TemporaryDirectory() as temporary:
        work = Path(temporary)
        orders, _ = load_orders(
            data_dir, work / "orders.csv", max_order_year, city_revenue=city_revenue,
        )
        payments, _ = load_payments(data_dir / "payment_events.jsonl", work / "events.csv", orders)
        summary = reconcile(orders, payments, work / "anomalies.csv")

    lines = [
        f"Đơn hàng hợp lệ đã thanh toán: {summary['valid_paid_orders']:,}",
        f"Tổng doanh thu thuần: {summary['net_revenue_vnd']:,} VND",
        "",
        "Top 5 thành phố theo doanh thu thuần",
    ]
    top_cities = sorted(city_revenue.items(), key=lambda item: (-item[1], item[0]))[:5]
    for rank, (city, revenue) in enumerate(top_cities, start=1):
        lines.append(f"{rank}. {CITY_NAMES.get(city, city.title())}: {revenue:,} VND")
    if not top_cities:
        lines.append("Không có dữ liệu thành phố.")

    lines.extend(("", f"Tổng số đơn bất thường: {summary['anomalous_orders']:,}"))
    for category, count in summary["anomaly_counts"].items():
        lines.append(f"- {category}: {count:,}")
    return "\n".join(lines)


def main() -> None:
    start = perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=MODULE.parents[1] / "raw_data")
    parser.add_argument("--report", type=Path, default=MODULE / "ai_report.txt")
    parser.add_argument("--max-order-year", type=int, default=2026)
    args = parser.parse_args()

    try:
        report = build_report(args.data_dir, args.max_order_year)
        with TemporaryDirectory(dir=args.report.parent) as temporary:
            staged = Path(temporary) / args.report.name
            with staged.open("w", encoding="utf-8") as output:
                output.write(report + "\n")
                output.flush()
                runtime = f"Tổng thời gian chạy: {perf_counter() - start:.3f} giây"
                output.write("\n" + runtime + "\n")
            staged.replace(args.report)
    except (OSError, ValueError, csv.Error, InvalidOperation) as error:
        parser.exit(1, f"Lỗi tạo báo cáo: {error}\n")

    print(f"{report}\n\n{runtime}")


if __name__ == "__main__":
    main()
