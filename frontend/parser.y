%code requires {
#include "tree.h"
}
%code {
int yylex(void);
static void yyerror(const char *message) {
    diagnostic("Syntax", yylloc.first_line, yylloc.first_column, message);
}
#define AT(loc) (loc).first_line, (loc).first_column
#define MAKE(tag, loc) node(tag, AT(loc), NULL)
#define VALUE(tag, loc, text) node(tag, AT(loc), text)
#define ONE(tag, loc, a) append(MAKE(tag, loc), a)
#define TWO(tag, loc, a, b) append(ONE(tag, loc, a), b)
#define THREE(tag, loc, a, b, c) append(TWO(tag, loc, a, b), c)
#define BIN(op, loc, a, b) append(append(VALUE("bin", loc, op), a), b)
}
%define parse.error detailed
%define parse.lac full
%locations
%union { char *text; Node *tree; }
%token <text> ID "naam" INT "integer" FLOAT "float" CHAR "character" STRING "string"
%token ADAD "adad" ASHARI "ashari" HARF "harf" MATN "matn" BOOL "bool"
%token SACH "sach" JHOOT "jhoot" AGAR "agar" WARNA "warna"
%token CHUNO "chuno" CASE "case" DEFAULT "default"
%token GIN "gin" JABTAK "jabtak" KARO "karo" KAAM "kaam" WAPAS "wapas"
%token PARHO "parho" LIKHO "likho" AUR "aur" YA "ya" NAHIN "nahin"
%token LE "<=" GE ">=" EQ "==" NE "!="
%type <tree> program items function params param_list param type block statements statement
%type <tree> decl assign lvalue call args expr_list atom literal expr cases default_part
%type <tree> for_init for_test for_step decl_init array_init else_part case_value
%left YA
%left AUR
%left EQ NE
%left '<' '>' LE GE
%left '+' '-'
%left '*' '/' '%'
%precedence NAHIN UMINUS
%%
program: items { root = $$ = $1; };
items: %empty { $$ = MAKE("program", @$); }
     | items function { $$ = append($1, $2); }
     | items statement { $$ = append($1, $2); };
function: KAAM type ID '(' params ')' block
    { $$ = append(append(append(VALUE("fn", @3, $3), $2), $5), $7); };
params: %empty { $$ = MAKE("params", @$); } | param_list { $$ = $1; };
param_list: param { $$ = ONE("params", @1, $1); }
          | param_list ',' param { $$ = append($1, $3); };
param: type ID { $$ = append(VALUE("param", @2, $2), $1); };
type: ADAD { $$ = VALUE("type", @1, "adad"); }
    | ASHARI { $$ = VALUE("type", @1, "ashari"); }
    | HARF { $$ = VALUE("type", @1, "harf"); }
    | MATN { $$ = VALUE("type", @1, "matn"); }
    | BOOL { $$ = VALUE("type", @1, "bool"); };
block: '{' statements '}' { $$ = $2; $$->line = @1.first_line; $$->column = @1.first_column; };
statements: %empty { $$ = MAKE("block", @$); }
          | statements statement { $$ = append($1, $2); };
statement: decl ';' { $$ = $1; }
         | assign ';' { $$ = $1; }
         | call ';' { $$ = ONE("discard", @1, $1); }
         | block { $$ = $1; }
         | AGAR '(' expr ')' block else_part { $$ = THREE("if", @1, $3, $5, $6); }
         | CHUNO '(' expr ')' '{' cases default_part '}' { $$ = THREE("switch", @1, $3, $6, $7); }
         | JABTAK '(' expr ')' block { $$ = TWO("while", @1, $3, $5); }
         | KARO block JABTAK '(' expr ')' ';' { $$ = TWO("do", @1, $2, $5); }
         | GIN '(' for_init ';' for_test ';' for_step ')' block
            { $$ = append(THREE("for", @1, $3, $5, $7), $9); }
         | WAPAS expr ';' { $$ = ONE("return", @1, $2); }
         | PARHO '(' lvalue ')' ';' { $$ = ONE("read", @1, $3); }
         | LIKHO '(' expr ')' ';' { $$ = ONE("print", @1, $3); };
