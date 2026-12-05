# Sada Compiler

[Live compiler playground](https://sada-compiler.vercel.app)

CS 4031 · Compiler Construction · Semester Final Project

| Group member | Roll number |
|---|---|
| Muhammad Saad | 23F-0613 |
| Fahad Javaid | 23F-0683 |

Sada ek chhoti, statically typed programming language hai. Keywords Roman Urdu mein hain. Flex tokens banata hai, GNU Bison AST banata hai, aur Python semantic checks aur TAC optimization karta hai. LLVM backend isi optimized TAC se native machine code banata hai. Website isi compiler se phases dikhati hai aur optimized TAC bounded interpreter mein chalati hai.

## Setup

Python 3.11 ya upar, GNU Flex, GNU Bison 3.8 ya upar, aur ek C compiler chahiye.

- Windows par Flex/Bison ke liye MSYS2 ya WinFlexBison use karein. C compiler ke liye Clang, GCC ya Zig CC chal sakta hai. Agar naam PATH mein doosra ho to Flex, Bison aur C compiler ko PowerShell ke `$env:FLEX`, `$env:BISON`, aur `$env:CC` mein set karein. Zig CC ke saath Windows par `CC=zig cc -target x86_64-windows-gnu` aur `SADA_TARGET=x86_64-w64-windows-gnu` set karein. Windows LLVM triple aur linker ka ABI ek jaisa rakhein.
- Ubuntu/WSL par `sudo apt install flex bison clang` ke baad yeh commands project root se chalayein.
- Native LLVM phase ke liye `llvmlite` install karein. Web/API aur TAC interpreter Python standard library par chalte hain.

```text
python scripts/build_frontend.py
python -m pip install -r requirements-native.txt
```

`build/parser.output` Bison ka LALR state, transition aur precedence resolution report hai. Flex/Bison ke asli source `frontend/scanner.l` aur `frontend/parser.y` mein hain.

## Viva commands

```text
python -m sada public/demo.sada --input examples/viva-input.txt
python -m sada public/demo.sada --input examples/viva-input.txt --artifacts build/viva --native build/native --run-native
python -m sada examples/optimization.sada --input examples/viva-input.txt --show optimization cfg dag target output
python -m unittest discover -s tests -v
```

Demo ka expected output

```text
Eligible
A
81
245.5
0
```

Native command `program.ll`, `program.opt.ll`, `program.s`, object file aur executable banati hai. Linux executable `build/native/program` aur Windows executable `build/native/program.exe` hota hai. `--unoptimized-run` original TAC ko chalata hai aur `--no-run` sirf compilation dikhata hai.

- [Language specification aur formal BNF](docs/language.md)
- [Har phase ka implementation aur viva guide](docs/viva.md)
- [Vercel aur custom domain ki tayyari](docs/deployment.md)
- [Tools aur references ki acknowledgments](docs/acknowledgments.md)

## Website locally

```text
python -m sada.serve
```

Terminal par `Sada online:` ke baad jo URL aaye, browser mein woh kholein. Port 8080 unavailable ho to launcher available port use karega. Seedha available port choose karne ke liye `python -m sada.serve --port 0` chalayein. Demo load ho jayega. Input har value ke liye alag line par dein.
