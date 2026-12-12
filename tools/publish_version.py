"""Decide whether a dispatch or version bump is ready for publication."""

import os
import pathlib
import subprocess
import tomllib


def decision(event, before, has_token, config, previous):
    if not config.get("project", {}).get("urls", {}).get("Repository"):
        raise ValueError("Set [project.urls] Repository in pyproject.toml before publishing.")
    if not has_token:
        if event == "workflow_dispatch":
            raise ValueError("Configure the REGISTRY_ACCESS_TOKEN repository secret before publishing.")
        return False, "No REGISTRY_ACCESS_TOKEN configured"
    if event == "workflow_dispatch":
        return True, "Manual dispatch"
    if not before.strip("0") or not previous:
        return False, "Initial push requires manual dispatch"
    changed = previous["project"]["version"] != config["project"]["version"]
    return changed, "Version changed" if changed else "Version unchanged. Use Run workflow for a manual publication."


if __name__ == "__main__":
    before = os.environ.get("BEFORE", "")
    config = tomllib.loads(pathlib.Path("pyproject.toml").read_text("utf8"))
    previous = None
    if before.strip("0"):
        old = subprocess.run(["git", "show", before + ":pyproject.toml"], capture_output=True)
        if old.returncode == 0:
            previous = tomllib.loads(old.stdout.decode("utf8"))
    try:
        publish, message = decision(os.environ["GITHUB_EVENT_NAME"], before,
                                    os.environ.get("HAS_TOKEN") == "true", config, previous)
    except ValueError as error:
        raise SystemExit(f"::error::{error}") from None
    status = "Ready for package checks" if publish else "Registry publication skipped"
    print(f"::notice title={status}::{message}")
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf8") as report:
            print(f"**{status}** - {message}", file=report)
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf8") as output:
        print("publish=" + str(publish).lower(), file=output)
