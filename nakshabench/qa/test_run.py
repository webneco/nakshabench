"""Run a local test suite and capture structured outcomes."""
import os
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree

from nakshabench.evaluate.adapters import KEY_NAMES


def run_tests(root: Path, xml_path: Path, *, first_failure: bool = False,
              pythonpath: Path | None = None, extra_env: dict[str, str] | None = None) -> tuple[int, dict, str]:
    args = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-ra", f"--junitxml={xml_path}"]
    if first_failure:
        args.append("-x")
    env = {key: value for key, value in os.environ.items() if key not in KEY_NAMES.values()}
    env.update({"PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"})
    env.pop("PYTHONPATH", None)
    if pythonpath is not None:
        env["PYTHONPATH"] = str(pythonpath)
    if extra_env:
        env.update(extra_env)
    completed = subprocess.run(args, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               encoding="utf-8", errors="replace", check=False)
    output = completed.stdout.replace("\u2013", "-").replace("\u2014", "-")
    metrics = dict.fromkeys(("passed", "failed", "errors", "skipped", "total"), 0)
    failed_tests = []
    error_tests = []
    if xml_path.is_file():
        for case in ElementTree.parse(xml_path).iter("testcase"):
            metrics["total"] += 1
            name = f'{case.attrib["classname"]}::{case.attrib["name"]}'
            if case.find("failure") is not None:
                metrics["failed"] += 1
                failed_tests.append(name)
            elif case.find("error") is not None:
                metrics["errors"] += 1
                error_tests.append(name)
            elif case.find("skipped") is not None:
                metrics["skipped"] += 1
            else:
                metrics["passed"] += 1
    return completed.returncode, {**metrics, "failed_tests": failed_tests, "error_tests": error_tests}, output
