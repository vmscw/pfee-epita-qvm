"""`UltraqJob`: a Qiskit job (JobV1) for one circuit queued in a `Hypervisor`.

The job maps the hypervisor state (a `JobState`, compared as a plain string)
to Qiskit's `JobStatus` and turns the job counts
into a standard `qiskit.result.Result` (so `get_counts()` works as with Aer,
and `memory=True` for the primitives). `total_time()` and `execution_time()`
give the job durations in seconds (not part of the Result).

`vms()` and `physical_qubits()` read where the hypervisor placed the job,
`executor_backend_metadata()` what the backend reported about the run; the
hypervisor records them only when created with `debug=True` (else None).
None of them is part of the Result.

This module must not know the scheduling nor the mapping: it only reads a
job id, a status string, counts, durations, the placement and the backend
metadata the hypervisor recorded.
Result fetches are logged at DEBUG.
"""

from __future__ import annotations

import logging
from typing import Any

from qiskit.providers import JobError, JobStatus, JobV1
from qiskit.result import Result

from ultraq_backend.hypervisor import Hypervisor

log = logging.getLogger(__name__)


class UltraqJob(JobV1):
    """One circuit queued in a hypervisor (created by `backend.run`).

    `header` describes the classical bits of the circuit ({"name",
    "creg_sizes", "memory_slots"}), used to format the counts; `memory` asks
    for per-shot results (rebuilt from the counts, so the shot order is not
    the measurement order). `total_time()` and `execution_time()` give its
    durations in seconds, None until available.
    """

    def __init__(
        self,
        backend: Any,
        job_id: str,
        hypervisor: Hypervisor,
        header: dict[str, Any],
        shots: int,
        memory: bool = False,
    ) -> None:
        super().__init__(backend, job_id)
        self._hypervisor = hypervisor
        self._header = header
        self._shots = shots
        self._memory = memory
        self._result: Result | None = None

    def submit(self) -> None:
        """No-op: `backend.run` already queued the job (required by JobV1)."""

    def status(self) -> JobStatus:
        """Current status of the job, as a `qiskit.providers.JobStatus`."""
        return JobStatus[
            self._hypervisor.status(self.job_id())
        ]  # JobState names = JobStatus names

    def vms(self) -> list[str] | None:
        """Names of the VMs the job runs on (picked by the scheduler for a
        category job); None until the job is placed, or if the hypervisor
        runs without `debug` (the default)."""
        return self._hypervisor.job(self.job_id()).vms

    def physical_qubits(self) -> list[int] | None:
        """Physical qubit (chip index) of each circuit qubit: element i is
        that of qubit i; None until the job is placed, or if the hypervisor
        runs without `debug` (the default)."""
        return self._hypervisor.job(self.job_id()).physical_qubits

    def total_time(self) -> float | None:
        """Seconds from submission to the end of the job (done or failed); None until then."""
        return self._hypervisor.job(self.job_id()).total_time

    def execution_time(self) -> float | None:
        """Seconds the backend reports for running the composite circuit the job
        ran in (Aer `time_taken`, IQM timeline `execution_started` ->
        `execution_ended`; shared by the jobs of its batch); None until done, if
        the backend gives none or if the job failed."""
        return self._hypervisor.job(self.job_id()).execution_time

    def result(self) -> Result:
        """The job result (cached). Raises JobError if the job failed.

        Waits until the hypervisor's background thread has run the job.
        """
        if self._result is None:
            try:
                counts = self._hypervisor.result(self.job_id())
            except RuntimeError as exc:
                log.debug(
                    "job %s: result failed (%s)",
                    self.job_id()[:8],
                    self._hypervisor.status(self.job_id()),
                )
                raise JobError(str(exc)) from exc
            self._result = self._build_result(counts)
            log.debug(
                "job %s: result fetched (%d outcomes)", self.job_id()[:8], len(counts)
            )
        return self._result

    def executor_backend_metadata(self) -> dict[str, Any] | None:
        """What the backend reported about the run of this job's batch (see
        `Executor.execute`); None until the job is DONE, or if the hypervisor
        runs without `debug` (the default). Does not wait."""
        return self._hypervisor.job(self.job_id()).executor_backend_metadata

    def _build_result(self, counts: dict[str, int]) -> Result:
        """Standard Qiskit Result from counts (bitstrings, bit 0 rightmost)."""
        hex_counts = {hex(int(bits, 2)): n for bits, n in counts.items()}
        data: dict[str, Any] = {"counts": hex_counts}
        if self._memory:
            data["memory"] = [h for h, n in hex_counts.items() for _ in range(n)]
        return Result.from_dict(
            {
                "backend_name": self._backend.name,
                "backend_version": self._backend.backend_version,
                "job_id": self.job_id(),
                "success": True,
                "results": [
                    {
                        "shots": self._shots,
                        "success": True,
                        "data": data,
                        "header": dict(self._header),
                    }
                ],
            }
        )
