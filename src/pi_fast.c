#include <arb.h>
#include <flint/flint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <limits.h>

static void fail(const char *msg) {
    fprintf(stderr, "%s\n", msg);
    exit(2);
}

int main(int argc, char **argv) {
    if (argc != 3) {
        fprintf(stderr, "usage: %s DECIMAL_DIGITS OUTPUT_FILE\n", argv[0]);
        return 2;
    }
    char *end = NULL;
    errno = 0;
    unsigned long digits = strtoul(argv[1], &end, 10);
    if (errno || !end || *end || digits < 1 || digits > (unsigned long)((LONG_MAX - 128) / 4))
        fail("digits exceed the supported numeric range");

    /* Include the integer digit '3' and add guard precision. */
    slong decimal_digits = (slong) digits + 1;
    slong prec = (slong) ((double) decimal_digits * 3.32192809488736234787) + 128;
    arb_t pi;
    arb_init(pi);
    arb_const_pi(pi, prec);

    /* Require substantially more internal accuracy than the requested output. */
    if (arb_rel_accuracy_bits(pi) < prec - 32) {
        arb_clear(pi);
        flint_cleanup();
        fail("Arb did not reach the requested internal accuracy");
    }

    /* decimal_digits is the total significant-digit count: '3' plus the requested decimals. */
    char *s = arb_get_str(pi, decimal_digits, ARB_STR_NO_RADIUS);
    if (!s) {
        arb_clear(pi);
        flint_cleanup();
        fail("failed to format pi");
    }
    FILE *f = fopen(argv[2], "w");
    if (!f) {
        fprintf(stderr, "cannot open output: %s\n", strerror(errno));
        flint_free(s);
        arb_clear(pi);
        flint_cleanup();
        return 2;
    }
    fprintf(f, "%s\n", s);
    if (fclose(f) != 0) fail("failed to close output file");
    flint_free(s);
    arb_clear(pi);
    flint_cleanup();
    return 0;
}
