#include <flint/flint.h>
#include <flint/fmpz.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static double now_seconds(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec / 1e9;
}

int main(int argc, char **argv) {
    if (argc != 3) {
        fprintf(stderr, "usage: %s BITS REPETITIONS\\n", argv[0]);
        return 2;
    }
    char *end1 = NULL, *end2 = NULL;
    unsigned long bits = strtoul(argv[1], &end1, 10);
    unsigned long reps = strtoul(argv[2], &end2, 10);
    if (!end1 || *end1 || !end2 || *end2 || bits < 1024 || reps < 1) {
        fprintf(stderr, "invalid benchmark parameters\\n");
        return 2;
    }

    flint_rand_t rng;
    flint_randinit(rng);
    fmpz_t a, b, c;
    fmpz_init(a); fmpz_init(b); fmpz_init(c);
    fmpz_randbits(a, rng, bits);
    fmpz_randbits(b, rng, bits);

    double start = now_seconds();
    for (unsigned long i = 0; i < reps; ++i)
        fmpz_mul(c, a, b);
    double elapsed = now_seconds() - start;

    printf("FLINT fmpz_mul: operand_bits=%lu repetitions=%lu total_seconds=%.6f seconds_per_multiply=%.6f result_bits=%ld\\n",
           bits, reps, elapsed, elapsed / reps, fmpz_bits(c));
    fmpz_clear(a); fmpz_clear(b); fmpz_clear(c);
    flint_randclear(rng);
    flint_cleanup();
    return 0;
}
