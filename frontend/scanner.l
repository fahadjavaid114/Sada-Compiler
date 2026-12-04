%option noyywrap nounput noinput never-interactive
%x COMMENT
%{
#include "tree.h"
#include "parser.h"

static int line = 1;
static int column = 1;
static int comment_line;
static int comment_column;

static void locate(const char *text, int length) {
    yylloc.first_line = line;
    yylloc.first_column = column;
    for (int i = 0; i < length; ++i) {
        if (text[i] == '\n') { ++line; column = 1; }
        else ++column;
    }
    yylloc.last_line = line;
    yylloc.last_column = column;
}

static void token(const char *kind, const char *text) {
    if (!scanning_tokens) return;
    putchar('[');
    json_text(kind);
    putchar(',');
    json_text(text);
    printf(",%d,%d]\n", yylloc.first_line, yylloc.first_column);
}
#define YY_USER_ACTION locate(yytext, yyleng);
#define EMIT(kind) do { token(#kind, yytext); return kind; } while (0)
#define TEXT(kind) do { if (!scanning_tokens) yylval.text = copy_text(yytext); EMIT(kind); } while (0)
#define BAD(message) diagnostic("Lexical", yylloc.first_line, yylloc.first_column, message)
%}
DIGIT   [0-9]
EXP     [eE][+-]?{DIGIT}+
IDENT   [A-Za-z_][A-Za-z_0-9]*
ESC     \\[\\\"'nrt]
%%
[ \t\r\n]+               { }
"//"[^\r\n]*             { }
"/*"                     { comment_line = yylloc.first_line; comment_column = yylloc.first_column; BEGIN(COMMENT); }
<COMMENT>"*/"            { BEGIN(INITIAL); }
<COMMENT>[^*\n]+         { }
<COMMENT>[*\n]           { }
<COMMENT><<EOF>>         { diagnostic("Lexical", comment_line, comment_column, "Comment band nahin hua"); }
"adad"                   { EMIT(ADAD); }
"ashari"                 { EMIT(ASHARI); }
"harf"                   { EMIT(HARF); }
"matn"                   { EMIT(MATN); }
"bool"                   { EMIT(BOOL); }
"sach"                   { EMIT(SACH); }
"jhoot"                  { EMIT(JHOOT); }
"agar"                   { EMIT(AGAR); }
"warna"                  { EMIT(WARNA); }
"chuno"                  { EMIT(CHUNO); }
"case"                   { EMIT(CASE); }
"default"                { EMIT(DEFAULT); }
"gin"                    { EMIT(GIN); }
"jabtak"                 { EMIT(JABTAK); }
"karo"                   { EMIT(KARO); }
"kaam"                   { EMIT(KAAM); }
"wapas"                  { EMIT(WAPAS); }
"parho"                  { EMIT(PARHO); }
"likho"                  { EMIT(LIKHO); }
"aur"                    { EMIT(AUR); }
"ya"                     { EMIT(YA); }
"nahin"                  { EMIT(NAHIN); }
"<="                     { EMIT(LE); }
">="                     { EMIT(GE); }
"=="                     { EMIT(EQ); }
"!="                     { EMIT(NE); }
{DIGIT}+"."{DIGIT}+{EXP}?|{DIGIT}+{EXP} { TEXT(FLOAT); }
{DIGIT}+{IDENT}          { BAD("Number ke baad delimiter chahiye"); }
{DIGIT}+                 { TEXT(INT); }
\"([^"\\\r\n]|{ESC})*\"  { TEXT(STRING); }
\'([^'\\\r\n]|{ESC})\'   { TEXT(CHAR); }
[\"']                    { BAD("String ya harf literal durust nahin"); }
{IDENT}                  { TEXT(ID); }
[+\-*/%<>=(){}\[\],;:]    { token(yytext, yytext); return (unsigned char)yytext[0]; }
<<EOF>>                  { locate("", 0); return 0; }
.                        { BAD("Yeh character pehchana nahin gaya"); }
%%
