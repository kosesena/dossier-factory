# Finite maintainability sweep

Exact candidate c5f409a582b17aa3c9957c5e00a7b0e40a66a16a; one broad Stage4 sweep, after black-box expectations were frozen. Paths below are relative to stage-4/.

| Item | Observation |
|---|---|
| Structure | app/builds.py:19/34/66 keeps scheduling, gateway callbacks and commit boundaries separate; app/storage.py:77/86 owns durable writes; app/research/lineage.py and investors.py isolate new pure rules. Pass. |
| Naming | app/state.py:124 share, :129 admits, :137 settled_units and app/standing.py:19 corroborated_since describe their role; closure is distinct from per-build caps. Pass. |
| Duplication | app/history.py:68 build_effects is reused by live completion and temporal snapshot reconstruction. app/imported_fields.py:88 validates common version shape. This reduces drift, but common replay cannot replace boundary validation: F1 and F2 are requirement failures described in VERDICT.md. |
| Dead code / failure handling | Bounded changed-module inspection and TODO/FIXME/pass search found no confirmed dead-code issue. app/builds.py:60/78 logs unexpected failures; snapshot.py:272–280 provides the import backstop. No new functional finding from this sweep. This is not an exhaustive static analysis. |
| How to run | Dockerfile and dependencies built successfully; RUN.md:5–8 gives a working Docker invocation and :16 onward documents persistence/provider settings. Quality Q1: RUN.md:3 says “without Docker” immediately before the Docker command, which is confusing. Documentation-only; does not outweigh requirements. |

F1: imported_fields.py:101–102 only checks that origin is nonempty. F2: snapshot.py:197–208 checks batch ranges and references without checking the demonstrated impossible cost relationship. These are the two consolidated mandatory findings, not additional maintainability findings.
