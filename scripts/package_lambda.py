import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "lambda" / "miniaturas"


def main():
    parser = argparse.ArgumentParser(description="Empaquetar Lambda Linux x86_64 para Python 3.12.")
    parser.add_argument("--output", type=Path, default=ROOT / "infra" / "miniaturas.zip")
    output = parser.parse_args().output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="tecno-lambda-") as directory:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--no-compile",
                "--only-binary=:all:",
                "--python-version",
                "3.12",
                "--implementation",
                "cp",
                "--abi",
                "cp312",
                "--platform",
                "manylinux_2_28_x86_64",
                "--platform",
                "manylinux2014_x86_64",
                "--target",
                directory,
                "-r",
                str(SOURCE / "requirements.txt"),
            ],
            check=True,
        )
        shutil.copyfile(SOURCE / "handler.py", Path(directory) / "handler.py")
        shutil.make_archive(str(output.with_suffix("")), "zip", root_dir=directory)
    print(output)


if __name__ == "__main__":
    main()
