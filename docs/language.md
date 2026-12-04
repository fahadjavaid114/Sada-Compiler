# Sada language specification

Sada ka program UTF-8 plain text hai. Statements source order mein chalte hain. Top-level par functions aur executable statements dono likhe ja sakte hain. Compiler pehle saare function signatures jama karta hai. Function body ki local scope main ke variables se alag hai. Nested blocks ki apni lexical scope hai. Andar ka naam bahar ka naam shadow kar sakta hai. Aik scope mein dobara wahi naam declare karne par semantic error aata hai.

## Tokens aur literals

| Kism | Pattern ya misal |
|---|---|
| Identifier | `[A-Za-z_][A-Za-z_0-9]*`, case-sensitive |
| Integer | `[0-9]+`, sign unary operator hai |
| Float | `[0-9]+\.[0-9]+([eE][+-]?[0-9]+)?` ya `[0-9]+[eE][+-]?[0-9]+` |
| Character | Aik single-quoted ASCII character, misal `'A'` |
| String | Double quotes mein UTF-8 matn, misal `"Assalam o alaikum"` |
| Boolean | `sach`, `jhoot` |
| Delimiters | `( ) { } [ ] , ; :` |
| Comments | `//` line ke end tak, `/* … */` pehle closing delimiter tak |
| Operators | `+ - * / % < > <= >= == != = aur ya nahin` |

Escape sequences mein backslash, dono quotes, newline, carriage return aur tab shamil hain. Scanner longest match leta hai. Equal-length matches mein keyword rules identifiers se pehle hain. Is liye `agar` keyword aur `agar2` identifier hai. Baqi reserved words `adad ashari harf matn bool agar warna chuno case default gin jabtak karo kaam wapas parho likho` hain. `aur ya nahin sach jhoot` bhi reserved hain. Tabs source column mein aik character count hote hain. UTF-8 matn mein scanner byte columns deta hai.

## Types aur behavior

| Type | Representation | Default |
|---|---|---|
| `adad` | Signed 64-bit integer. Add, subtract, multiply aur unary negation 64-bit par wrap karte hain. | `0` |
| `ashari` | IEEE 754 binary64. Source float literals finite hon. | `0.0` |
| `harf` | Aik ASCII character | ASCII 0 |
| `matn` | Immutable UTF-8 string | Khali string |
| `bool` | Boolean | `jhoot` |

Integer division zero ki taraf truncate karti hai aur remainder ka sign dividend se aata hai. Integer aur float division/remainder mein zero divisor runtime error hai. `adad` se `ashari` implicit widening hoti hai. Do numeric operands mein float ho to doosra operand bhi float ho jata hai. Integers aur floats dono par arithmetic operators available hain. `==` aur `!=` same type values aur mixed numeric values par use hote hain. Ordered comparisons numbers aur characters par hain. Conditions aur logical operands `bool` chahte hain. `aur` aur `ya` short-circuit karte hain.

Arrays fixed-size, homogeneous aur zero-indexed hain. Declaration mein size 1 se 1024 tak integer literal hai. Chhoti initializer list ke baad bachi values default se fill hoti hain. Array element read aur write par bounds check hota hai. Array name standalone value ki tarah pass nahin hota. Functions scalar parameters by value lete hain, recursive calls support karte hain, aur scalar `wapas` dete hain. Har possible function path par return chahiye. Compiler is check ke liye loops ko conservative tareeqay se dekhta hai. Function names unique hain. Variables aur functions ke alag namespaces hain.

`chuno` expression aik dafa evaluate hota hai. Integer, character, string aur boolean cases supported hain. Case literals selector ki type se match karte hain aur unique hote hain. Match hone wala case apne block ke baad switch se bahar nikalta hai. Optional `default` aakhir mein aata hai. `gin` mein initializer, test aur step optional hain. Khali test `sach` ke barabar hai. `karo` body kam az kam aik dafa chalti hai. For initializer ka naam condition, body aur step ki scope mein rehta hai.

