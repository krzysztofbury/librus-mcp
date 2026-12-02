# 1. The tool catalog budget is 256 KiB

Status: accepted (2026-12-01, librus-python-api#225)

## Context

`get_grade_detail` gives the whole grade comment that the grades list cuts
short. The API reads it on demand, one grade per call
([librus-python-api ADR 0001](https://github.com/krzysztofbury/librus-python-api/blob/main/docs/adr/0001-grade-comments-on-demand.md)).
As a separate tool it costs about 2.3 KB of catalog, mostly its own
`identity` and `observation` output schema. The default catalog was 133689
bytes against a 132 KiB (135168 byte) budget, so it did not fit. The other
choice was an opt-in flag on the two grade tools that fetched the full text
for shortened comments, which fit within about 500 bytes.

## Decision

The owner chose the separate tool and raised the default and all-feature
catalog budgets to 256 KiB each. `verify_wheel.py` and `test_native_stdio.py`
check the new bound; `measure_tools.py` measures both profiles against it.

## Why

- A tool that reads one grade is easier for an agent to choose and call than
  a flag that changes what a list tool requests.
- The old budget was this project's own context gate, not a protocol or SDK
  limit, so the owner can move it when a tool is worth its bytes.

## Consequences

- The default catalog is 136042 bytes for 33 tools and the all-feature one
  149383 bytes for 37, both well inside the budget.
- Every tool still costs context in each session. A new tool's bytes are
  still measured and recorded in NATIVE_TEST_PLAN.md; the budget is the upper
  bound, not a target.
