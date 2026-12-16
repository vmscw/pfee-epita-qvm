from typing import Any

type Record = dict[str, Any]
type BenchmarkDatabase = list[Record]

runtime_results: BenchmarkDatabase = []
circuits_results: BenchmarkDatabase = []
counts_per_circuits: dict[str, dict[str, int]] = {}

__all__ = [
    "BenchmarkDatabase",
    "Record",
    "circuits_results",
    "counts_per_circuits",
    "runtime_results",
]
