import os
import subprocess
from pathlib import Path
from typing import Final, NamedTuple


class Check(NamedTuple):
    title: str
    recipe: str
    args: tuple[str, ...] = ()


REPORT_PATH: Final[Path] = Path("static-analysis.md")
GITHUB_STEP_SUMMARY_ENV: Final[str] = "GITHUB_STEP_SUMMARY"
CHECKS: Final[tuple[Check, ...]] = (
    Check("Black", "check-format"),
    Check("Flake8", "lint"),
    Check("Flake8 cognitive complexity", "check-cognitive-complexity"),
    Check("Pyrefly", "statical-analysis"),
    Check("Vulture (src and tests)", "check-dead-code"),
    Check("Bandit (src)", "scan-for-vulnerabilities"),
    Check("Bandit (tests)", "scan-test-vulnerabilities"),
    # The Java system tests require the untracked local server bundle.
    Check(
        "Pytest", "test", ("--ignore=tests/ru/hse/client/TestServerClientSystem.py",)
    ),
)


def main() -> int:
    sections = ["# Static analysis and test report"]
    failed = False

    for check in CHECKS:
        result = subprocess.run(
            ["just", check.recipe, *check.args],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
        print(f"\n{check.title} (exit code {result.returncode})")
        print(result.stdout, end="")
        sections.append(
            f"## {check.title}\n\nExit code: `{result.returncode}`\n\n"
            f"```text\n{result.stdout.rstrip()}\n```"
        )
        failed |= result.returncode != 0

    report = "\n\n".join(sections) + "\n"
    REPORT_PATH.write_text(report, encoding="utf-8")
    if summary_path := os.environ.get(GITHUB_STEP_SUMMARY_ENV):
        with Path(summary_path).open("a", encoding="utf-8") as summary:
            summary.write(report)

    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
