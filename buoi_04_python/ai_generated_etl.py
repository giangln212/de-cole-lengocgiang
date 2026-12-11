"""Reconcile GlobalMart orders and payment events using the standard library."""

from __future__ import annotations

import argparse
import csv
import json
import logging
import re
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from operator import itemgetter
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Iterator

MODULE = Path(__file__).resolve().parent
LOGGER = logging.getLogger(__name__)
VN = timezone(timedelta(hours=7))
ORDER_FIELDS = {
    "order_id", "customer_id", "product_id", "quantity", "unit_price",
    "discount_pct", "order_timestamp", "status",
}
MONEY_PATTERN = re.compile(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.0+)?")
STATUS_FLAGS = {"PAID": 1, "CANCELLED": 2}
CITY_ALIASES = {"hcm": "tp hcm", "ho chi minh": "tp hcm", "hanoi": "ha noi"}


@dataclass
class Order:
    """A candidate order version and its position in the source file."""

    line: int
    timestamp: datetime
    row: dict[str, str]


@dataclass
class Payment:
    """Running total of distinct successful events for one order."""

    count: int = 0
    amount: int = 0
    latest: datetime | None = None


def read_csv(path: Path, fields: set[str]) -> Iterator[tuple[int, dict[str, str]]]:
    """Stream rows after validating required column names."""
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, strict=True)
        header = next(reader, [])
        missing = fields.difference(header)
        if missing:
            raise ValueError(f"{path.name}: missing columns {', '.join(sorted(missing))}")
        if len(header) != len(set(header)):
            raise ValueError(f"{path.name}: duplicate column names")
        names = tuple(name for name in header if name in fields)
        select = itemgetter(*(header.index(name) for name in names))
        width = len(header)
        for values in reader:
            if not values:
                continue
            if len(values) > width:
                raise ValueError(f"{path.name}:{reader.line_num}: extra columns")
            if len(values) < width:
                values.extend([""] * (width - len(values)))
            selected = select(values)
            yield reader.line_num, dict(zip(names, (selected,) if len(names) == 1 else selected))


def parse_time(value: str, *, keep_offset: bool = True) -> datetime:
    """Parse ISO 8601 into UTC+7, keeping the offset for exported timestamps."""
    value = value.strip()
    if len(value) <= 10:
        raise ValueError("missing time")
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    timestamp = datetime.fromisoformat(value)
    if timestamp.tzinfo is not None:
        timestamp = timestamp.astimezone(VN)
    if keep_offset:
        return timestamp if timestamp.tzinfo is not None else timestamp.replace(tzinfo=VN)
    return timestamp if timestamp.tzinfo is None else timestamp.replace(tzinfo=None)


@lru_cache(maxsize=4096)
def parse_vnd(value: str) -> int:
    """Read a nonnegative whole VND amount with optional commas and VND suffix."""
    value = value.strip().upper()
    if value.isascii() and value.isdecimal():
        return int(value)
    if value.endswith("VND"):
        value = value[:-3].strip()
    if not MONEY_PATTERN.fullmatch(value):
        raise ValueError("invalid VND amount")
    return int(value.replace(",", "").split(".", 1)[0])


def validate(
    order: Order, customers: set[str], products: set[str],
    blacklist: set[str], max_year: int,
) -> tuple[int, list[str]]:
    """Check the retained order and calculate its net VND amount."""
    row = order.row
    customer_id = row["customer_id"].strip()
    reasons = []
    if customer_id in blacklist:
        reasons.append("blacklisted_customer")
    if customer_id not in customers:
        reasons.append("unknown_customer")
    if row["product_id"].strip() not in products:
        reasons.append("unknown_product")
    if order.timestamp.year > max_year:
        reasons.append("order_timestamp_after_cutoff")
    try:
        quantity = int(row["quantity"])
        if quantity <= 0:
            raise ValueError
    except ValueError:
        reasons.append("invalid_quantity")
    try:
        discount = Decimal(row["discount_pct"])
        if not discount.is_finite() or not 0 <= discount <= 1:
            raise ValueError
    except (InvalidOperation, ValueError):
        reasons.append("invalid_discount_pct")
    try:
        price = parse_vnd(row["unit_price"])
    except ValueError:
        reasons.append("invalid_unit_price")
    if reasons:
        return 0, reasons
    return round(quantity * price * (1 - discount)), []


