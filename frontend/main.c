#include "tree.h"
#include "parser.h"

#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

Node *root;
int scanning_tokens;
int yylex(void);

static void *allocate(size_t bytes) {
    void *memory = calloc(1, bytes);
    if (!memory) diagnostic("Front end", 1, 1, "Yaad-dasht kam hai");
    return memory;
}

Node *node(const char *tag, int line, int column, char *text) {
    Node *result = allocate(sizeof *result);
    result->tag = tag;
    result->line = line;
    result->column = column;
    result->text = text;
    return result;
}

Node *append(Node *parent, Node *child) {
    if (parent->last) parent->last->next = child;
    else parent->first = child;
    parent->last = child;
    return parent;
}

char *copy_text(const char *text) {
    char *result = allocate(strlen(text) + 1);
    return strcpy(result, text);
}

void json_text(const char *text) {
    if (!text) {
        fputs("null", stdout);
        return;
    }
    putchar('"');
    for (const unsigned char *p = (const unsigned char *)text; *p; ++p) {
        if (*p == '"' || *p == '\\') printf("\\%c", *p);
        else if (*p < 32) printf("\\u%04x", (unsigned)*p);
        else putchar(*p);
    }
    putchar('"');
}

static void write_tree(Node *item) {
    putchar('[');
    json_text(item->tag);
    printf(",%d,%d,", item->line, item->column);
    json_text(item->text);
    for (Node *child = item->first; child; child = child->next) {
        putchar(',');
        write_tree(child);
    }
    putchar(']');
}

void diagnostic(const char *phase, int line, int column, const char *message) {
    fprintf(stderr, "%s, line %d, column %d: %s\n", phase, line, column, message);
    exit(2);
}

int main(int argc, char **argv) {
#ifdef _WIN32
    _setmode(_fileno(stdin), _O_BINARY);
#endif
    scanning_tokens = argc == 2 && strcmp(argv[1], "--tokens") == 0;
    if (scanning_tokens) {
        while (yylex()) {}
    } else {
        if (yyparse() != 0) return 2;
        write_tree(root);
        putchar('\n');
    }
    return 0;
}
