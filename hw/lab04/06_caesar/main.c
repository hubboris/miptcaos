#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "caesar.h"

#define MAX_LEN 1000

static int usage(const char *prog) {
    fprintf(stderr, "Usage: %s encrypt|decrypt <shift>\n", prog);
    return 1;
}

int main(int argc, char **argv) {
    if (argc != 3) {
        return usage(argv[0]);
    }

    int decrypt;
    if (strcmp(argv[1], "encrypt") == 0) {
        decrypt = 0;
    } else if (strcmp(argv[1], "decrypt") == 0) {
        decrypt = 1;
    } else {
        return usage(argv[0]);
    }

    char *end;
    errno = 0;
    long value = strtol(argv[2], &end, 10);
    if (argv[2][0] == '\0' || *end != '\0' || errno == ERANGE ||
        value < INT_MIN || value > INT_MAX) {
        return usage(argv[0]);
    }
    int k = (int)value;

    char line[MAX_LEN + 2];
    while (fgets(line, sizeof(line), stdin) != NULL) {
        size_t len = strlen(line);
        if (len > 0 && line[len - 1] == '\n') {
            line[--len] = '\0';
        }

        if (decrypt) {
            caesar_decrypt(line, k);
        } else {
            caesar_encrypt(line, k);
        }
        printf("%s\n", line);
    }
    return 0;
}
