"""CLI: python -m order_validator orders.json

Input is a JSON list of orders (or a single order object).
Exit code 0 when every order is valid, 1 when any issue is found.
"""

from __future__ import annotations

import json
import sys

from .validator import validate_orders


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("Usage: python -m order_validator <orders.json>", file=sys.stderr)
        return 2
    with open(argv[0], encoding="utf-8") as handle:
        data = json.load(handle)
    orders = data if isinstance(data, list) else [data]
    results = validate_orders(orders)
    invalid = 0
    for result in results:
        if result.is_valid:
            print(f"OK    {result.order_id}")
        else:
            invalid += 1
            print(f"FAIL  {result.order_id}")
            for issue in result.issues:
                print(f"      {issue.field}: [{issue.code}] {issue.message}")
    print(f"\n{len(results) - invalid}/{len(results)} orders valid.")
    return 1 if invalid else 0


if __name__ == "__main__":
    raise SystemExit(main())
