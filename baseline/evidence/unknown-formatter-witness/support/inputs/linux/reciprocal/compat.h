/* SPDX-License-Identifier: GPL-2.0-only */
/* Standalone numeric models, not the complete kernel environment. */
#include "kernel_helpers.h"
#include <stdbool.h>
typedef unsigned int u32;
typedef unsigned long long u64;
#define U32_MAX UINT_MAX
struct reciprocal_value_adv { u32 m; u8 sh, exp; bool is_wide_m; };
static int fls(u32 x) { return x ? (int)__fls(x) + 1 : 0; }
/* All uses here discard do_div's remainder. Its quotient is unsigned division. */
#define do_div(n, d) ((n) /= (u32)(d))
/* WARN's return is unused. Omit logging; do not assume its condition false. */
#define WARN(condition, ...) ((void)(condition))
