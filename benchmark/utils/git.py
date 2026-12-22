import shutil
import subprocess
import warnings
from pathlib import Path

import benchmark

GIT = shutil.which("git")


def git_commit_hash() -> str | None:
    """Retrieves the current commit of the ultraq project.

    Returns:
        The hash of the commit if successful, None otherwise.
    """
    if not GIT:
        warnings.warn("Could not retrieve Git commit hash because Git is not available")
        return None

    cmd = [GIT, "rev-parse", "HEAD"]
    project_root = Path(benchmark.__file__).parent.parent

    assert project_root.is_dir()

    try:
        process = subprocess.run(
            cmd,
            cwd=project_root,
            capture_output=True,
            text=True,
            check=True,
        )
    except subprocess.CalledProcessError as e:
        warnings.warn(
            f"Reading Git commit hash failed with exit code {e.returncode}: {e.stderr}"
        )
        return None

    return process.stdout.strip()


__all__ = ["git_commit_hash"]
