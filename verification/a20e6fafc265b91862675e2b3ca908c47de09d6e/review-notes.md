# R6 execution notes

Candidate SHA a20e6fafc265b91862675e2b3ca908c47de09d6e; clean detached clone; Dockerfile-built image. Tests use Python3.12/WebRouter0.17.0 inside the image, real HTTP/WebRouter, local controlled providers on an internal Docker network, dummy key. All actual service containers limited to2CPU/3GiB. No live requests. Tests serialized against each other and harness.

Sample orchestration initially attempted reset before the new service was listening; this produced client connection-refused before any sample build. Saved sample-output-startup-race.txt. The driver was corrected to wait for /health (60-second bound, wait_health.py added to run_sample.py), and the sample was rerun against the now-ready unchanged service. This is a reviewer startup race, not a product failure; the service is allowed non-ready state before health. Saved sample-r6.json is the complete rerun,792 checks.

Boundary sensitivity is intentionally broken: only `_ends_with_line_break` is replaced in memory on a separate same-image service with the previous LF-only rule. Actual candidate CR control passes first. Fault case produces unknown CEO at32units and two failing independent checks. The candidate clone remains untouched. Boundary-fault JSON must not be counted as candidate failure.

Frozen workload and cost boundary retained:12 sample companies epoch0, sorted domains, fresh fixture/mock log per build, every charged attempt from external logs, independent expected support sets corrected for static_text in R1. No provider rerun for baseline; R2's pinned A/B/C/D results reused. Metric is a local proxy, not an official score.
