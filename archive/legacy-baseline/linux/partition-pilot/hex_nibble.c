#include "../compat.h"
#include "../extracted/hex2bin.inc"
int main(void) {
 unsigned char ch = Frama_C_unsigned_char_interval(0, 255);
 
 //@ split ch >> 4;
 int result = hex_to_bin(ch);
 //@ assert bounded: -1 <= result && result <= 15;
 return 0;
}
