"""Compare the original and corrected checks with the same response delay."""

from __future__ import annotations

import argparse

from checkout import REVISIONS


def observe(policy: str, delay: int) -> tuple[int, int | str]:
    read = 2 if policy == "fixed-delay" else min(delay, 4)
    actual = REVISIONS["fixed"].delivery(3000) if read >= delay else "pending"
    return read, actual


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("delay", type=int, help="response delay in virtual seconds")
    args = parser.parse_args()
    if args.delay < 0:
        parser.error("delay must be non-negative")
    for policy in ("fixed-delay", "wait-ready"):
        read, actual = observe(policy, args.delay)
        status = "PASS" if actual == 0 else "FAIL"
        print(f"policy={policy} read_s={read} actual={actual} status={status}")


if __name__ == "__main__":
    main()
