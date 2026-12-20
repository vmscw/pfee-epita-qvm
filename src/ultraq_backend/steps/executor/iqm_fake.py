"""IQMFakeExecutor: the batches on a local, noisy simulation of an IQM chip.

Runs on the iqm-client fake backend of the chip (`IQMFakeGarnet`), an Aer
simulator with IQM's noise model: no network, no token, no IQM credits. It
checks the composite circuit like the real backend (native gates on the
chip's loci), then simulates it as-is on the physical qubits chosen by ultraq,
to test the scheduler before running on the real chip (`IQMExecutor`).

The noise is the fake backend's own built-in error profile (T1, T2, gate and
readout errors shipped with iqm-client), not the calibration snapshot of the
chip. iqm-client 36 has no fake Emerald.
"""

from __future__ import annotations

import logging
from typing import Any

from iqm.qiskit_iqm.fake_backends.fake_garnet import IQMFakeGarnet

from ultraq_backend.model.chips import IQMGarnet
from ultraq_backend.steps.executor.executor import Executor
from ultraq_backend.steps.executor.iqm import check_qubit_order

log = logging.getLogger(__name__)


class IQMFakeExecutor(Executor):
    """`Executor` on the iqm-client fake backend of `chip` (local noisy simulation).

    The noise model is the fake backend's built-in error profile, not the
    chip's snapshot. The fake backend's `run` only reads `shots`: other
    run_options (e.g. `seed_simulator`) are ignored. result_options: see `Executor`.

    `chip`: the chip this executor simulates (only Garnet has a fake backend).
    Raises ValueError for a chip without a fake backend or if backend qubit i
    is not chip qubit i.
    """

    def __init__(
        self,
        chip: IQMGarnet,
        run_options: dict[str, Any] | None = None,
        result_options: dict[str, Any] | None = None,
    ) -> None:
        self.chip = chip
        super().__init__(run_options, result_options)

    def make_backend(self) -> Any:
        if not isinstance(self.chip, IQMGarnet):
            raise ValueError(  # noqa: TRY004
                f"no IQM fake backend for chip {self.chip.id!r} (only garnet)"
            )
        backend = IQMFakeGarnet()
        check_qubit_order(backend, self.chip)
        log.info(
            "IQM fake backend created: %s, %d qubits", backend.name, backend.num_qubits
        )
        return backend

    def failure_reason(self, job: Any, result: Any) -> str:
        """The result status (the fake backend runs on Aer, which gives no other
        error message)."""
        return str(result.status)

    def execution_time(self, job: Any, result: Any) -> float | None:
        """`result.time_taken`: the time the noisy Aer simulation took to run
        the composite circuit (not a hardware time)."""
        return float(result.time_taken)
