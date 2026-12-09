"""Total time and execution time of jobs, on Aer with the default Garnet layout.

- total time: from `backend.run` (job queued) to the end of the job;
- execution time: reported by the backend for the run of the batch's
  composite circuit (Aer: `result.time_taken`), shared by the jobs of a batch.

Three GHZ jobs: two on S4 (same batch, so the same execution time) and one on
the fusion vm1 + vm2 (next batch, waits for vm1 and vm2).

Needs a cached Garnet snapshot (see `demo_iqm_fetch_calibration_data.py`).
From the project root `ultraq/`:

    uv run python -m examples.demo_job_times
"""

from qiskit import QuantumCircuit, transpile

from ultraq_backend import ChipLayout, Hypervisor
from ultraq_qiskit_connector import UltraqProvider


def ghz(n: int) -> QuantumCircuit:
    qc = QuantumCircuit(n, n)
    qc.h(0)
    for i in range(n - 1):
        qc.cx(i, i + 1)
    qc.measure(range(n), range(n))
    return qc


layout = ChipLayout.from_file("ultraq_backend/model/chips/default_layout/default_iqm_garnet.json")

with Hypervisor(layout) as hv:  # AerExecutor by default
    provider = UltraqProvider(hv)
    s4 = provider.get_backend("ultraq_S4")
    fused = provider.get_backend(vms=["vm1", "vm2"])
    jobs = {
        "S4 #1": s4.run(transpile(ghz(4), s4), shots=1000),
        "S4 #2": s4.run(transpile(ghz(4), s4), shots=1000),
        "vm1+vm2": fused.run(transpile(ghz(9), fused), shots=1000),
    }
    print("before:", {name: (job.total_time(), job.execution_time()) for name, job in jobs.items()})
    for name, job in jobs.items():
        job.result()
        print(f"{name:8} total {job.total_time():.3f} s   execution {job.execution_time():.4f} s")
