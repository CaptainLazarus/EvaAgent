/* SPDX-License-Identifier: GPL-2.0
 * Function bodies from Linux v6.12: include/linux/bsearch.h.
 * Compatibility changes recorded in extraction.json.
 * Original source, comments, and licensing retained in ../vendor/.
 */
void *__inline_bsearch(const void *key, const void *base, size_t num, size_t size, cmp_func_t cmp)
{
	const char *pivot;
	int result;

	//@ dynamic_split num;
 while (num > 0) {
		pivot = (const char *)base + (num >> 1) * size;
		//@ check pivot_valid: \valid_read(pivot + (0 .. size - 1));
 result = cmp(key, pivot);

		if (result == 0)
			return (void *)pivot;

		if (result > 0) {
			base = pivot + size;
			num--;
		}
		num >>= 1;
	}

	return NULL;
}
