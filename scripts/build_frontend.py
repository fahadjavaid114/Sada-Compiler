"""Generate and compile the Flex/Bison front end."""

import argparse
import os
from pathlib import Path
import shlex
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def command(env, *names):
    value = os.environ.get(env)
    if value:
        return [value] if Path(value).is_file() else shlex.split(value)
    for name in names:
        if shutil.which(name):
            return [name]
    raise SystemExit(f"{env}: PATH mein {' / '.join(names)} chahiye")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vercel", action="store_true", help="Linux static binary ko sada/bin mein stage karein")
    args = parser.parse_args()
    os.chdir(ROOT)
    if args.vercel and os.name == "nt":
        parser.error("--vercel Linux par chalayein")
    build = Path("build")
    build.mkdir(exist_ok=True)
    out = Path("sada/bin/sada-front") if args.vercel else build / ("sada-front.exe" if os.name == "nt" else "sada-front")
    out.parent.mkdir(parents=True, exist_ok=True)
    bison = command("BISON", "bison", "win_bison")
    flex = command("FLEX", "flex", "win_flex")
    cc = command("CC", "clang", "gcc", "cc")
    subprocess.run([*bison, "-Wall", "-Werror=conflicts-sr", "-Werror=conflicts-rr",
                    "--report=all", "--report-file=build/parser.output", "--defines=build/parser.h",
                    "-o", "build/parser.c", "frontend/parser.y"], check=True)
    subprocess.run([*flex, "-o", "build/scanner.c", "frontend/scanner.l"], check=True)
    flags = ["-static"] if args.vercel else []
    subprocess.run([*cc, "-std=c11", "-O2", *flags, "-Ifrontend", "-Ibuild", "frontend/main.c",
                    "build/parser.c", "build/scanner.c", "-o", str(out)], check=True)
    print(out)


if __name__ == "__main__":
    main()
