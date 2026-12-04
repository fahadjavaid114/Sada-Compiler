"""Common pipeline for the CLI, tests and the web endpoint."""

import json
import os
from pathlib import Path
import subprocess

from sada.llvm_target import Emitter
from sada.optimizer import cfg_listing, optimize
from sada.semantic import lower
from sada.tac import SadaError, listing
from sada.vm import execute

ROOT = Path(__file__).resolve().parents[1]
MAX_SOURCE = 16_384
MAX_INPUT = 16_384


def frontend_path():
    requested = os.environ.get("SADA_FRONTEND")
    if requested:
        return Path(requested).resolve()
    name = "sada-front.exe" if os.name == "nt" else "sada-front"
    for candidate in (ROOT / "sada" / "bin" / name, ROOT / "build" / name):
        if candidate.is_file():
            return candidate
    raise SadaError("Flex/Bison front end chahiye. Pehle python scripts/build_frontend.py chalayein.")


def frontend(source, *, tokens=False):
    data = source.encode("utf-8")
    if "\x00" in source:
        raise SadaError("Lexical: Source mein NUL allowed nahin")
    if len(data) > MAX_SOURCE:
        raise SadaError(f"Source {MAX_SOURCE} bytes se chhota rakhein")
    try:
        path = frontend_path()
        args = [str(path), "--tokens"] if tokens else [str(path)]
        result = subprocess.run(args, input=data, capture_output=True, timeout=4)
    except subprocess.TimeoutExpired as exc:
        raise SadaError("Front end ki waqt ki had poori ho gayi") from exc
    except OSError as exc:
        raise SadaError("Flex/Bison front end start nahin hua") from exc
    if result.returncode:
        diagnostic = result.stderr.decode("utf-8", errors="replace").strip()
        raise SadaError(diagnostic or f"Front end band hua (status {result.returncode})")
    output = result.stdout.decode("utf-8")
    try:
        return [json.loads(row) for row in output.splitlines()] if tokens else json.loads(output)
    except RecursionError as exc:
        raise SadaError("Syntax: Program ki nesting bohat zyada hai") from exc


def ast_listing(tree):
    heading = f"{tree[0]}" + (f" {tree[3]}" if tree[3] is not None else "")
    return "\n".join([f"{heading} [{tree[1]}:{tree[2]}]"] + [
        "\n".join("  " + line for line in ast_listing(child).splitlines()) for child in tree[4:]
    ])


def compile_source(source, stdin="", *, run=True, unoptimized_run=False):
    if "\x00" in stdin or len(stdin.encode("utf-8")) > MAX_INPUT:
        raise SadaError(f"Input {MAX_INPUT} bytes tak aur NUL ke baghair rakhein")
    try:
        tokens = frontend(source, tokens=True)
        tree = frontend(source)
        raw = lower(tree)
        optimized, stats, dags = optimize(raw)
        ast = ast_listing(tree)
    except RecursionError as exc:
        raise SadaError("Syntax: Program ki nesting bohat zyada hai") from exc
    llvm, target = Emitter().emit(optimized)
    _, baseline = Emitter(fuse=False).emit(optimized)
    target["cost_before_target_peephole"] = baseline["estimated_cost"]
    output = ""
    runtime_error = None
    if run:
        try:
            output = execute(raw if unoptimized_run else optimized, stdin)
        except SadaError as exc:
            runtime_error = str(exc)
    return {
        "tokens": "\n".join(f"{line}:{column:<3} {kind:<12} {lexeme}" for kind, lexeme, line, column in tokens),
        "ast": ast,
        "tac": listing(raw),
        "optimized_tac": listing(optimized),
        "cfg": cfg_listing(optimized),
        "dag": dags,
        "optimization": {
            "original_instructions": sum(len(fn.code) for fn in raw.values()),
            "optimized_instructions": sum(len(fn.code) for fn in optimized.values()),
            "passes": stats,
        },
        "llvm": llvm,
        "target": target,
        "output": output,
        "runtime_error": runtime_error,
    }
