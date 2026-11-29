#include "../compat.h"
#include "../extracted/bsearch.inc"

static int compare_int(const void *key, const void *element) {
    int a = *(const int *)key;
    int b = *(const int *)element;
    return (a > b) - (a < b);
}

int main(void) {
    const int table[32] = {
         0,  2,  4,  6,  8, 10, 12, 14,
        16, 18, 20, 22, 24, 26, 28, 30,
        32, 34, 36, 38, 40, 42, 44, 46,
        48, 50, 52, 54, 56, 58, 60, 62
    };
    size_t count = Frama_C_size_t_interval(0, 32);
    int key = Frama_C_interval(-2, 66);
    //@ split count;
 //@ split key;
    int *found = __inline_bsearch(&key, table, count, sizeof(int), compare_int);
    /* Sorted prefix, varied length, present and absent keys; callback reads
       and every pivot access are also subject to Eva's memory-safety checks. */
    //@ assert search_correct: (0 <= key && key < 2 * count && key % 2 == 0) ? (found != \null && *found == key) : found == \null;
    return 0;
}
