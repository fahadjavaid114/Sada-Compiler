#ifndef SADA_TREE_H
#define SADA_TREE_H

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct Node {
    const char *tag;
    int line;
    int column;
    char *text;
    struct Node *first;
    struct Node *last;
    struct Node *next;
} Node;

Node *node(const char *tag, int line, int column, char *text);
Node *append(Node *parent, Node *child);
char *copy_text(const char *text);
void json_text(const char *text);
void diagnostic(const char *phase, int line, int column, const char *message);
extern Node *root;
extern int scanning_tokens;

#endif
