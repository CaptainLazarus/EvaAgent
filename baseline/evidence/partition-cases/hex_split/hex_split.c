/* SPDX-License-Identifier: GPL-2.0-only */
#include "../compat.h"
#include "hex_split.inc"
int main(void) {
    unsigned char ch = Frama_C_unsigned_char_interval(0, 255);
    int result = hex_to_bin(ch);
    //@ check bounded: -1 <= result && result <= 15;
    return 0;
}
