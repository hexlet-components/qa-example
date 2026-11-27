"""Run checkout acceptance checks and replay the team's training scenarios."""

from __future__ import annotations

import argparse
import csv
import heapq
import os
from pathlib import Path
from typing import Iterable, Sequence

from checkout import CURRENT, REVISIONS

REPORTS = Path(__file__).resolve().parent / "reports"
INPUTS = ((2999, 250), (3000, 0), (3001, 0))


def check(revision: str, cases: Iterable[tuple[int, int]]) -> tuple[list[str], bool]:
    lines = [f"revision={revision} dataset=retail currency=RUB"]
    passed = True
    for subtotal, expected in cases:
        actual = REVISIONS[revision].delivery(subtotal)
        status = "PASS" if actual == expected else "FAIL"
        passed &= actual == expected
        lines.append(
            f"subtotal={subtotal} expected={expected} actual={actual} status={status}"
        )
    return lines, passed


def write_lines(name: str, lines: Iterable[str]) -> None:
    (REPORTS / name).write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_table(name: str, fields: str, rows: Iterable[Sequence[object]]) -> None:
    with (REPORTS / name).open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(fields.split())
        writer.writerows(rows)


def parallel(mode: str) -> list[tuple[object, ...]]:
    # Two virtual workers share a cart store and a monotonic clock in seconds.
    events = []
    for worker, subtotal in enumerate((2999, 3000)):
        start = worker * 4 if mode == "serial" else 0
        cart = f"cart-{worker}" if mode == "isolated" else "cart"
        for offset, action in ((0, "save"), (4, "check")):
            heapq.heappush(events, (start + offset, worker, action, cart, subtotal))
    carts = {}
    rows = []
    while events:
        second, worker, action, cart, subtotal = heapq.heappop(events)
        if action == "save":
            carts[cart] = subtotal
            status = "SAVED"
        else:
            status = "PASS" if carts[cart] == subtotal else "FAIL"
        rows.append((mode, second, worker, action, cart, subtotal, carts[cart], status))
    return rows


def replay() -> None:
    REPORTS.mkdir(exist_ok=True)
    for revision in ("boundary", "fixed"):
        lines, _ = check(revision, INPUTS)
        write_lines(f"{revision}.log", lines)
    fee = REVISIONS["boundary"].delivery(3000)
    write_lines(
        "boundary.html",
        [
            '<!doctype html><html lang="ru"><meta charset="utf-8"><title>Заказ</title>',
            '<main style="margin:3rem;font:24px system-ui"><h1>Оформление заказа</h1>',
            f"<p>Товары: 3000 ₽</p><p>Доставка: {fee} ₽</p><hr>"
            f"<p>Итого: {3000 + fee} ₽</p></main></html>",
        ],
    )
    rows = []
    for policy in ("fixed-delay", "wait-ready"):
        for attempt, delay in enumerate((1, 3, 1, 3), 1):
            read = 2 if policy == "fixed-delay" else min(delay, 4)
            actual = REVISIONS["fixed"].delivery(3000) if read >= delay else "pending"
            rows.append(
                (
                    policy,
                    attempt,
                    "fixed",
                    "clean",
                    delay,
                    read,
                    actual,
                    "PASS" if actual == 0 else "FAIL",
                )
            )
    write_table(
        "retries.csv",
        "policy attempt revision cart response_s read_s actual status",
        rows,
    )
    write_table(
        "parallel.csv",
        "mode second worker action cart expected_subtotal stored_subtotal status",
        [row for mode in ("serial", "shared", "isolated") for row in parallel(mode)],
    )
    rows = []
    for time, event, revision in (
        ("10:00", "check", "boundary"),
        ("10:05", "deploy", "fixed"),
        ("10:08", "check", "fixed"),
    ):
        result = REVISIONS[revision].delivery(3000) if event == "check" else ""
        rows.append((time, event, "qa-1", revision, "retail", result))
    write_table("stand.csv", "time event stand revision dataset delivery", rows)
    lines, _ = check(
        "boundary",
        [(amount, 250 if amount < 3000 else 0) for amount in range(2900, 3101)],
    )
    write_lines("night.log", lines)
    write_history()


def write_history() -> None:
    # Comparable scripted observations on a virtual clock, in minutes.
    rows = []
    for period, waits in (("before", (8, 9, 7, 8)), ("after", (4, 5, 3, 4))):
        for run, wait in enumerate(waits, 1):
            start = run * 60
            rows.append(
                (
                    period,
                    run,
                    "fixed",
                    "retail",
                    start,
                    start + wait,
                    int(run % 2 == 0),
                    6 if run % 2 == 0 else 0,
                )
            )
    write_table(
        "history.csv",
        "period run revision dataset submitted_min result_min "
        "retries investigation_min",
        rows,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("check", "night", "replay"))
    parser.add_argument("--revision", choices=REVISIONS, default=CURRENT)
    args = parser.parse_args()
    if args.action == "replay":
        replay()
        return 0
    cases = (
        INPUTS
        if args.action == "check"
        else [(n, 250 if n < 3000 else 0) for n in range(2900, 3101)]
    )
    lines, passed = check(args.revision, cases)
    print("commit=" + os.environ.get("GITHUB_SHA", "local"))
    print("\n".join(lines))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
