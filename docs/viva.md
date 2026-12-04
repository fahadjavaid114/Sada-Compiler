# Sada viva guide

Muhammad Saad · 23F-0613

Fahad Javaid · 23F-0683

```text
Sada source -> Flex tokens -> GNU Bison LALR parser -> AST
    -> scope aur type checks -> typed TAC -> CFG + DAG optimization
    -> LLVM IR -> LLVM optimizer aur native backend -> executable
                                  optimized TAC -> browser interpreter
```

## 1. Language aur architecture

[Language specification](language.md) mein token categories, types, formal BNF, precedence, associativity, ambiguity aur Chomsky classification hain. Viva mein `public/demo.sada` kholein. Function, input, array, nested if, switch aur teenon loops isi file mein hain.

## 2. Flex scanner

Asli rules [scanner.l](../frontend/scanner.l) mein hain. Flex input buffer ko chunks mein refill karta hai. `YY_USER_ACTION` har match par line aur column update karta hai. Token ka kind aur actual lexeme alag hote hain. `adad score = 20;` ka stream `ADAD("adad"), ID("score"), =, INT("20"), ;` hai.

```text
Identifier
q0 -- letter ya _ --> qID*
qID* -- letter, digit ya _ --> qID*

Number
q0 -- digit --> qInt* -- digit --> qInt*
qInt* -- . --> qDot -- digit --> qFloat* -- digit --> qFloat*
qInt* / qFloat* -- e/E --> qExp -- + ya - --> qSign
qExp / qSign -- digit --> qExpDigits* -- digit --> qExpDigits*

Operator
q0 -- > --> qGT* -- = --> qGE*
q0 -- < --> qLT* -- = --> qLE*

Quoted string
q0 -- opening quote --> qString -- closing quote --> qDone*
qString -- non-quote aur non-newline byte --> qString
qString -- backslash --> qEscape -- valid escape character --> qString
```

Asterisk accepting state ko show karta hai. Scanner unmatched character, kharab literal aur unterminated comment par line aur column deta hai. Comments dedicated Flex start condition use karte hain.

## 3. Syntax analysis

Production compiler GNU Bison ka **LALR(1)** shift-reduce parser use karta hai. Token shift hota hai. Jab stack par production ka RHS match ho aur lookahead reduction allow kare, action AST node banata hai aur nonterminal push hota hai. Build mein unresolved shift/reduce aur reduce/reduce conflicts errors hain. `build/parser.output` exact grammar ka automaton, states aur solved precedence actions deta hai.

`E → E + T | T` direct left-recursive hai. Recursive descent ke liye `E → T E_tail` aur `E_tail → + T E_tail | ε` karte hain. Parser loop accumulated AST ko left fold karta hai, is liye `a+b+c` ka result `(a+b)+c` hai. Left factoring ki misal `Atom → ID | ID [ Expr ] | ID ( Args )` ko `Atom → ID Suffix` aur `Suffix → [ Expr ] | ( Args ) | ε` karna hai. Sada keyword aur delimiter se statement ke alternatives bhi distinguish karta hai.

Brace-less grammar mein `if a if b s else t` ka else dono if se attach ho sakta hai. Sada braces ko mandatory rakhta hai. `agar (a) { agar (b) { likho(1); } warna { likho(2); } }` ka warna andar hai. Agar outer closing brace ke baad warna aaye to woh outer agar ka hai. `2 + 3 * 4` ka AST `+(2, *(3, 4))` hai. Bison precedence directives batati hain ke `*` shift ho, aur same binary precedence par left associativity reduction ko pehle rakhti hai.

| Demo | Table ka rule |
|---|---|
| Recursive descent | Har nonterminal ke liye predictive routine. `+` aur `*` alag loops mein. |
| LL(1) | `M[A,a]` mein rule jab `a ∈ FIRST(rhs)`. Nullable RHS par `FOLLOW(A)` bhi. |
| LR(0) | `closure` aur `goto` se dotted item sets. Completed rule par sab terminal columns mein reduction. |
| SLR(1) | Wohi LR(0) states. Reduction sirf `FOLLOW(lhs)` columns mein. |
| CLR(1) | Har item ka apna lookahead. Closure expansion mein `FIRST(beta lookahead)` use hota hai. |
| LALR(1) | CLR states jinke LR(0) cores same hain merge hote hain. Lookaheads union hote hain. |

