#include "__fc_builtin.h"

int main(void) {
  int i = Frama_C_interval(0, 1);
  int j;
  if (i == 0) { j = 0; } else { j = 1; }
  //@ assert i == j;
  return 0;
}
