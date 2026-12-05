from collections import Counter
from collections.abc import Sequence
import warnings

from qiskit import QuantumCircuit
from qiskit.providers import JobV1

from benchmark.preparation.cases import Case
from benchmark.preparation.backend import Backend
from benchmark.utils import qasm2_to_qiskit


class SequentialJob:
    """Implementation of a job generated from a sequential "scheduler"."""

    def __init__(self, job: JobV1, case: Case):
        self._job: JobV1 = job
        self.name: str = case.name
        self.circuit: QuantumCircuit = case.circuit
        self.qvm: list[int] = list(range(self.circuit.num_qubits))

    def composite_id(self) -> str:
        return self._job.job_id()

    def result(self) -> Counter:
        result = self._job.result()
        return result.get_counts()

    def duration(self) -> float:
        result = self._job.result()

        duration_s = result.metadata.get("time_taken_execute", 0.0)

        if duration_s == 0.0:
            warnings.warn(
                f"duration for job of circuit {self.name} is zero. it might be "
                "unavailable"
            )

        return duration_s * 1000


class Sequential:
    """Fake scheduler. Runs all circuits separately.

    Typically used to retrieve the performance of each benchmark case when run
    alone on the QPU.

    Args:
        backend (Backend): a quantum backend to use to process the circuits
    """

    def __init__(self, backend: Backend):
        self.name = "sequential"
        self.backend: Backend = backend

    def run(self, case: Case) -> SequentialJob | None:
        if (job := self.backend.run(case.source)) is None:
            return None

        return SequentialJob(job, case)


__all__ = ["Sequential", "SequentialJob"]