Expression grammar ke liye `FIRST(E)=FIRST(T)=FIRST(F)={ (, id }`, `FOLLOW(E)={ ), $ }` aur `FOLLOW(T)={ +, ), $ }` hain. `M[E_tail,+]` mein `+ T E_tail` aur `M[E_tail,)]` mein empty rule hai. `S → C C, C → c C | d` ke LR(0) start state mein `S' → · S`, `S → · C C`, `C → · c C`, aur `C → · d` hain. `goto(I0,d)` completed item `C → d ·` deta hai. Demo states, ACTION, GOTO, conflicts aur exact shift-reduce steps print karta hai.

```text
python -m sada.parsing_demo rd
python -m sada.parsing_demo ll
python -m sada.parsing_demo lr0
python -m sada.parsing_demo slr
python -m sada.parsing_demo clr
python -m sada.parsing_demo lalr
python -m sada.parsing_demo lr0 --grammar slr
python -m sada.parsing_demo slr --grammar clr
python -m sada.parsing_demo lalr --grammar lr1-only
```

Aakhri teen commands intentionally conflict examples hain. `lalr --grammar lr1-only` aur `clr --grammar lr1-only` compare karein. Production grammar ke ilawa demos focus ke liye chhote teaching grammars use karte hain.

## 4. SDT, AST, DAG aur semantics

| Production | SDD attribute rule | SDT action |
|---|---|---|
| `Expr → Expr₁ + Expr₂` | `Expr.node = Bin("+", Expr₁.node, Expr₂.node)` | Bison semantic action RHS ke baad node attach karti hai. |
| `Decl → Type ID Init` | `Init.expected = Type.kind` aur `Init.scope = Decl.scope` | Child initializer lower aur type-check karo, phir current scope mein name bind karo. |
| `Statements → Statements₁ Stmt` | `Stmt.in = Statements₁.out`; `Statements.out = Stmt.out` | Pehle previous statements process karo, phir next dekhna. |

S-attributed example `2+3*4` mein leaves apni literal nodes synthesize karti hain. `*` pehle apna subtree synthesize karta hai, phir `+` root banta hai. L-attributed example `ashari x = 4;` mein type child `ashari` synthesize karta hai, expected type initializer ko inherited context se milti hai, literal ka actual attribute `adad` hai aur translation `cast 4` insert karti hai. Scope enter par nayi table push aur exit par pop hoti hai. Inner name lookup se pehle current table check hoti hai. Array element type scalar type ke barabar hoti hai. Scalar type equivalence exact built-in type identity hai. Conversion widening ke rule se alag check hoti hai.

Same `+` token `adad + adad` par LLVM `add` aur `ashari + ashari` par `fadd` select karta hai. Is se numeric operator overloading dikhayi ja sakti hai. User-defined overloads aur parametric polymorphism Sada grammar mein define nahin kiye gaye. Semantic checks use-before-declare, same-scope redeclaration, wrong arguments, wrong return type, missing return, array/index type aur duplicate cases report karte hain.

AST source structure ka tree hai. TAC optimizer basic block mein expression DAG banata hai. `a = x*2; b = x*2;` mein dono products same value-number node share karte hain jab operands ki reaching values same hon.

## 5. Three-address code

TAC operands either typed constant ya named slot/temporary hain. Function call ke TAC record mein target aur argument list hoti hai. Isse equivalent parameter transfer aur return ki value ek instruction record mein dikhayi jati hai. Variable declaration default value ya initializer se `mov` create karti hai.

