import warnings
from collections.abc import Sequence

from qiskit.providers.exceptions import JobError

from benchmark.measurement.globals import (
    Record,
    circuits_results,
    counts_per_circuits,
    runtime_results,
)
from benchmark.preparation import Job


def _load_record(target: str, record: Record) -> None:
    """Load the experiment results record into its right database.

    Meant to be used a temporary method while I figure out what's the best way
    to store all this huge chunk of data.

    Args:
        target (str): a database name
        record (dict): a record
    """
    if target == "runtime":
        runtime_results.append(record)
    elif target == "circuits":
        circuits_results.append(record)
    elif target == "counts":
        key = record.pop("circuit")
        value = record.pop("counts")
        counts_per_circuits[key] = value
    else:
        raise KeyError(target)


def measure(id: str, jobs: Sequence[Job], *, total_qubits: int) -> bool:
    """Add the results of an experiment to the benchmark results.

    During measurements, the following metrics are computed.

    For each job:
        duration (float): the total processing time of the job in the backend
        throughput (float): the utilization rate of the backend qubits by the
                            job

    For each circuit:
        counts (Counter): the total occurences of each state measured at the
                          end of the circuit. this is necessary to compute the
                          fidelity using a reference run (from a noiseless
                          simulation) afterwards

    Args:
        id (str): a id representing the composite jobs
        jobs (dict[str, Job]): the jobs composing the batch
        total_qubits (int): the total qubits of the QPU the jobs have run on

    Returns:
        bool: True if the job could be successfully registered. False otherwise.
    """
    if len(jobs) < 1:
        warnings.warn(f"Empty job {id} found. Ignoring it.")
        return False

    job_id = id
    n_qubits = sum(job.circuit.num_qubits for job in jobs)
    total_circuits = 0
    duration: float

    try:
        duration = jobs[0].duration()
    except Exception as e:  # noqa: BLE001
        warnings.warn(
            f"Failed to retrieve job duration for job {id} containing circuits: "
            f"{[job.name for job in jobs]}. Reason: {e}"
        )
        duration = 0.0

    for job in jobs:
        name = job.name
        num_qubits = job.circuit.num_qubits

        try:
            counts = job.result()
        except JobError as e:
            warnings.warn(
                f"Execution failed for circuit {name}. Its results will not be "
                f"added to the benchmark records. Reason: {e}"
            )
            continue

        # NOTE: almost every metric can be computed from the experiment alone.
        #       this is not the case for fidelity: it can be only computed
        #       using a reference, which is a run of the circuit in a noiseless
        #       environment
        circuit_record = {
            "name": name,
            "num_qubits": num_qubits,
            "duration": duration,
            "job_id": job_id,
        }
        _load_record("circuits", circuit_record)

        counts_record = {
            "circuit": name,
            "counts": counts,
        }
        _load_record("counts", counts_record)

        total_circuits += 1

    if total_circuits < 1:
        warnings.warn(
            f"Cancelling registration of job {id} because no circuits were successfully "
            " registered."
        )
        return False

    runtime_record = {
        "job_id": job_id,
        "n_qubits": n_qubits,
        "n_circuits": total_circuits,
        "duration": duration,
        "throughput": round(n_qubits / total_qubits, 6),
    }
    _load_record("runtime", runtime_record)

    return True


__all__ = ["measure"]
