"""Command-line interface for the Sada compiler."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from sada.compiler import compile_source
from sada.native import native_build
from sada.tac import SadaError

PHASES = ("tokens", "ast", "tac", "optimized_tac", "cfg", "dag", "optimization", "llvm", "target", "output")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Sada compiler | CS 4031")
    parser.add_argument("source", type=Path)
    parser.add_argument("--input", type=Path, help="Program input, ek value har line par")
    parser.add_argument("--show", nargs="+", choices=PHASES, help="Kaun se compiler phases dikhayein")
    parser.add_argument("--artifacts", type=Path, help="Har compiler phase ko files mein save karein")
    parser.add_argument("--native", type=Path, help="LLVM IR, assembly, object aur executable ki directory")
    parser.add_argument("--run-native", action="store_true", help="LLVM executable chalayein")
    parser.add_argument("--no-run", action="store_true", help="Sirf compile karein")
    parser.add_argument("--unoptimized-run", action="store_true", help="Original TAC se program chalayein")
    args = parser.parse_args(argv)
    if args.run_native and not args.native:
        parser.error("--run-native ke saath --native chahiye")
    if args.run_native and args.no_run:
        parser.error("--run-native aur --no-run ek saath nahin chal sakte")
    try:
        source = args.source.read_text(encoding="utf-8-sig")
        stdin = args.input.read_text(encoding="utf-8-sig") if args.input else ""
        result = compile_source(source, stdin, run=not (args.no_run or args.run_native),
                                unoptimized_run=args.unoptimized_run)
        if args.artifacts:
            args.artifacts.mkdir(parents=True, exist_ok=True)
            for phase in PHASES:
                if phase == "output" and (args.no_run or args.run_native):
                    continue
                extension = "json" if isinstance(result[phase], dict) else "ll" if phase == "llvm" else "txt"
                content = json.dumps(result[phase], ensure_ascii=False, indent=2) if extension == "json" else result[phase]
                (args.artifacts / f"{phase}.{extension}").write_text(content, encoding="utf-8")
        if args.native:
            exe = native_build(result["llvm"], args.native)
            print(f"LLVM executable: {exe}", file=sys.stderr)
        for phase in args.show or (() if args.no_run or args.run_native else ("output",)):
            value = result[phase]
            if phase != "output":
                print(f"--- {phase} ---")
            print(json.dumps(value, ensure_ascii=False, indent=2) if isinstance(value, dict) else value,
                  end="" if phase == "output" else "\n")
        if args.run_native:
            if args.input:
                child = subprocess.run([str(exe)], input=stdin.encode("utf-8"), stdout=subprocess.PIPE)
                if args.artifacts:
                    (args.artifacts / "output.txt").write_bytes(child.stdout)
                sys.stdout.flush()
                sys.stdout.buffer.write(child.stdout)
                return child.returncode
            return subprocess.run([str(exe)]).returncode
        if result["runtime_error"]:
            print(result["runtime_error"], file=sys.stderr)
            return 3
        return 0
    except (SadaError, OSError, UnicodeError, RuntimeError) as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
