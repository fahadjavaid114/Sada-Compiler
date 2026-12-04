"""LLVM verification, optimization, machine code generation, and linking."""

import os
from pathlib import Path
import shlex
import shutil
import subprocess

from sada.compiler import ROOT
from sada.tac import SadaError


def native_build(ir, directory):
    try:
        from llvmlite import binding as llvm
    except ImportError as exc:
        raise SadaError("Native LLVM build ke liye python -m pip install -r requirements-native.txt chalayein.") from exc

    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    llvm.initialize_native_target()
    llvm.initialize_native_asmprinter()
    triple = os.environ.get("SADA_TARGET", llvm.get_default_triple())
    machine = llvm.Target.from_triple(triple).create_target_machine(
        opt=2, reloc="pic", codemodel="default"
    )
    module = llvm.parse_assembly(ir)
    module.triple = triple
    module.data_layout = str(machine.target_data)
    module.verify()
    (directory / "program.ll").write_text(str(module), encoding="utf-8")

    options = llvm.create_pipeline_tuning_options(speed_level=2)
    with llvm.create_pass_builder(machine, options) as builder:
        with builder.getModulePassManager() as manager:
            manager.run(module, builder)
    module.verify()
    (directory / "program.opt.ll").write_text(str(module), encoding="utf-8")
    (directory / "program.s").write_text(machine.emit_assembly(module), encoding="utf-8")
    obj = directory / ("program.obj" if os.name == "nt" else "program.o")
    obj.write_bytes(machine.emit_object(module))
    executable = directory / ("program.exe" if os.name == "nt" else "program")

    configured = os.environ.get("CC")
    if configured:
        command = [configured] if Path(configured).is_file() else shlex.split(configured)
    else:
        cc = shutil.which("clang") or shutil.which("gcc") or shutil.which("cc")
        if not cc:
            raise SadaError(f"LLVM files {directory} mein hain. Native link ke liye CC ya clang/gcc PATH mein chahiye.")
        command = [cc]
    args = [*command, str(obj), str(ROOT / "runtime" / "runtime.c"), "-O2", "-o", str(executable)]
    if os.name != "nt":
        args.append("-lm")
    try:
        subprocess.run(args, check=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        raise SadaError(f"Native link fail hua. LLVM files {directory} mein hain.") from exc
    return executable
