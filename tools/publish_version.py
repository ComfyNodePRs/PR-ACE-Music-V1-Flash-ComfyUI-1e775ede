"""Decide whether a dispatch or version bump is ready for publication."""

import os
import pathlib
import subprocess
import tomllib


def decision(event, before, has_token, config, previous):
    if not has_token:
        return False, "No REGISTRY_ACCESS_TOKEN configured"
    if not config.get("project", {}).get("urls", {}).get("Repository"):
        return False, "Set the public repository URL before publishing"
    if event == "workflow_dispatch":
        return True, "Manual dispatch"
    if not before.strip("0") or not previous:
        return False, "Initial push requires manual dispatch"
    changed = previous["project"]["version"] != config["project"]["version"]
    return changed, "Version changed" if changed else "Version unchanged"


if __name__ == "__main__":
    before = os.environ.get("BEFORE", "")
    config = tomllib.loads(pathlib.Path("pyproject.toml").read_text("utf8"))
    previous = None
    if before.strip("0"):
        old = subprocess.run(["git", "show", before + ":pyproject.toml"], capture_output=True)
        if old.returncode == 0:
            previous = tomllib.loads(old.stdout.decode("utf8"))
    publish, message = decision(os.environ["GITHUB_EVENT_NAME"], before,
                                os.environ.get("HAS_TOKEN") == "true", config, previous)
    print(message)
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf8") as output:
        print("publish=" + str(publish).lower(), file=output)
