# Acknowledgments

- [Flex](https://github.com/westes/flex) se scanner ka generated C code banta hai.
- [GNU Bison](https://www.gnu.org/software/bison/manual/) YACC-compatible parser generator hai. Bison production actions, location tracking, LALR parsing aur state report use kiye gaye.
- [LLVM](https://llvm.org/docs/LangRef.html) target IR ki definition, IR verification, optimization, instruction selection aur native code generation deta hai.
- [llvmlite](https://llvmlite.readthedocs.io/) Python se LLVM ko call karta hai.
- [Python](https://docs.python.org/3/) compiler ke mid-end, tools, tests aur web API ke liye use hua. [Zig](https://ziglang.org/) ka C compiler local Windows verification ke liye use hua. Flex aur Bison ki local binaries [MSYS2](https://www.msys2.org/) se li gayin.
- [Vercel](https://vercel.com/docs/functions/runtimes/python) website aur Python function ki intended hosting hai. Editor browser ke HTML, CSS aur JavaScript se bana hai.
- OpenAI Codex ki madad se implementation, documentation aur tests tayyar kiye gaye. Parsing demos mein standard textbook grammars use huay aur algorithms Python mein implement kiye gaye. Background reference [Compilers: Principles, Techniques, and Tools, Second Edition](https://www.pearson.com/en-us/subject-catalog/p/compilers-principles-techniques-and-tools/P200000003440).
