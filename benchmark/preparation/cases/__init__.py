from collections.abc import Generator
from pathlib import Path

from qiskit import QuantumCircuit


class Case:
    def __init__(
        self, name: str, path: Path, source: str, circuit: QuantumCircuit | None = None
    ):
        self.name: str = name
        self.path: Path = path
        self.source: str = source
        self.circuit: QuantumCircuit | None = circuit


from benchmark.preparation.cases.qasmbench import (
    qasmbench_medium,
    qasmbench_small,
)


def get_cases() -> Generator[Case, None, None]:
    """Return the benchmark cases.

    Returns:
        Generator[Case, None, None]: a lazy loader of benchmark cases
    """
    yield from qasmbench_small()
    yield from qasmbench_medium()


__all__ = ["get_cases"]
