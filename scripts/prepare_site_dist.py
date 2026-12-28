"""Create a fresh candidate without replacing the approved study directory."""

from pathlib import Path
import argparse, subprocess, sys

root = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path, help="New, empty candidate directory")
    out = p.parse_args().output.resolve()
    out.mkdir(exist_ok=True, parents=True)
    if any(out.iterdir()):
        raise SystemExit("Select an empty directory to prevent mixing revisions")
    for script in ["check", "export", "manifest"]:
        subprocess.run(
            [sys.executable, "research/" + script + ".py", out], cwd=root, check=True
        )
