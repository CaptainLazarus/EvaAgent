#include "compat.h"
#include <stdbool.h>
#include <stdio.h>

typedef unsigned short u16;
typedef unsigned int u32;
typedef unsigned long long u64;
static const char hex_asc[] = "0123456789abcdef";
static char hex_asc_hi(u8 x) { return hex_asc[x >> 4]; }
static char hex_asc_lo(u8 x) { return hex_asc[x & 15]; }
static int is_power_of_2(unsigned long x) { return x && !(x & (x - 1)); }
#define isascii(x) ((unsigned)(x) <= 127U)
#define isprint(x) ((unsigned)(x) >= 32U && (unsigned)(x) <= 126U)
/* Harness storage is 8-byte aligned, groups advance by their element size;
 * this direct-load replacement only models those aligned call contexts. */
#define get_unaligned(p) (*(p))
#include "extracted/hex_dump.inc"

int main(void) {
    union { u64 alignment[4]; u8 bytes[32]; } input;
    char output[128];
    Frama_C_make_unknown((char *)input.bytes, sizeof(input.bytes));
    Frama_C_make_unknown(output, sizeof(output));
    size_t length = Frama_C_size_t_interval(0, 32);
    size_t capacity = Frama_C_size_t_interval(0, 128);
    int row_size = Frama_C_interval(0, 40);
    int group_size = Frama_C_interval(-1, 10);
    bool ascii = Frama_C_interval(0, 1);
    int result = hex_dump_to_buffer(input.bytes, length, row_size, group_size,
                                    output, capacity, ascii);
    //@ assert formatted_length: 0 <= result && result <= 129;
    //@ assert terminated: capacity > 0 ==> (\exists integer k; 0 <= k < capacity && output[k] == 0);
    return 0;
}
