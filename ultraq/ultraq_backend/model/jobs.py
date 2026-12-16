"""Job data structures shared by the hypervisor, the scheduler, the mapping and the executor.

A job goes through three forms in the hypervisor:
`Job` (validated, queued) -> scheduling decision `(Job, vms)` -> `PlacedJob`
(circuit + physical qubits), and placed jobs run together in a `Batch`.
The `Job` also carries its own state (status, placement, counts or error,
executor backend metadata) and its timings (`time.monotonic()` seconds) for
its whole life.

This module holds data only: no validation, policy, mapping or execution logic.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from qiskit import QuantumCircuit


class JobState(StrEnum):
    """Life cycle of a job: QUEUED -> RUNNING -> DONE or ERROR (a StrEnum: equal to its name)."""

    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    DONE = "DONE"
    ERROR = "ERROR"


@dataclass
class Job:
    """A validated job and its state.

    request: {"category": name} or {"vms": [vm names]}; circuit qubit i is node
             i of the request's graph (category graph or fused graph).
    status:  where the job is in its life cycle.
    vms:     the VM names it runs on (picked by the scheduler for a category
             job), once placed and only if the hypervisor runs with `debug`,
             else None.
    physical_qubits: physical_qubits[i] is the physical qubit (chip index) of
             circuit qubit i, once placed and only with `debug`, else None.
    counts:  its counts once DONE ({bitstring: int}, bit 0 rightmost), else None.
    error:   the cause once ERROR, else None.
    executor_backend_metadata: once DONE and only with `debug`, what the
             backend reported about the run of its batch
             (a deep copy of `Executor.last_metadata`: same content for every
             job of the batch, keys depending on the backend), else None.
    submitted_at:   `time.monotonic()` when the job entered the queue.
    finished_at:    `time.monotonic()` when it became DONE or ERROR, else None.
    execution_time: seconds the backend reports for running its batch's
                    composite circuit (Aer `time_taken`, IQM timeline
                    `execution_started` -> `execution_ended`; shared by the
                    jobs of the batch); None if the backend gives none or the
                    job did not run successfully.
    """

    job_id: str
    request: dict[str, Any]
    shots: int
    circuit: QuantumCircuit
    submitted_at: float
    status: JobState = JobState.QUEUED
    vms: list[str] | None = None
    physical_qubits: list[int] | None = None
    counts: dict[str, int] | None = None
    error: Exception | None = None
    executor_backend_metadata: dict[str, Any] | None = None
    finished_at: float | None = None
    execution_time: float | None = None

    @property
    def total_time(self) -> float | None:
        """Seconds from submission to the end of the job (DONE or ERROR); None until then."""
        if self.finished_at is None:
            return None
        return self.finished_at - self.submitted_at


Decision = tuple[Job, list[str]]
"""A scheduling decision: a job and the VM ids it runs on."""


@dataclass
class PlacedJob:
    """A job ready to run: its circuit and the physical qubit of each circuit qubit.

    physical_qubits[i] is the physical qubit of circuit qubit i.
    """

    job_id: str
    circuit: QuantumCircuit
    physical_qubits: list[int]
    shots: int


@dataclass
class Batch:
    """Jobs run together in one execution (all with the same shots).

    jobs: the placed jobs, in queue order.
    vms:  vms[i] = the VM ids used by jobs[i] (recorded in `Hypervisor.history`).
    """

    jobs: list[PlacedJob] = field(default_factory=list)
    vms: list[list[str]] = field(default_factory=list)

    @property
    def shots(self) -> int:
        """Shots of the batch (those of its first job); 0 if empty."""
        return self.jobs[0].shots if self.jobs else 0
