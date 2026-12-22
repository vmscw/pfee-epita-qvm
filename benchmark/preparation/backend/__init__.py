from typing import Protocol

from qiskit.providers import JobV1


class Backend(Protocol):
    """Interface of an arbitrary quantum processing backend."""

    name: str
    """Name of the backend."""
    num_qubits: int
    """The total number of qubits of the backend."""

    def __init__(self): ...

    def run(self, circuit: str) -> JobV1 | None:
        """Run the circuit and return a job id.

        Args:
            circuit (str): a circuit in OpenQASM format

        Returns:
            JobV1 | None: The job running the circuit if it is run. None
                          otherwise.
        """

    def shutdown(self) -> None:
        """Gracefully shutdown the remote sessioni if there is one."""


from benchmark.preparation.backend.iqm_emerald_54q import IQMEmerald54q
from benchmark.preparation.backend.iqm_garnet_20q import IQMGarnet20q
from benchmark.preparation.backend.iqm_garnet_20q_emulation import (
    IQMGarnet20qEmulation,
)
from benchmark.preparation.backend.qiskit_aer import QiskitAer
from benchmark.preparation.backend.qiskit_aer_scaleway import QiskitAerScaleway
from benchmark.preparation.backend.scaleway_base import ScalewayProvided

BACKEND_NAMES: dict[str, type[Backend]] = {
    "IQMGarnet20q": IQMGarnet20q,
    "IQMGarnet20qEmulation": IQMGarnet20qEmulation,
    "IQMEmerald54q": IQMEmerald54q,
    "QiskitAer": QiskitAer,
    "QiskitAerScaleway": QiskitAerScaleway,
    "iqm_garnet_20q": IQMGarnet20q,
    "iqm_garnet_20q_emulation": IQMGarnet20qEmulation,
    "iqm_emerald_54q": IQMEmerald54q,
    "qiskit_aer": QiskitAer,
    "qiskit_aer_scaleway": QiskitAerScaleway,
}


def get_backend(name: str) -> Backend:
    """Return a backend matching the specified backend.

    A backend is the engine processing the circuits once compiled by the
    scheduler.

    Args:
        name (str): a name

    Returns:
        Backend: The corresponding backend.

    Raises:
        ValueError: if the specified name doesn't correspond to any actual
                    backend
    """
    backend_type = BACKEND_NAMES.get(name, None)

    if backend_type is None:
        raise ValueError(f"{name} doesn't refer to any backend type")

    return backend_type()


__all__ = [
    "Backend",
    "IQMEmerald54q",
    "IQMGarnet20q",
    "IQMGarnet20qEmulation",
    "QiskitAer",
    "ScalewayProvided",
    "get_backend",
]
