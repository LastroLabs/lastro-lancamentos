"""Shared front runner: one `pnpm install` and as few Vitest runs as possible (DECISIONS §17).

In a suite or folder run, Vitest runs every file once and each Python test reads its part of
that report. When a single test or file is asked for (as `hx feature verify` does), only the
Vitest file it needs runs. The web tests share one xdist group, so one process and one cache.
"""

import json
import subprocess
import warnings
from dataclasses import dataclass
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parents[2] / "web"
INSTALL_TIMEOUT = 900
TEST_TIMEOUT = 600


@dataclass(frozen=True)
class VitestRun:
    returncode: int
    output: str
    files: list

    def file(self, test_file):
        """Report entry of one Vitest file; fails if it did not run."""
        matching = [f for f in self.files if f["name"].endswith(f"tests/{test_file}")]
        assert len(matching) == 1, f"Vitest did not run tests/{test_file}:\n{self.output}"
        return matching[0]

    def assert_no_unexplained_error(self):
        """Exit code 1 with no failed test or file means an error outside the tests."""
        explained = any(f["status"] != "passed" for f in self.files)
        assert self.returncode == 0 or explained, f"Vitest failed:\n{self.output}"


def _describe_failures(files, stdout, stderr):
    """Short text of what made Vitest exit with an error, for the pytest warnings summary.

    `hx verify` shows only the last 40 lines of pytest, and the assertion that carries the
    Vitest output is above them; the warnings summary stays inside that window.
    """
    lines = []
    for file in files:
        name = file["name"].rsplit("/", 1)[-1]
        if file.get("status") == "failed" and file.get("message"):
            lines.append(f"{name}: {file['message'].strip().splitlines()[0][:300]}")
        for item in file.get("assertionResults", []):
            if item.get("status") == "failed":
                first = (item.get("failureMessages") or [""])[0].strip().splitlines()
                lines.append(f"{name} > {item['fullName']}: {first[0][:300] if first else ''}")
    if not lines:
        tail = [row for row in f"{stdout}\n{stderr}".splitlines() if row.strip()][-6:]
        lines = ["nenhum teste marcado como falho; fim da saída do Vitest:", *tail]
    return "\n".join(lines)


def _command(command, timeout):
    try:
        return subprocess.run(
            command, cwd=WEB, capture_output=True, text=True, check=False, timeout=timeout
        )
    except FileNotFoundError:
        pytest.fail(f"Program not found: {command[0]!r}. Is it in the dev image?")
    except subprocess.TimeoutExpired:
        pytest.fail(f"Timeout of {timeout}s: {' '.join(command)}")


@pytest.fixture(scope="session")
def web_install():
    """Install the front dependencies from the lockfile, once per session."""
    installed = []

    def install():
        if installed:
            return
        result = _command(["pnpm", "install", "--frozen-lockfile"], INSTALL_TIMEOUT)
        assert result.returncode == 0, (result.stdout + result.stderr)[-1500:]
        installed.append(True)

    return install


@pytest.fixture(scope="session")
def vitest_run(request, web_install, tmp_path_factory):
    """`vitest_run(file)` returns the run that covers `file`; `vitest_run()`, the full run."""
    single = any("::" in a or a.endswith(".py") for a in request.config.args)
    cache = {}

    def run(test_file=None):
        # A full run already covers any file; a partial request only happens in single mode.
        key = test_file if single and None not in cache else None
        if key not in cache:
            web_install()
            report = tmp_path_factory.mktemp("vitest") / "report.json"
            command = ["pnpm", "run", "test"]
            if key:
                command.append(f"tests/{key}")
            command += ["--reporter=json", f"--outputFile={report}"]
            result = _command(command, TEST_TIMEOUT)
            output = f"{result.stdout[-1500:]}\n{result.stderr[-1500:]}"
            assert report.is_file(), f"Vitest wrote no report:\n{output}"
            files = json.loads(report.read_text(encoding="utf-8"))["testResults"]
            if result.returncode != 0:
                warnings.warn(
                    f"Vitest saiu com código {result.returncode}:\n"
                    f"{_describe_failures(files, result.stdout, result.stderr)}",
                    stacklevel=1,
                )
            cache[key] = VitestRun(result.returncode, output, files)
        return cache[key]

    return run
