from collections import defaultdict
from collections.abc import Sequence, Iterable

from benchmark.preparation import Backend, Case, Job, Scheduler


def run(scheduler: Scheduler, case: Case) -> Job | None:
    """Run an experiment based on the given scheduler and a batch of cases.

    Many experiments for a same batch may be returned if the scheduler cannot
    run all the circuits in the batch in one job. The circuits will then be
    divided in many jobs.

    Args:
        scheduler (Scheduler): a scheduler
        batch (Batch): a batch of cases

    Returns:
        Job: An experiment job.
    """
    return scheduler.run(case)


def gather(raw_jobs: Iterable[Job]) -> dict[str, list[Job]]:
    """Gather back jobs containing circuits that have been run together.

    Args:
        jobs (Iterable[Job]): an iterator of jobs

    Returns:
        A mapping associating jobs with their common runtime identifier.
    """
    jobs = defaultdict(list)

    for job in raw_jobs:
        jobs[job.composite_id()].append(job)

    return dict(jobs)


__all__ = ["gather", "run"]
