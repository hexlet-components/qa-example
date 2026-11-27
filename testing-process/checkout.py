"""Delivery price in rubles for each archived application revision."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Tariff:
    threshold: int
    inclusive: bool

    def delivery(self, subtotal: int) -> int:
        free = (
            subtotal >= self.threshold if self.inclusive else subtotal > self.threshold
        )
        return 0 if free else 250


REVISIONS = {
    "original": Tariff(5000, True),
    "boundary": Tariff(3000, False),
    "fixed": Tariff(3000, True),
}

# CI checks the version selected for release against the current requirement.
CURRENT = "fixed"
