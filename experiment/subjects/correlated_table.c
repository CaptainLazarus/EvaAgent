#include "__fc_builtin.h"

/* Synthetic pilot for correlation loss across two array reads. */
int main(void) {
    int table[4] = {0, 10, 20, 30};
    int i = Frama_C_interval(0, 2);
    if (i < 3) {
        int x = table[i];
        int y = table[i + 1];
        int difference = y - x;
        //@ assert correlated_difference: difference == 10;
    }
    return 0;
}
