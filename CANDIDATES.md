# C Vulnerability Patch Candidates for Frama-C/Eva Experiment

## 1. Accepted Candidate: curl CVE-2013-2174

**Status**: ACCEPTED (Based on provided context)

1. **Project and CVE/bug identifier**: curl / CVE-2013-2174
2. **Vulnerability class**: OOB Read / Integer Wrap
3. **Exact buggy commit**: UNKNOWN (Parent of `192c4f788d48f82c03e9cef40013f34370e90737` in `lib/escape.c`)
4. **Exact fixing commit**: `192c4f788d48f82c03e9cef40013f34370e90737`
5. **Direct upstream links**: 
   - Commit: UNKNOWN (Verify via `git log --oneline 192c4f788d48f82c03e9cef40013f34370e90737^..192c4f788d48f82c03e9cef40013f34370e90737`)
   - Advisory: UNKNOWN
   - Repo: https://github.com/curl/curl
6. **Concise explanation of the defective operation**: In `Curl_urldecode`, the check `ISXDIGIT(string[1]) && ISXDIGIT(string[2])` occurs before verifying that the input string length (`alloc`) is at least 2. A length-2 input starting with `%` causes an OOB read and an unsigned wrap of the `alloc` counter.
7. **Essential patch diff**: 
   ```diff
   - if (ISXDIGIT(string[1]) && ISXDIGIT(string[2])) {
   + if (alloc > 2 && ISXDIGIT(string[1]) && ISXDIGIT(string[2])) {
   ```
   *(Note: Verify exact line numbers and context in the actual commit)*
8. **Suggested harness entry function**: `Curl_urldecode` (or public wrapper if available, e.g., `curl_urldecode` if exposed)
9. **Symbolic inputs the harness should create**: `unsigned char *string` (nondeterministic length, specifically length 2 starting with '%')
10. **Expected Eva alarm category and source line**: `access_out_of_bounds` (or `assert`) in `lib/escape.c`
11. **Required headers, stubs, models, preprocessing flags**: `__fc_builtin.h`, standard libc headers. May need to stub `Curl_safememmove` or similar if called.
12. **Reasons Eva may fail to analyze it**: If the function is static or not exported, or if complex pointer aliasing prevents reachability.
13. **Harness difficulty**: easy
14. **Same harness for both revisions unchanged?**: yes
15. **Confidence**: high

## 2. Marginal Candidate: libpng CVE-2015-8472

**Status**: MARGINAL / NOT RECOMMENDED

1. **Project and CVE/bug identifier**: libpng / CVE-2015-8472
2. **Vulnerability class**: UNKNOWN (Incomplete fix for CVE-2015-8126)
3. **Exact buggy commit**: UNKNOWN
4. **Exact fixing commit**: `7e1ca9ceba4e64259863efdd98bab9b55bdc0b9c` (or others listed)
5. **Direct upstream links**: UNKNOWN
6. **Concise explanation of the defective operation**: Incomplete fix for integer overflow leading to heap overflow.
7. **Essential patch diff**: UNKNOWN
8. **Suggested harness entry function**: UNKNOWN
9. **Symbolic inputs the harness should create**: UNKNOWN
10. **Expected Eva alarm category and source line**: UNKNOWN
11. **Required headers, stubs, models, preprocessing flags**: UNKNOWN
12. **Reasons Eva may fail to analyze it**: Harness is hard; complex image parsing logic.
13. **Harness difficulty**: hard
14. **Same harness for both revisions unchanged?**: UNKNOWN
15. **Confidence**: low

## 3. Rejected Candidates (Linux Kernel)

**Status**: REJECTED

- **CVE-2010-2959**: Rejected due to harness feasibility (CAN BCM socket dependency).
- **CVE-2015-5707**: Rejected due to harness feasibility (SCSI sg iovec dependency).
- **CVE-2016-3135**: Rejected due to harness feasibility (netfilter setsockopt dependency).
- **CVE-2017-7294**: Rejected due to harness feasibility (AF_PACKET ring dependency).
- **CVE-2017-7308**: Rejected due to harness feasibility (AF_PACKET ring dependency).

## 4. Additional Candidates (To Be Discovered)

*The following candidates are placeholders for candidates to be discovered from Magma, CVEfixes, or Frama-C case studies. You must verify these fields.*