else_part: %empty { $$ = MAKE("empty", @$); } | WARNA block { $$ = $2; };
cases: %empty { $$ = MAKE("cases", @$); }
     | cases CASE case_value ':' statements { $$ = append($1, TWO("case", @2, $3, $5)); };
case_value: literal { $$ = $1; }
          | '-' INT { $$ = append(VALUE("un", @1, "-"), VALUE("int", @2, $2)); };
default_part: %empty { $$ = MAKE("empty", @$); }
            | DEFAULT ':' statements { $$ = $3; };
for_init: %empty { $$ = MAKE("empty", @$); } | decl { $$ = $1; } | assign { $$ = $1; };
for_test: %empty { $$ = VALUE("bool", @$, "sach"); } | expr { $$ = $1; };
for_step: %empty { $$ = MAKE("empty", @$); } | assign { $$ = $1; };
decl: type ID decl_init { $$ = append(append(VALUE("decl", @2, $2), $1), $3); }
    | type ID '[' INT ']' array_init
      { $$ = append(append(append(VALUE("array", @2, $2), $1), VALUE("int", @4, $4)), $6); };
decl_init: %empty { $$ = MAKE("empty", @$); } | '=' expr { $$ = $2; };
array_init: %empty { $$ = MAKE("args", @$); } | '=' '[' expr_list ']' { $$ = $3; };
assign: lvalue '=' expr { $$ = TWO("assign", @2, $1, $3); };
lvalue: ID { $$ = VALUE("var", @1, $1); }
      | ID '[' expr ']' { $$ = append(VALUE("index", @1, $1), $3); };
call: ID '(' args ')' { $$ = append(VALUE("call", @1, $1), $3); };
args: %empty { $$ = MAKE("args", @$); } | expr_list { $$ = $1; };
expr_list: expr { $$ = ONE("args", @1, $1); }
         | expr_list ',' expr { $$ = append($1, $3); };
literal: INT { $$ = VALUE("int", @1, $1); }
       | FLOAT { $$ = VALUE("float", @1, $1); }
       | CHAR { $$ = VALUE("char", @1, $1); }
       | STRING { $$ = VALUE("string", @1, $1); }
       | SACH { $$ = VALUE("bool", @1, "sach"); }
       | JHOOT { $$ = VALUE("bool", @1, "jhoot"); };
atom: literal { $$ = $1; }
    | lvalue { $$ = $1; }
    | call { $$ = $1; }
    | '(' expr ')' { $$ = $2; };
expr: atom { $$ = $1; }
    | '-' expr %prec UMINUS { $$ = append(VALUE("un", @1, "-"), $2); }
    | NAHIN expr { $$ = append(VALUE("un", @1, "nahin"), $2); }
    | expr '+' expr { $$ = BIN("+", @2, $1, $3); }
    | expr '-' expr { $$ = BIN("-", @2, $1, $3); }
    | expr '*' expr { $$ = BIN("*", @2, $1, $3); }
    | expr '/' expr { $$ = BIN("/", @2, $1, $3); }
    | expr '%' expr { $$ = BIN("%", @2, $1, $3); }
    | expr '<' expr { $$ = BIN("<", @2, $1, $3); }
    | expr '>' expr { $$ = BIN(">", @2, $1, $3); }
    | expr LE expr { $$ = BIN("<=", @2, $1, $3); }
    | expr GE expr { $$ = BIN(">=", @2, $1, $3); }
    | expr EQ expr { $$ = BIN("==", @2, $1, $3); }
    | expr NE expr { $$ = BIN("!=", @2, $1, $3); }
    | expr AUR expr { $$ = BIN("aur", @2, $1, $3); }
    | expr YA expr { $$ = BIN("ya", @2, $1, $3); };
%%
