#include "compat.h"
#include "extracted/int_sqrt.inc"

int main(void) {
    /* Every unsigned 32-bit input, analyzed in the 64-bit unsigned-long implementation. */
    unsigned long input = Frama_C_unsigned_int_interval(0, UINT_MAX);
    unsigned long root = int_sqrt(input);
    /* ACSL mathematical multiplication: floor(sqrt(input)), not just a range. */
    //@ assert sqrt_correct: root * root <= input && input < (root + 1) * (root + 1);
    return 0;
}
