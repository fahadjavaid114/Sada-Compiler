/* Native I/O and checked operations used by the Sada LLVM module. */
#include <errno.h>
#include <inttypes.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void fail(int line, const char *message) {
    fprintf(stderr, "Runtime, line %d: %s\n", line, message);
    exit(3);
}

static void read_line(char text[4098], int line) {
    if (!fgets(text, 4098, stdin)) fail(line, "Input ki agli line chahiye");
    size_t length = strlen(text);
    if (length && text[length - 1] == '\n') {
        text[--length] = 0;
        if (length && text[length - 1] == '\r') text[--length] = 0;
    }
    if (length > 4095) fail(line, "Input ki line bohat lambi hai");
}

static char *trim(char *text) {
    const char *whitespace = " \t\r\v\f";
    text += strspn(text, whitespace);
    size_t length = strlen(text);
    while (length && strchr(whitespace, text[length - 1])) text[--length] = 0;
    return text;
}

int64_t sada_read_adad(int line) {
    char text[4098];
    char *end;
    read_line(text, line);
    char *start = trim(text);
    errno = 0;
    int64_t value = strtoll(start, &end, 10);
    if (errno || end == start || *end) fail(line, "Input ko adad mein nahin parh sakte");
    return value;
}

double sada_read_ashari(int line) {
    char text[4098];
    char *end;
    read_line(text, line);
    char *start = trim(text);
    double value = strtod(start, &end);
    if (end == start || *end || !isfinite(value) || strspn(start, "0123456789.+-eE") != strlen(start))
        fail(line, "Input ko ashari mein nahin parh sakte");
    return value;
}

uint8_t sada_read_harf(int line) {
    char text[4098];
    read_line(text, line);
    if (strlen(text) != 1 || (unsigned char)text[0] > 127)
        fail(line, "Input ko harf mein nahin parh sakte");
    return (uint8_t)text[0];
}

const char *sada_read_matn(int line) {
    char text[4098];
    read_line(text, line);
    char *result = malloc(strlen(text) + 1);
    if (!result) fail(line, "Yaad-dasht kam hai");
    return strcpy(result, text);
}

uint8_t sada_read_bool(int line) {
    char text[4098];
    read_line(text, line);
    char *value = trim(text);
    if (!strcmp(value, "sach")) return 1;
    if (!strcmp(value, "jhoot")) return 0;
    fail(line, "Input ko bool mein nahin parh sakte");
    return 0;
}

void sada_print_adad(int64_t value) { printf("%" PRId64 "\n", value); }
void sada_print_ashari(double value) {
    if (isnan(value)) puts("nan");
    else printf("%.15g\n", value);
}
void sada_print_harf(uint8_t value) { putchar(value); putchar('\n'); }
void sada_print_matn(const char *value) { puts(value ? value : ""); }
void sada_print_bool(uint8_t value) { puts(value ? "sach" : "jhoot"); }

uint8_t sada_equal(const char *left, const char *right) {
    return strcmp(left ? left : "", right ? right : "") == 0;
}

int64_t sada_bounds(int64_t index, int64_t size, int line) {
    if (index < 0 || index >= size) {
        char message[100];
        snprintf(message, sizeof message, "Array index %" PRId64 " range se bahar hai (size %" PRId64 ")", index, size);
        fail(line, message);
    }
    return index;
}

int64_t sada_div(int64_t left, int64_t right, int line) {
    if (!right) fail(line, "Zero se divide nahin kar sakte");
    if (left == INT64_MIN && right == -1) return INT64_MIN;
    return left / right;
}

int64_t sada_rem(int64_t left, int64_t right, int line) {
    if (!right) fail(line, "Zero se divide nahin kar sakte");
    if (left == INT64_MIN && right == -1) return 0;
    return left % right;
}

void sada_float_check(double right, int line) {
    if (right == 0.0) fail(line, "Zero se divide nahin kar sakte");
}
