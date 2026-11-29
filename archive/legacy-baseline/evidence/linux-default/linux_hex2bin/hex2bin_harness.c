#include "compat.h"
#include "extracted/hex2bin.inc"

int main(void) {
    char source[32];
    u8 destination[16] = {0};
    Frama_C_make_unknown(source, sizeof(source));
    size_t count = Frama_C_size_t_interval(0, 16);
    int result = hex2bin(destination, source, count);
    //@ assert return_code: result == 0 || result == -EINVAL;
    /* Observe a byte only after success, avoiding any reliance on partially
       written output when parsing fails. No input characters are constrained. */
    if (result == 0 && count > 0) {
        int high = hex_to_bin((unsigned char)source[0]);
        int low = hex_to_bin((unsigned char)source[1]);
        //@ assert first_byte: 0 <= high && high <= 15 && 0 <= low && low <= 15 && destination[0] == 16 * high + low;
    }
    return 0;
}
