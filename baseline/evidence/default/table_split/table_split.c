#include "__fc_builtin.h"

int main(void) {
    int t[4] = {0, 10, 20, 30};
    int i = Frama_C_interval(0, 2);
    //@ split i;
    int x = t[i];
    int y = t[i + 1];
    int difference = y - x;
    //@ assert difference == 10;
    //@ merge i;
    return 0;
}
