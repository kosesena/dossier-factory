# Reviewer corrections and boundaries

- The existing 20-case origin import table was refined before execution: `www.example.test` can be emitted by one-prefix normalization of `www.www.example.test` and must be accepted unchanged. Added uppercase-IPv6 rejection before mutation execution, alongside the lowercase positive, to cover the changed validator's separate IPv6 branch. R3-PLAN.md records this S15 coverage gap.
- A progress update inferred that --all had completed stages1–3 from the presence of report files. Inspecting their state showed stage3 was still running. Only final completed reports determine the verdict; no test result is inferred from a file's presence.
- The malformed-URL driver uses a fake provider gateway with the real candidate engine, not actual network requests or measured provider consumption. HTTP host persistence cases and batch arrival barriers are separately labelled actual observations.
- No candidate tests ran on withdrawn R2. Builder reports on earlier heads are not independent review results.
