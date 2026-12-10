import os
from pathlib import Path
import subprocess
import sys

CHECKS = (
    ("Black", ("black", "--check", "--diff", ".")),
    ("Flake8", ("flake8", "--extend-ignore=CCR001", "src")),
    (
        "Когнитивная сложность",
        ("flake8", "--select=CCR001", "--max-cognitive-complexity=7", "src"),
    ),
    ("Pyrefly", ("pyrefly", "check", "--config", "pyrefly.toml")),
    ("Vulture", ("vulture", "src", "vulture_whitelist.py")),
    ("Bandit", ("bandit", "-r", "src")),
    ("pytest", ("pytest", "-ra")),
)


def main() -> int:
    report_path = Path("static-analysis-report.md")
    environment = {**os.environ, "PYTHONUTF8": "1", "NO_COLOR": "1"}
    with report_path.open("w", encoding="utf-8") as report:
        report.write("# Статический анализ и тесты\n\n")
        report.write(f"Python {sys.version.split()[0]} · {sys.platform}\n\n")
        commit = os.getenv("GITHUB_SHA")
        if commit:
            report.write(f"Коммит `{commit}`\n\n")

        for index, (name, command) in enumerate(CHECKS, start=1):
            command_text = " ".join(command)
            print(f"\n[{index}/{len(CHECKS)}] {command_text}", flush=True)
            result = subprocess.run(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                env=environment,
                check=False,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            output = result.stdout.rstrip()
            print(output, flush=True)
            report.write(f"## {index}. {name}\n\n")
            report.write(f"`{command_text}` · код возврата **{result.returncode}**\n\n")
            if output:
                report.write(f"````text\n{output}\n````\n\n")
            else:
                report.write("Консольный вывод пуст.\n\n")
            if result.returncode:
                return result.returncode

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
