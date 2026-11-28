# Upstream codebase manifest

The working trees in this directory are intentionally ignored by the outer
EvaAgent repository. Clone or fetch them from their upstream repositories at
the exact revisions below.

## Official Frama-C evaluation subjects

The three selected codebases are downloaded together as a sparse checkout of
the official Frama-C open-source case studies:

- Repository: `https://git.frama-c.com/pub/open-source-case-studies.git`
- Revision: `4a852abb5661b35ea69d328fcdd50ba8764c6990`
- Local root: `codebases/frama-c-case-studies/`

| Codebase | Local directory | Eva setup |
| --- | --- | --- |
| jsmn (JSON parser) | `frama-c-case-studies/jsmn/` | `.frama-c/GNUmakefile` |
| mini-gmp (multiple-precision arithmetic) | `frama-c-case-studies/mini-gmp/` | `.frama-c/GNUmakefile` |
| libmodbus (Modbus library) | `frama-c-case-studies/libmodbus/` | `.frama-c/GNUmakefile` |

Reproduce the checkout from the EvaAgent repository root:

```bash
git clone --filter=blob:none --sparse https://git.frama-c.com/pub/open-source-case-studies.git codebases/frama-c-case-studies
git -C codebases/frama-c-case-studies sparse-checkout set jsmn mini-gmp libmodbus
git -C codebases/frama-c-case-studies checkout --detach 4a852abb5661b35ea69d328fcdd50ba8764c6990
```

The checkout retains the upstream root files, shared Makefiles, `path.mk`,
`summary.md`, and each selected project's sources, licenses, and analysis
harnesses. The Frama-C compiler submodule is not initialized. These are the
Frama-C-maintained case-study variants; consult the upstream README for source
modifications and modeling assumptions. Download completion does not establish
compatibility with EvaAgent's pinned Eva 33.0; analyses have not yet been run.

## Primary historical subjects

| Local role | Upstream | Revision |
| --- | --- | --- |
| curl 7.30.0 / CVE-2013-2174 candidate | `https://github.com/curl/curl.git` | `80d241046e404233537ff35efabb703a0668c7d5` |
| libpng 1.6.19 / CVE-2015-8472 candidate | `https://github.com/pnggroup/libpng.git` | `415d26805a38023a23583ec3687927c481945ba0` |
| Linux 3.11 historical checkout | `https://github.com/torvalds/linux.git` | `6e4664525b1db28f8c4e1130957f70a94c19213e` |

## Linux numerical bug/fix pairs

| CVE | Buggy revision | Fixed revision |
| --- | --- | --- |
| CVE-2010-2959 | `3e9e5a5921f4b7dc098a01d01e5972bebb36491e` | `5b75c4973ce779520b9d1e392483207d6f842cde` |
| CVE-2015-5707 | `8f7e885a4cc167f8b1931800fa1319772ae4b11d` | `451a2886b6bf90e2fb378f7c46c655450fb96e81` |
| CVE-2016-3135 | `f0716cd6eb89f769bff3b37120219720c994bb7e` | `d157bd761585605b7882935ffb86286919f62ea1` |
| CVE-2017-7294 | `53e16798b0864464c5444a204e1bb93ae246c429` | `e7e11f99564222d82f0ce84bd521e57d78a6b678` |
| CVE-2017-7308 | `8f1f7eeb22c16a197159cf7b35d1350695193ead` | `2b6867c2ce76c596676bec7d2d525af525fdc6e2` |

## Preserved exploratory checkouts

| Checkout | Upstream | Revision |
| --- | --- | --- |
| curl 7.30.0 duplicate originally named `curl-fixed` | `https://github.com/curl/curl.git` | `80d241046e404233537ff35efabb703a0668c7d5` |
| libpng 1.6.43 | `https://github.com/pnggroup/libpng.git` | `ed217e3e601d8e462f7fd1e04bed43ac42212429` |
| Linux 6.12 | `https://github.com/torvalds/linux.git` | `adc218676eef25575469234709c2d87185ca223a` |

The `curl-fixed` name is historical and misleading: curl 7.30.0 is vulnerable
to CVE-2013-2174. Do not treat that directory name as ground-truth status.
