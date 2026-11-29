/* SPDX-License-Identifier: GPL-2.0-only */
#include "../compat.h"
#include "observed.inc"

int main(void) {
    /* Supported subset of callers: nonzero divisor below 2^31 and 1–32-bit
       precision. These are explicit input bounds, not inferred conclusions. */
    u32 divisor = Frama_C_unsigned_int_interval(1, 2147483647U);
    u8 precision = Frama_C_unsigned_char_interval(1, 32);
    struct reciprocal_value_adv result = reciprocal_value_adv(divisor, precision);
    //@ check shift_bounded: result.sh <= 31;
    //@ check exponent_bounded: result.exp <= 31;
    //@ check shift_vs_exponent: result.sh <= result.exp;
    return 0;
}