def load_orders(
    data: Path, quarantine: Path, max_year: int, *,
    city_revenue: Counter[str] | None = None,
) -> tuple[dict[str, tuple[str, int]], Counter]:
    """Select the latest order per ID and quarantine invalid rows."""
    customer_fields = {"customer_id"}
    if city_revenue is not None:
        customer_fields.add("city")
    customer_cities = {}
    for _, row in read_csv(data / "customers.csv", customer_fields):
        customer_id = row["customer_id"].strip()
        if customer_id:
            city = " ".join(row.get("city", "").casefold().split())
            customer_cities[customer_id] = CITY_ALIASES.get(city, city)
    customers = set(customer_cities)
    products = {
        row["product_id"].strip()
        for _, row in read_csv(data / "products.csv", {"product_id"})
        if row["product_id"].strip()
    }
    with (data / "blacklist_customers.txt").open(encoding="utf-8-sig") as source:
        blacklist = {line.strip() for line in source if line.strip()}

    raw_statuses: dict[str, int] = {}
    earliest_paid: dict[str, tuple[datetime, int]] = {}
    latest: dict[str, Order] = {}
    valid = {}
    counts = Counter(order_rows_read=0, duplicate_order_rows=0, deduplicated_order_rows=0,
                     quarantined_order_rows=0, blacklisted_orders=0)
    with quarantine.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(("source_line", "order_id", "reasons"))
        for line, row in read_csv(data / "orders_raw.csv", ORDER_FIELDS):
            counts["order_rows_read"] += 1
            order_id = row["order_id"].strip()
            status = row["status"] = row["status"].strip().upper()
            if order_id:
                previous_flags = raw_statuses.get(order_id)
                status_flag = STATUS_FLAGS.get(status, 0)
                if previous_flags is not None:
                    counts["duplicate_order_rows"] += 1
                    status_flag |= previous_flags
                raw_statuses[order_id] = status_flag
            try:
                if not order_id:
                    raise ValueError("missing_order_id")
                try:
                    timestamp = parse_time(row["order_timestamp"], keep_offset=False)
                except (ValueError, OverflowError):
                    raise ValueError("invalid_order_timestamp") from None
            except ValueError as error:
                writer.writerow((line, order_id, str(error)))
                counts["quarantined_order_rows"] += 1
                continue
            previous = latest.get(order_id)
            if previous is not None:
                counts["deduplicated_order_rows"] += 1
                if previous.row["status"] == "PAID":
                    earliest_paid.setdefault(order_id, (previous.timestamp, previous.line))
                if status == "PAID":
                    paid_position = (timestamp, line)
                    earliest_paid[order_id] = min(paid_position, earliest_paid.get(order_id, paid_position))
                if timestamp < previous.timestamp:
                    continue
            latest[order_id] = Order(line, timestamp, row)
        for order_id, order in latest.items():
            net, reasons = validate(order, customers, products, blacklist, max_year)
            if reasons:
                writer.writerow((order.line, order_id, "|".join(reasons)))
                counts["quarantined_order_rows"] += 1
                counts["blacklisted_orders"] += "blacklisted_customer" in reasons
            else:
                valid[order_id] = (order.row["status"], net)
                if city_revenue is not None and order.row["status"] == "PAID":
                    city = customer_cities[order.row["customer_id"].strip()]
                    if city:
                        city_revenue[city] += net
    counts["unique_order_ids"] = len(raw_statuses)
    counts["orders_with_rankable_timestamp"] = len(latest)
    counts["orders_with_paid_and_cancelled_statuses"] = list(raw_statuses.values()).count(3)
    counts["orders_paid_then_final_cancelled"] = sum(
        latest[order_id].row["status"] == "CANCELLED"
        and paid_position < (latest[order_id].timestamp, latest[order_id].line)
        for order_id, paid_position in earliest_paid.items()
    )
    return valid, counts


