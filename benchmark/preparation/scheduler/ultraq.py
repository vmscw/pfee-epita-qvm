import warnings
from collections import Counter
from pathlib import Path
from typing import TypeVar

import qiskit.qasm2
from qiskit import QuantumCircuit, transpile
from qiskit.providers.backend import BackendV2
from qiskit.providers.exceptions import JobError

import ultraq_backend
from benchmark.config import invoke_config
from benchmark.preparation.backend import (
    Backend,
    IQMEmerald54q,
    IQMGarnet20q,
    IQMGarnet20qEmulation,
    QiskitAer,
    QiskitAerScaleway,
)
from benchmark.preparation.cases import Case
from ultraq_backend import ChipLayout, Hypervisor
from ultraq_backend.model.chips import IQMEmerald, IQMGarnet
from ultraq_backend.steps.executor import (
    AerExecutor,
    Executor,
    IQMExecutor,
    IQMFakeExecutor,
)
from ultraq_qiskit_connector import UltraqJob, UltraqProvider

T = TypeVar("T", bound=ChipLayout)

CHIP_LAYOUT_FILENAME = {
    "garnet": "default_iqm_garnet.json",
    "emerald": "default_iqm_emerald.json",
}


def _load_chip(name: str) -> ChipLayout:
    """Load a chip layout specified by its name.

    Args:
        name (str): an IQM chip name

    Returns:
        ChipLayout: a chip layout
    """
    filename: str | None = CHIP_LAYOUT_FILENAME.get(name, None)

    if filename is None:
        raise ValueError(f"There is layout file for chip {name}")

    base_path = Path(ultraq_backend.__file__).parent
    file_path = base_path / "model" / "chips" / "default_layout" / filename

    if not file_path.is_file():
        raise RuntimeError(f"{file_path} is not a file")

    chip_layout = ChipLayout.from_file(file_path)

    return chip_layout


def _resolve_qvm(provider: UltraqProvider, n: int) -> BackendV2 | None:
    """Use the provider to resolve a QVM that can hold at least n qubits.

    Params:
        provider (UltraqProvider): a high-level ultraq provider
        n (int): a number of qubits

    Returns:
        A Qiskit backend or None if no QVM matches the size of qubits.
    """
    if matches := provider.backends(min_qubits=n):
        return next(iter(matches))

    if fusion_candidates := provider.fusion_candidates(num_qubits=n):
        vms = next(iter(fusion_candidates))
        return provider.get_backend(vms=vms)

    return None


class UltraQJob:
    """Implementation of a job generated from a HyperQ scheduler."""

    def __init__(self, name: str, job: UltraqJob, circuit: QuantumCircuit):
        self._job = job
        self.name: str = name
        self.circuit: QuantumCircuit = circuit

    def composite_id(self) -> str | None:
        try:
            self._job.result()
        except JobError:
            return None

        metadata = self._job.executor_backend_metadata()

        if metadata is None:
            warnings.warn(f"job for circuit {self.name} didn't have metadata ?")
            return None

        job_id = metadata.get("job_id", None)

        if job_id is None:
            warnings.warn(f"job for circuit {self.name} had metadata but no job id")

        return job_id

    def qvm(self) -> list[int]:
        self._job.result()
        qvm = self._job.physical_qubits()
        assert qvm is not None
        return qvm

    def result(self) -> Counter:
        return self._job.result().get_counts()

    def duration(self) -> float:
        self._job.result()
        duration_ns = self._job.execution_time()
        assert duration_ns is not None
        return duration_ns * 1000


class UltraQ:
    """QVM allocator as originally conceived by Tao and al.

    See-Also:
        https://dl.acm.org/doi/10.5555/3767901.3767924

    Args:
        backend (Backend): a quantum backend to use to process the circuits
    """

    def __init__(self, backend: Backend):
        config = invoke_config()

        self.name = "hyper_q"
        self.backend: Backend = backend

        self._executor: Executor | None

        if isinstance(backend, QiskitAer):
            IQMGarnet.fetch()
            chip = _load_chip("garnet")
            self._executor = AerExecutor()
        elif isinstance(backend, QiskitAerScaleway):
            raise NotImplementedError
        elif isinstance(backend, IQMGarnet20qEmulation):
            IQMGarnet.fetch()
            chip = _load_chip("garnet")
            self._executor = IQMFakeExecutor(chip=chip.physical_chip)
        elif isinstance(backend, IQMGarnet20q):
            IQMGarnet.fetch()
            chip = _load_chip("garnet")
            self._executor = IQMExecutor(chip=chip.physical_chip)
        elif isinstance(backend, IQMEmerald54q):
            IQMEmerald.fetch()
            chip = _load_chip("emerald")
            self._executor = IQMExecutor(chip=chip.physical_chip)

        if self._executor is None:
            raise NotImplementedError(
                f"could not translate backend {type(backend)} to ultraq native executor"
            )

        self._num_shots = config.num_shots
        self._seed = config.seed
        self._hypervisor = Hypervisor(
            chip,
            executor=self._executor,
            interval=5,
            debug=True,
        )
        self._provider = UltraqProvider(self._hypervisor)

    def run(self, case: Case) -> UltraQJob | None:
        circuit = qiskit.qasm2.loads(case.source)
        backend = _resolve_qvm(self._provider, circuit.num_qubits)

        if backend is None:
            warnings.warn(
                f"Could not find a suitable VM for circuit {case.name}. Skipping"
            )
            return None

        transpiled = transpile(circuit, backend, seed_transpiler=self._seed)
        job = backend.run(transpiled, shots=self._num_shots)
        return UltraQJob(case.name, job, case.circuit or circuit)


__all__ = ["UltraQ", "UltraQJob"]
