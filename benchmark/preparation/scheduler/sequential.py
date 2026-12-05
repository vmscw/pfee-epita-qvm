from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from typing import TypeVar
import warnings

from iqm.qiskit_iqm import IQMJob
from iqm.station_control.interface.models.jobs import TimelineEntry
from qiskit import QuantumCircuit
from qiskit.providers import JobV1

from benchmark.preparation.cases import Case
from benchmark.preparation.backend import Backend
from benchmark.utils import qasm2_to_qiskit


T = TypeVar("T")


def _extract(iterable: Iterable[T], where: Callable[[T], bool]) -> T | None:
    """Return the first element from a iterable object that matches a predicate.

    Return None if the iterable is empty or no element in the iterable matches
    the predicate.

    Args:
        iterable (Iterable[T]): an iterable
        where (Callable[T]): a predicate the returned element should validate

    Returns:
        T | None: The first element matching the predicate if it exists. None
                  otherwise.
    """
    query = filter(where, iter(iterable))
    return next(query, None)


def _extract_iqm_job_duration(job: IQMJob) -> float:
    """Extract the job execution duration from an IQM job.

    Returns a duration of 0.0 if the timeline events of the job matching the
    execution start or end could not be found.

    Args:
        job (IQMJob): a job instance, specifically from the IQM runtime

    Returns:
        float: Its execution duration in milliseconds.
    """
    result = job.result()
    metadata = result._metadata

    timeline: list[TimelineEntry] | None = metadata.get("timeline", None)

    if not timeline:
        warnings.warn(f"could not retrieve timeline for iqm job {job.job_id()}")
        return 0.0

    start = _extract(timeline, where=lambda event: event.status == "execution_started")
    end = _extract(timeline, where=lambda event: event.status == "execution_ended")

    if not start or not end:
        warnings.warn(
            f"could not determine execution start or end for iqm job {job.job_id()}"
        )
        return 0.0

    duration = end.timestamp - start.timestamp

    return duration.microseconds / 1000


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
        if isinstance(self._job, IQMJob):
            return _extract_iqm_job_duration(self._job)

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
