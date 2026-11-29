/* SPDX-License-Identifier: GPL-2.0-only
 * Function bodies from Linux v6.12: lib/hexdump.c.
 * Compatibility changes recorded in extraction.json.
 * Original source, comments, and licensing retained in ../vendor/.
 */
int hex_to_bin(unsigned char ch)
{
	//@ split ch < '0';
 //@ split ch <= '9';
 //@ split ch < 'A';
 //@ split ch <= 'F';
 //@ split ch < 'a';
 //@ split ch <= 'f';
 unsigned char cu = ch & 0xdf;
	return -1 +
		((ch - '0' +  1) & (unsigned)((ch - '9' - 1) & ('0' - 1 - ch)) >> 8) +
		((cu - 'A' + 11) & (unsigned)((cu - 'F' - 1) & ('A' - 1 - cu)) >> 8);
}

int hex2bin(u8 *dst, const char *src, size_t count)
{
	while (count--) {
		int hi, lo;

		hi = hex_to_bin(*src++);
		if (unlikely(hi < 0))
			return -EINVAL;
		lo = hex_to_bin(*src++);
		if (unlikely(lo < 0))
			return -EINVAL;

		*dst++ = (hi << 4) | lo;
	}
	return 0;
}
