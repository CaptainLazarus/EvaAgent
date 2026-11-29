#include "__fc_builtin.h"

int main(void) {
    int x = Frama_C_interval(0, 10);
    int y = x + 2;
    //@ assert 2 <= y && y <= 12;
    return 0;
}
