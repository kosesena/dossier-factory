# Focused R3 changed-code inspection

Candidate b7b0aaeef157b338b7d6df322785da72dab35d55. The broad stage-4 structure/naming/duplication/dead-code/run-documentation sweep is reused from R1, where it was completed. This is the required review of changed paths, not a second broad gate.

- Structure: research/lineage.py:25 centralizes usable URL-host derivation; research/build.py:172 filters before classification. The controlled malformed URL and HTTP origin persistence drivers exercise this boundary.
- Naming: snapshot.py:199 `_batch_builds` and state.Batch.researched express first-build ownership; snapshot.py:220 checks the domain subset before lookup. A single validator computes the batch sum.
- Duplication: origins.py:24 separately recognizes URL-host strings. Its IPv6 branch bypasses the lowercase constraint applied in the ordinary-host branch, causing F5. The actual engine emits lowercase IPv6, independently checked. This breaks D4-10/11 and §10, so is a mandatory finding rather than a style note.
- Persistence: storage.py:85 writes every running spend delta through one transactional `_write` path; storage.py:98 deletes finished running rows with settled records. Current kill and mid-batch import checks cover this changed relationship.
- Dead code/run instructions: product removed recorded_origin; no candidate reference remains. The old builder diagnostic calling it is not a current product failure. RUN.md:3's inherited Docker wording Q1 remains a carried documentation-only note as directed. No web/dependency change; R1 visual/layout evidence is reusable, with current build-starting UI regressions.

Finite inspection finds no additional mandatory failure beyond measured F5; this is not a claim of exhaustive source correctness.
