# PR03 host slice: M02 and M10

| Requirement | Verification | Status |
|---|---|---|
| M10 / E18 standard value layout | 21 distinct C++17 mirror layouts measured on Linux (size, alignment, offsets, array element stride); 11 negative mismatches; unknown layout/type controls | Host replay PASS; Apple SDK/MSL/runtime BLOCKED |
| M02 / E05–E06 arithmetic | 7 explicit full-surface nominal attachment-transfer inputs with independently supplied reference values | Host arithmetic PASS; independent scene images, GPU counters and performance BLOCKED |

Host compiler: g++ 14.2.0 on Linux x86_64. No Apple SDK, Apple hardware, render output, or physical bandwidth claims. E18, E05 and E06 remain incomplete. Address spaces, material permutations and parallel compute modules remain outstanding. Upstream foundation is a draft; this PR is stacked rather than meant to merge straight into main.
