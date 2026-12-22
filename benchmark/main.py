import logging
import random
from collections.abc import Generator, Iterable
from datetime import datetime
from pathlib import Path

from tqdm import tqdm

from benchmark.config import invoke_config
from benchmark.experiment import gather, run
from benchmark.measurement import measure, save_measurements, save_metadata
from benchmark.preparation import (
    Case,
    Job,
    Scheduler,
    get_backend,
    get_cases,
    get_scheduler,
)
from benchmark.utils import build_color_handler

LOADING_BENCHMARK = "Loadng benchmark {} with args: scheduler: {}, backend: {}"
STARTING_BENCHMARK = "Starting benchmark {}."
RUNNING_CASE = "Running benchmark case {} containing {} qubits."
MEASURING_CASES = "Measuring jobs handling {} cases."
QISKIT_JOBS = "Please look out for the following Qiskit jobs during this runtime: {}"
BENCHMARK_INTERRUPTED = "Benchmark has been interrupted"


logging.basicConfig(
    handlers=[
        build_color_handler(
            fmt="[%(asctime)s][%(levelname)s][%(name)s] - %(message)s",
            datefmt="%m/%d/%Y %I:%M:%S",
        ),
    ],
)
logger = logging.getLogger("benchmark")


def setup_benchmark() -> None:
    """Run all the processes to run before starting the benchmark.

    Such things include, for example, setting up randomization seeds.
    """
    CONFIG = invoke_config()

    logger.setLevel(logging.DEBUG)
    random.seed(CONFIG.seed)


def start_benchmark(
    scheduler: Scheduler, cases: Iterable[Case]
) -> Generator[Job, None, None]:
    """Start the benchmark with the provided cases !

    Args:
        scheduler (Scheduler): a scheduler
        cases (Iterable[Case]): the cases to benchmark the scheduler on

    Returns:
        Generator[Job, None, None]: a series of job
    """
    for case in cases:
        name = case.name

        if case.circuit is None:
            logger.warning(
                f"Benchmark case {name} at {case.path} did not load correctly. Skipping it."
            )
            continue

        logger.info(RUNNING_CASE.format(case.name, case.circuit.num_qubits))

        job: Job | None

        try:
            job = run(scheduler, case)
        except Exception as e:  # noqa: BLE001
            logger.error(
                f"Failed to run benchmark case {name} due to an unexpected "
                f"error.\nType: {type(e)}. Reason: {e}"
            )
            continue

        if job is None:
            logger.warning(f"Job for benchmark case {name} was skipped.")
            continue

        yield job


def run_benchmark() -> Path:
    """Run a benchmark and return its results.

    Returns:
        Path: the root folder of the benchmark artefacts
    """
    CONFIG = invoke_config()

    name = CONFIG.benchmark_name

    if name is None:
        now = datetime.now()
        timestamp = now.strftime("%Y%m%d-%H%M%S")
        name = f"{CONFIG.scheduler}-{CONFIG.backend}-{timestamp}"

    logger.debug(LOADING_BENCHMARK.format(name, CONFIG.scheduler, CONFIG.backend))

    cases = get_cases()
    backend = get_backend(CONFIG.backend)
    scheduler = get_scheduler(CONFIG.scheduler, backend=backend)

    try:
        logger.debug(STARTING_BENCHMARK.format(name))

        benchmark = tuple(start_benchmark(scheduler, cases))
        raw_jobs = gather(benchmark)

        total_jobs = sum(len(jobs) for jobs in raw_jobs.values())
        logger.info(MEASURING_CASES.format(total_jobs))

        logger.debug(QISKIT_JOBS.format(set(raw_jobs.keys())))

        for id, jobs in tqdm(raw_jobs.items()):
            measure(id, jobs, total_qubits=backend.num_qubits)
    except KeyboardInterrupt:
        logger.warning(BENCHMARK_INTERRUPTED)
    finally:
        output = save_metadata(name, scheduler, backend)
        save_measurements(name)
        backend.shutdown()

    return output.parent


def main() -> None:
    setup_benchmark()

    output_folder = run_benchmark()

    print("Artefacts have been stored at:", output_folder.absolute())


if __name__ == "__main__":
    main()


__all__ = [
    "main",
    "run_benchmark",
    "setup_benchmark",
    "start_benchmark",
]
