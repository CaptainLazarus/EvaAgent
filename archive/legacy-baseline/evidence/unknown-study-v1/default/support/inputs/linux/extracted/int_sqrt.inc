/* SPDX-License-Identifier: GPL-2.0
 * Function bodies from Linux v6.12: lib/math/int_sqrt.c.
 * Compatibility changes recorded in extraction.json.
 * Original source, comments, and licensing retained in ../vendor/.
 */
/* Copyright (C) 2013 Davidlohr Bueso <davidlohr.bueso@hp.com> */
unsigned long int_sqrt(unsigned long x)
{
	unsigned long b, m, y = 0;

	if (x <= 1)
		return x;

	m = 1UL << (__fls(x) & ~1UL);
	while (m != 0) {
		b = y + m;
		y >>= 1;

		if (x >= b) {
			x -= b;
			y += m;
		}
		m >>= 2;
	}

	return y;
}