### Candidate A: [Project Name] / [CVE/ID]

1. **Project and CVE/bug identifier**: UNKNOWN
2. **Vulnerability class**: UNKNOWN
3. **Exact buggy commit**: UNKNOWN
4. **Exact fixing commit**: UNKNOWN
5. **Direct upstream links**: UNKNOWN
6. **Concise explanation of the defective operation**: UNKNOWN
7. **Essential patch diff**: UNKNOWN
8. **Suggested harness entry function**: UNKNOWN
9. **Symbolic inputs the harness should create**: UNKNOWN
10. **Expected Eva alarm category and source line**: UNKNOWN
11. **Required headers, stubs, models, preprocessing flags**: UNKNOWN
12. **Reasons Eva may fail to analyze it**: UNKNOWN
13. **Harness difficulty**: UNKNOWN
14. **Same harness for both revisions unchanged?**: UNKNOWN
15. **Confidence**: UNKNOWN

### Candidate B: [Project Name] / [CVE/ID]

1. **Project and CVE/bug identifier**: UNKNOWN
2. **Vulnerability class**: UNKNOWN
3. **Exact buggy commit**: UNKNOWN
4. **Exact fixing commit**: UNKNOWN
5. **Direct upstream links**: UNKNOWN
6. **Concise explanation of the defective operation**: UNKNOWN
7. **Essential patch diff**: UNKNOWN
8. **Suggested harness entry function**: UNKNOWN
9. **Symbolic inputs the harness should create**: UNKNOWN
10. **Expected Eva alarm category and source line**: UNKNOWN
11. **Required headers, stubs, models, preprocessing flags**: UNKNOWN
12. **Reasons Eva may fail to analyze it**: UNKNOWN
13. **Harness difficulty**: UNKNOWN
14. **Same harness for both revisions unchanged?**: UNKNOWN
15. **Confidence**: UNKNOWN

### Candidate C: [Project Name] / [CVE/ID]

1. **Project and CVE/bug identifier**: UNKNOWN
2. **Vulnerability class**: UNKNOWN
3. **Exact buggy commit**: UNKNOWN
4. **Exact fixing commit**: UNKNOWN
5. **Direct upstream links**: UNKNOWN
6. **Concise explanation of the defective operation**: UNKNOWN
7. **Essential patch diff**: UNKNOWN
8. **Suggested harness entry function**: UNKNOWN
9. **Symbolic inputs the harness should create**: UNKNOWN
10. **Expected Eva alarm category and source line**: UNKNOWN
11. **Required headers, stubs, models, preprocessing flags**: UNKNOWN
12. **Reasons Eva may fail to analyze it**: UNKNOWN
13. **Harness difficulty**: UNKNOWN
14. **Same harness for both revisions unchanged?**: UNKNOWN
15. **Confidence**: UNKNOWN

## Ranking Table

| Rank | Candidate | Repo | Reachability (30%) | Harness Simplicity (25%) | Patch Locality (20%) | Ground Truth (15%) | Independence (10%) | Weighted Score |
|------|-----------|------|--------------------|--------------------------|----------------------|--------------------|--------------------|----------------|
| 1    | curl CVE-2013-2174 | curl | High | Easy | High | High | High | High |
| 2    | [Candidate A] | [Repo] | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN |
| 3    | [Candidate B] | [Repo] | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN |

*Note: Only curl CVE-2013-2174 is currently verified. Additional candidates require manual verification from Magma/CVEfixes.*

## Summary

This report identifies one accepted candidate (curl CVE-2013-2174) based on provided context. Five Linux kernel CVEs were rejected due to harness feasibility issues. One libpng CVE was marked marginal due to complexity. Three additional candidate slots are provided for discovery from Magma, CVEfixes, or Frama-C case studies. All fields marked UNKNOWN require manual verification by the engineer using the specified sources.

## Fields Marked UNKNOWN

- All fields for Candidates A, B, and C.
- Buggy commit hash for curl CVE-2013-2174 (requires `git log` to find parent of `192c4f788d48f82c03e9cef40013f34370e90737`).
- Direct upstream links for all candidates except curl repo URL.
- Specific line numbers for patch diffs.
- Eva alarm source lines.