`parho` aik input line scalar ya array element mein store karta hai. Text line ki spaces preserve hoti hain. Boolean input `sach` ya `jhoot` hai. `likho` expression ki value ke baad newline likhta hai. Function arguments, binary operands aur array initializer expressions left-to-right evaluate hote hain.

## Formal BNF

Terminals quotes mein hain. `ID`, `INT`, `FLOAT`, `CHAR` aur `STRING` scanner token classes hain. `ε` khali production hai.

```bnf
<program> ::= <items>
<items> ::= ε | <items> <function> | <items> <statement>
<function> ::= "kaam" <type> ID "(" <params> ")" <block>
<params> ::= ε | <param-list>
<param-list> ::= <param> | <param-list> "," <param>
<param> ::= <type> ID
<type> ::= "adad" | "ashari" | "harf" | "matn" | "bool"

<block> ::= "{" <statements> "}"
<statements> ::= ε | <statements> <statement>
<statement> ::= <declaration> ";" | <assignment> ";" | <call> ";" | <block>
              | "agar" "(" <expr> ")" <block> <else>
              | "chuno" "(" <expr> ")" "{" <cases> <default> "}"
              | "jabtak" "(" <expr> ")" <block>
              | "karo" <block> "jabtak" "(" <expr> ")" ";"
              | "gin" "(" <for-init> ";" <for-test> ";" <for-step> ")" <block>
              | "wapas" <expr> ";"
              | "parho" "(" <lvalue> ")" ";"
              | "likho" "(" <expr> ")" ";"
<else> ::= ε | "warna" <block>
<cases> ::= ε | <cases> "case" <case-value> ":" <statements>
<case-value> ::= <literal> | "-" INT
<default> ::= ε | "default" ":" <statements>
<for-init> ::= ε | <declaration> | <assignment>
<for-test> ::= ε | <expr>
<for-step> ::= ε | <assignment>

<declaration> ::= <type> ID <decl-init>
                | <type> ID "[" INT "]" <array-init>
<decl-init> ::= ε | "=" <expr>
<array-init> ::= ε | "=" "[" <expr-list> "]"
<assignment> ::= <lvalue> "=" <expr>
<lvalue> ::= ID | ID "[" <expr> "]"
<call> ::= ID "(" <args> ")"
<args> ::= ε | <expr-list>
<expr-list> ::= <expr> | <expr-list> "," <expr>
<literal> ::= INT | FLOAT | CHAR | STRING | "sach" | "jhoot"

<expr> ::= <or>
<or> ::= <or> "ya" <and> | <and>
<and> ::= <and> "aur" <eq> | <eq>
<eq> ::= <eq> <eq-op> <rel> | <rel>
<eq-op> ::= "==" | "!="
<rel> ::= <rel> <rel-op> <sum> | <sum>
<rel-op> ::= "<" | "<=" | ">" | ">="
<sum> ::= <sum> <sum-op> <term> | <term>
<sum-op> ::= "+" | "-"
<term> ::= <term> <term-op> <unary> | <unary>
<term-op> ::= "*" | "/" | "%"
<unary> ::= "-" <unary> | "nahin" <unary> | <atom>
<atom> ::= <literal> | <lvalue> | <call> | "(" <expr> ")"
```

Precedence sab se kam `ya` ki hai, phir `aur`, equality, ordered relations, sum, product aur sab se upar unary operators. Binary groups left-associative hain. Unary chaining right-nested hai. `=` assignment statement mein hai. Parser ka Bison grammar flat expression productions aur equivalent precedence directives use karta hai. Mandatory braces ki wajah se nested `agar` mein `warna` ka block boundary se link clear rehta hai.

Grammar Chomsky hierarchy mein Type 2 (context-free) hai. Har production ke left par aik nonterminal hai. Unbounded balanced parentheses aur blocks scanner ke regular token rules se express nahin hote. Scope, matching types, valid array size aur function returns production se aage semantic checks hain.
