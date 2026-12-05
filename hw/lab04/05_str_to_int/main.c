#include <stdio.h>
#include <string.h>
#include "str_to_int.h"

#define MAX_LEN 1000

/* Значения-«метки»: при ошибке str_to_int не должна менять *out. */
#define SENTINEL_A 0x5A5A5A5
#define SENTINEL_B (-0x3C3C3C3)

int main(void) {
    char line[MAX_LEN + 2];

    while (fgets(line, sizeof(line), stdin) != NULL) {
        size_t len = strlen(line);
        if (len > 0 && line[len - 1] == '\n') {
            line[--len] = '\0';
        }

        int a = SENTINEL_A, b = SENTINEL_B;
        int code = str_to_int(line, &a);
        int code2 = str_to_int(line, &b);

        if (code != code2) {
            printf("ERROR: different results for the same string\n");
        } else if (code == STI_OK) {
            printf("OK %d\n", a);
        } else if (code != STI_INVALID && code != STI_OVERFLOW) {
            printf("ERROR: unknown return code %d\n", code);
        } else if (a != SENTINEL_A || b != SENTINEL_B) {
            printf("ERROR: *out was modified on error\n");
        } else {
            printf(code == STI_INVALID ? "INVALID\n" : "OVERFLOW\n");
        }
    }
    return 0;
}
