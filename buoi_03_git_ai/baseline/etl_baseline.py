"""Reconcile sales and payment events using only the Python standard library."""

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

ORDER_FIELDS = (
    "order_id", "customer_id", "product_id", "quantity", "unit_price",
    "discount_pct", "order_timestamp", "status",
)
ORDER_STATUSES = {"PAID", "PENDING", "CANCELLED", "REFUNDED"}
ZERO = Decimal("0")


def csv_rows(path, required_fields):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        missing = set(required_fields) - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{path}: missing columns {', '.join(sorted(missing))}")
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{path}:{reader.line_num}: incorrect number of columns")
            yield {key: value.strip() for key, value in row.items()}


def money(value):
    if not isinstance(value, (str, int, Decimal)) or isinstance(value, bool):
        raise ValueError("invalid amount")
    value = str(value).strip().removesuffix("VND").strip()
    if not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?", value):
        raise ValueError("invalid amount")
    return Decimal(value.replace(",", ""))


def order_amount(row, timestamp, customers, products):
    if timestamp is None:
        raise ValueError("invalid_order_timestamp")
    if row["customer_id"] not in customers:
        raise ValueError("unknown_customer")
    if row["product_id"] not in products:
        raise ValueError("unknown_product")
    if row["status"] not in ORDER_STATUSES:
        raise ValueError("invalid_order_status")
    try:
        quantity = int(row["quantity"])
        price = money(row["unit_price"])
        discount = Decimal(row["discount_pct"])
    except (ValueError, InvalidOperation) as exc:
        raise ValueError("invalid_quantity_price_or_discount") from exc
    if quantity <= 0:
        raise ValueError("invalid_quantity")
    if not discount.is_finite() or not ZERO <= discount <= 1:
        raise ValueError("invalid_discount_pct")
    return quantity * price * (1 - discount)


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.writer(target)
        writer.writerow(fields)
        writer.writerows(rows)


def reconcile(data_dir, output_dir):
    customers = {r["customer_id"] for r in csv_rows(data_dir / "customers.csv", ["customer_id"])}
    products = {r["product_id"] for r in csv_rows(data_dir / "products.csv", ["product_id"])}
    blacklist = set((data_dir / "blacklist_customers.txt").read_text(encoding="utf-8-sig").split())
    latest = {}
    quarantined = []
    counts = Counter()
    for row in csv_rows(data_dir / "orders_raw.csv", ORDER_FIELDS):
        counts["input_order_rows"] += 1
        order_id = row["order_id"]
        if not order_id:
            quarantined.append([row[field] for field in ORDER_FIELDS] + ["missing_order_id"])
            continue
        try:
            timestamp = datetime.strptime(row["order_timestamp"], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            timestamp = None
        previous = latest.get(order_id)
        if previous:
            counts["duplicate_order_rows"] += 1
        # Prefer the newest parseable timestamp and break ties by file order.
        if previous is None or (timestamp or datetime.min) >= (previous[0] or datetime.min):
            latest[order_id] = (timestamp, row)

    valid = {}
    excluded = set()
    for order_id, (timestamp, row) in latest.items():
        if row["customer_id"] in blacklist:
            excluded.add(order_id)
            continue
        try:
            amount = order_amount(row, timestamp, customers, products)
        except ValueError as exc:
            quarantined.append([row[field] for field in ORDER_FIELDS] + [str(exc)])
            continue
        valid[order_id] = (row, amount)

    payments = defaultdict(list)
    seen = {}
    corrupted = []
    with (data_dir / "payment_events.jsonl").open(encoding="utf-8-sig") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line, parse_float=Decimal)
                if not isinstance(event, dict):
                    raise ValueError("expected a JSON object")
                event_id, order_id, status = (
                    event.get(field) for field in ("event_id", "order_id", "payment_status")
                )
                if not all(isinstance(value, str) and value.strip()
                           for value in (event_id, order_id, status)):
                    raise ValueError("missing event_id, order_id or payment_status")
                event_id, order_id, status = event_id.strip(), order_id.strip(), status.strip().upper()
                amount = money(event.get("paid_amount")) if status == "SUCCESS" else None
                signature = (order_id, status, amount)
                if event_id in seen:
                    if seen[event_id] != signature:
                        raise ValueError(f"conflicting event_id {event_id}")
                    counts["duplicate_payment_events"] += 1
                    continue
                seen[event_id] = signature
                if status == "SUCCESS" and order_id not in excluded:
                    payments[order_id].append((event_id, amount))
            except (ValueError, InvalidOperation) as exc:
                corrupted.append((line_number, str(exc)))

    anomalies = []
    net_revenue = ZERO
    for order_id in sorted(valid.keys() | payments.keys()):
        row, expected = valid.get(order_id, ({}, None))
        status = row.get("status", "")
        events = payments.get(order_id, [])
        paid = sum((amount for _, amount in events), ZERO)
        reasons = []
        if status == "PAID":
            counts["paid_orders"] += 1
            net_revenue += expected
            if not events:
                reasons.append("missing_successful_payment")
            elif paid != expected:
                reasons.append("payment_amount_mismatch")
        elif events:
            if order_id not in latest:
                reasons.append("payment_without_order")
            elif not row:
                reasons.append("payment_for_quarantined_order")
            else:
                reasons.append("successful_payment_for_non_paid_order")
        if len(events) > 1:
            reasons.append("multiple_successful_payments")
        if reasons:
            anomalies.append((
                order_id, row.get("customer_id", ""), status, expected, paid,
                len(events), "|".join(event_id for event_id, _ in events), "|".join(reasons),
            ))

    summary = {
        "currency": "VND",
        "net_revenue": format(net_revenue, "f"),
        "input_order_rows": counts["input_order_rows"],
        "duplicate_order_rows": counts["duplicate_order_rows"],
        "blacklisted_orders": len(excluded),
        "valid_orders": len(valid),
        "paid_orders": counts["paid_orders"],
        "anomalous_orders": len(anomalies),
        "quarantined_orders": len(quarantined),
        "duplicate_payment_events": counts["duplicate_payment_events"],
        "corrupted_payment_events": len(corrupted),
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(output_dir / "anomalous_orders.csv", (
        "order_id", "customer_id", "order_status", "order_net_amount", "successful_payment_amount",
        "successful_payment_count", "event_ids", "reasons",
    ), anomalies)
    write_csv(output_dir / "quarantined_orders.csv", (*ORDER_FIELDS, "reason"), quarantined)
    write_csv(output_dir / "corrupted_payment_events.csv", ("line_number", "reason"), corrupted)
    report = json.dumps(summary, ensure_ascii=False, indent=2)
    (output_dir / "summary_report.json").write_text(report + "\n", encoding="utf-8")
    return report


def main():
    module = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=module.parent / "raw_data")
    parser.add_argument("--output-dir", type=Path, default=module / "output")
    args = parser.parse_args()
    try:
        print(reconcile(args.data_dir, args.output_dir))
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