def load_payments(
    path: Path, quarantine: Path, orders: dict[str, tuple[str, int]],
) -> tuple[dict[str, Payment], Counter]:
    """Sum distinct successful events and record malformed or conflicting rows."""
    totals: dict[str, Payment] = {}
    seen = {}
    payment_order_ids: set[str] = set()
    decoder = json.JSONDecoder(parse_float=Decimal)
    counts = Counter(quarantined_payment_events=0, duplicate_payment_events=0,
                     paid_at_z_events=0, first_payment_per_order_paid_at_z=0)
    with path.open(encoding="utf-8-sig") as source, quarantine.open(
        "w", encoding="utf-8", newline=""
    ) as output:
        writer = csv.writer(output)
        writer.writerow(("source_line", "order_id", "event_id", "reason"))
        for line, raw in enumerate(source, 1):
            if not raw.strip():
                continue
            order_id = event_id = ""
            try:
                event = decoder.decode(raw.strip())
                if not isinstance(event, dict):
                    raise ValueError("expected_json_object")
                for key in ("order_id", "event_id", "payment_status", "paid_at"):
                    if not isinstance(event.get(key), str) or not event[key].strip():
                        raise ValueError(f"invalid_{key}")
                order_id = event["order_id"].strip()
                event_id = event["event_id"].strip()
                status = event["payment_status"].strip().upper()
                try:
                    source_paid_at = event["paid_at"].strip()
                    paid_at = parse_time(source_paid_at)
                except (ValueError, OverflowError):
                    raise ValueError("invalid_paid_at") from None
                amount = None
                if status == "SUCCESS":
                    value = event.get("paid_amount")
                    if type(value) is int and value >= 0:
                        amount = value
                    else:
                        if isinstance(value, Decimal) and value.is_finite() and value == value.to_integral_value():
                            value = int(value)
                        try:
                            amount = parse_vnd(str(value))
                        except ValueError:
                            raise ValueError("invalid_paid_amount") from None
                signature = (order_id, status, paid_at, amount, event.get("gateway"))
                if event_id in seen:
                    if seen[event_id] != signature:
                        raise ValueError("conflicting_event_id")
                    counts["duplicate_payment_events"] += 1
                    continue
                seen[event_id] = signature
                if source_paid_at.endswith("Z"):
                    counts["paid_at_z_events"] += 1
                    counts["first_payment_per_order_paid_at_z"] += order_id not in payment_order_ids
                payment_order_ids.add(order_id)
                if amount is not None and order_id in orders:
                    payment = totals.get(order_id)
                    if payment is None:
                        payment = totals[order_id] = Payment()
                    payment.count += 1
                    payment.amount += amount
                    if payment.latest is None or paid_at > payment.latest:
                        payment.latest = paid_at
            except ValueError as error:
                reason = "invalid_json" if isinstance(error, json.JSONDecodeError) else str(error)
                writer.writerow((line, order_id, event_id, reason))
                counts["quarantined_payment_events"] += 1
    return totals, counts


def reconcile(
    orders: dict[str, tuple[str, int]], payments: dict[str, Payment], path: Path,
) -> dict:
    """Write one anomaly row per order and category, plus return summary totals."""
    counts = Counter({"Missing Payment": 0, "Double Charge": 0, "Amount Mismatch": 0})
    paid_orders = revenue = paid_total = anomalous_orders = 0
    no_payment = Payment()
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow((
            "order_id", "status", "anomaly", "net_amount_vnd", "paid_amount_vnd",
            "difference_vnd", "success_count", "latest_paid_at_vn",
        ))
        for order_id, (status, net) in orders.items():
            payment = payments.get(order_id, no_payment)
            issues = []
            if status == "PAID":
                paid_orders += 1
                revenue += net
                paid_total += payment.amount
                if payment.count == 0:
                    issues.append("Missing Payment")
                elif payment.amount != net:
                    issues.append("Amount Mismatch")
            if payment.count >= 2:
                issues.append("Double Charge")
            anomalous_orders += bool(issues)
            for issue in issues:
                counts[issue] += 1
                writer.writerow((
                    order_id, status, issue, net, payment.amount, payment.amount - net,
                    payment.count, payment.latest.isoformat() if payment.latest else "",
                ))
    return {
        "valid_orders": len(orders),
        "valid_paid_orders": paid_orders,
        "net_revenue_vnd": revenue,
        "success_payment_total_for_paid_orders_vnd": paid_total,
        "anomalous_orders": anomalous_orders,
        "anomaly_counts": dict(counts),
    }


def run(data: Path, output: Path, max_year: int) -> dict:
    """Stage all reports and publish them after the inputs have been processed."""
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as temporary:
        staging = Path(temporary)
        orders, order_counts = load_orders(data, staging / "quarantined_orders.csv", max_year)
        payments, payment_counts = load_payments(
            data / "payment_events.jsonl", staging / "corrupted_payment_events.csv", orders,
        )
        summary = {
            **order_counts,
            **reconcile(orders, payments, staging / "anomalous_orders.csv"),
            **payment_counts,
        }
        (staging / "summary_report.json").write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8",
        )
        for report in sorted(staging.iterdir()):
            report.replace(output / report.name)
    return summary


def main() -> None:
    """Run reconciliation from the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=MODULE.parent / "raw_data")
    parser.add_argument("--output-dir", type=Path, default=MODULE / "output")
    parser.add_argument("--max-order-year", type=int, default=2026)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        summary = run(args.data_dir, args.output_dir, args.max_order_year)
    except (OSError, ValueError, csv.Error, InvalidOperation) as error:
        LOGGER.error("Reconciliation failed: %s", error)
        raise SystemExit(1) from error
    if summary["quarantined_order_rows"] or summary["quarantined_payment_events"]:
        LOGGER.warning(
            "Quarantined %d order rows and %d payment events",
            summary["quarantined_order_rows"], summary["quarantined_payment_events"],
        )
    LOGGER.info("Processed %d order rows and found %d anomalous orders",
                summary["order_rows_read"], summary["anomalous_orders"])
    sys.stdout.write(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
