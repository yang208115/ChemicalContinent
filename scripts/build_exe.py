"""Build a standalone executable for Chemical Continent via PyInstaller."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


def build_executable(smoke_test: bool = False) -> Path:
    """Invoke PyInstaller to package ChemicalContinent into dist/."""
    root = Path(__file__).resolve().parents[1]
    assets_dir = root / "assets"
    entrypoint = root / "src" / "chemical_continent" / "__main__.py"

    cmd: list[str] = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--name",
        "ChemicalContinent",
        "--specpath",
        str(root / "build"),
        "--paths",
        str(root / "src"),
        "--collect-all",
        "pygame",
        "--add-data",
        f"{assets_dir}{os.pathsep}assets",
    ]
    if sys.platform == "win32":
        cmd.append("--windowed")
    cmd.append(str(entrypoint))

    print("Running:", " ".join(cmd))
    subprocess.run(cmd, cwd=root, check=True)

    binary_name = "ChemicalContinent.exe" if sys.platform == "win32" else "ChemicalContinent"
    artifact = root / "dist" / binary_name
    if not artifact.is_file():
        raise FileNotFoundError(f"Expected build artifact not found: {artifact}")

    if smoke_test and sys.platform != "win32":
        print(f"Built artifact verified on disk: {artifact} ({artifact.stat().st_size} bytes)")
    else:
        print(f"Built artifact: {artifact} ({artifact.stat().st_size} bytes)")
    return artifact


def main() -> None:
    parser = argparse.ArgumentParser(description="Build standalone executable for Chemical Continent.")
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Verify the generated output file exists after packaging.",
    )
    args = parser.parse_args()
    build_executable(smoke_test=args.smoke_test)


if __name__ == "__main__":
    main()
