/* Analysis harness compatibility definitions; not an upstream kernel header. */
#ifndef EVA_LINUX_COMPAT_H
#define EVA_LINUX_COMPAT_H
#include <stddef.h>
#include <limits.h>
#include "__fc_builtin.h"
typedef unsigned char u8;
typedef int (*cmp_func_t)(const void *, const void *);
#define unlikely(x) (x)
#define EINVAL 22

/* Functional model of x86-64 __fls: zero-based highest set bit, x != 0.
 * Replaces architecture-specific implementation, not the int_sqrt body. */
static unsigned long __fls(unsigned long x) {
    unsigned long position = 0;
    /* A 64-bit value needs at most 63 shifts. Keep this model's bookkeeping
       precise so its own widening does not dominate the kernel routine. */
    //@ loop unroll 64;
    while (x > 1) {
        x >>= 1;
        position++;
    }
    return position;
}
#endif
