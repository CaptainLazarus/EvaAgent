#include "__fc_builtin.h"

int main(void) {
    int divisor = Frama_C_interval(0, 1);
    return 10 / divisor;
}