| Source construct | TAC schema |
|---|---|
| Arithmetic | `t1 = * b, c`, phir `t2 = + a, t1` |
| If/else aur nested if | `jf test, warna`, then code, done par jump, else code, join label |
| Switch | Selector aik dafa, har literal ke saath equality, match par jump, default par fallback, common exit |
| For | Initializer, header/test, body, step, header par back-edge |
| While | Header par test, false exit, body, back-edge |
| Do-while | Body pehle, true par body ke shuru mein jump |
| Functions | Parameters bound, `call` result temp mein, `ret` caller ko |
| Array | `array`, initialized positions ke liye `store`, indexed `load` aur assignment `store` |
| Input/output | Typed `read` aur `print` |

## 6. Optimization

Leaders pehli instruction, har target label aur terminator ke baad wali instruction hain. Har block ka last jump aur possible fall-through CFG edges banate hain. DAG value numbering same expression ko reuse karti hai. Forward data flow copy/constant facts predecessor blocks se intersect karti hai. Constant folding pure constant operands evaluate karti hai. Constant branch simplification ke baad unreachable blocks hat-te hain. Backward liveness se unused pure assignments delete hoti hain. Natural loop CFG ka back-edge aur dominance se identify hota hai. Unique preheader ho to dependencies bahar define honay wali safe expressions ko wahan move kiya jata hai. Calls, I/O, array accesses aur potentially trapping arithmetic observable order preserve karte hain.

```text
python -m sada examples/optimization.sada --input examples/viva-input.txt --artifacts build/opt --show optimization output
python -m sada examples/optimization.sada --input examples/viva-input.txt --unoptimized-run
```

`build/opt/tac.txt` aur `optimized_tac.txt` compare karein. Dono par output `82` aur `189` hai. `cfg.txt`, `dag.txt` aur `optimization.json` se har transformation trace karein. Input `x` ki duplicate multiplication aik evaluation mein aati hai. `7+3` fold hota hai aur unused assignment delete hoti hai. False branch unreachable ho jati hai. Function `kaafi` mein `base*3` natural loop ke preheader mein ja sakta hai. Loop counter aur total loop ke andar rehte hain.

## 7. LLVM target aur register allocation

Sada target selection table `adad` ko `i64`, `ashari` ko `double`, `harf` ko `i8`, `matn` ko `ptr`, aur `bool` ko `i1` mein lower karti hai. Arithmetic instructions `add/sub/mul` aur `fadd/fsub/fmul/fdiv/frem` hain. Ordered comparison `icmp/fcmp`, branch `br`, array address `getelementptr`, memory `load/store`, aur function `call/ret` se banti hai. Runtime routines checked I/O, string equality, bounds aur integer division handle karti hain.

Target cost report ka educational weight `alloca=0`, `load/store=2`, `call=5`, `fmul=3`, `fdiv/frem=8`, aur baqi operation `1` hai. Yeh estimated instruction cost hai. Peephole safe, single-use compare ko branch ke seedhe SSA operand mein deta hai, temporary ka aik store aur reload bachata hai, aur native compare/branch selection ko seedha dependency deta hai. Target report same TAC ka cost is pass ke saath aur baghair dikhati hai.

TAC DAG ke common value nodes ko pehle hi single definition di jati hai. LLVM optimized IR se target SelectionDAG build aur machine instructions schedule karta hai. Sada ka target report named temporaries se LLVM virtual registers ka map deta hai. LLVM optimizer stack slots ko SSA values mein promote karta hai aur LLVM ka native backend live ranges ko architecture ke physical registers assign karta hai, zaroorat par stack spill karta hai. `program.opt.ll` mein SSA dekhein aur `program.s` mein `%rax`, `%rcx` ya target-specific register names. Physical register assignment architecture aur LLVM optimization pipeline ka result hai.

```text
python -m sada public/demo.sada --input examples/viva-input.txt --native build/native --run-native
```

`build/native/program.ll` project lowering, `program.opt.ll` LLVM optimization, `program.s` native assembly aur executable stage dikhati hai. Errors demo ke liye `examples/errors/` files se lexical, syntax aur semantic result dikhayein.
