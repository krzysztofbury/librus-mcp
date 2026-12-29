# Escalation policy

Read by the `approver` role. A pull request that matches any item below goes
to the owner instead of merging on its own. The `retro` role proposes changes
to this file as pull requests; add what should have reached the owner, relax
what the owner keeps waving through, and give the reason in the PR.

## Always escalate

- Agent rules: `.agents/**`, `AGENTS.md`, `CLAUDE.md` and `.github/**`. Agent
  rules and the policy that gates merges do not change without the owner.
  Exception: a `.agents/audit-baseline.json` whose counts only go down does
  not escalate (the `approver` skill's standing exception on audit baselines);
  one that raises a count or adds a file does.
- Anything that writes to Librus or changes what the school sees: sending
  (`src/librus_mcp/send_tools.py`, `src/librus_mcp/send_schemas.py`), the
  send enablement switch and send history, opening a received message (it
  marks it read for the sender) and the `mark_read_consent` feature
  (`src/librus_mcp/message_tools.py`), and notification acknowledgement
  (`src/librus_mcp/notification_tools.py`). Sends are never retried on their
  own.
- Credentials, logins and transport security: `src/librus_mcp/config.py`,
  `src/librus_mcp/windows_config.py`, `src/librus_mcp/context_key.py`, the
  HTTP transport and its bearer token (`src/librus_mcp/http_transport.py`),
  and per-login isolation in `src/librus_mcp/runtime.py`.
- School and children's data on disk or in output: attachment downloads
  (`src/librus_mcp/attachment_tools.py`), stored state and its migration
  (`src/librus_mcp/legacy_state.py`, `src/librus_mcp/migration.py`), and any
  diagnostic or log channel (`LIBRUS_MCP_LOG_OPERATIONS`,
  `LIBRUS_MCP_DIAGNOSE_FAILURES`, error results); fixtures stay synthetic.
- The public MCP contract: tool names, descriptions, input and output
  schemas, annotations and resources (`src/librus_mcp/server.py`,
  `src/librus_mcp/*_schemas.py`, `src/librus_mcp/schemas.py`,
  `src/librus_mcp/read_tools.py`, `src/librus_mcp/school_history_tools.py`,
  `src/librus_mcp/resources.py`), `MCP_CONTRACT.md`, catalog budgets, and the
  `check_tools` allowlist (`src/librus_mcp/check_tools.py`). Additive changes
  escalate too: hosts cache the catalog.
- Release and publishing: `DISTRIBUTION.md`, `server.json` (MCP Registry),
  `mcpb/**` (desktop bundle), `scripts/build_mcpb.py`,
  `release_verification/**`, `Dockerfile`, `.dockerignore`, version bumps,
  tags and GitHub Releases (they start publication to PyPI, GHCR and the
  registry).
- CI: `.github/**`, `.pre-commit-config.yaml`, `.secrets.baseline`.
- Dependencies: `pyproject.toml`, `uv.lock`, `.github/dependabot.yml`, and
  above all the `librus-python-api` pin.
- The Claude plugin: `plugin/**`, `.claude-plugin/**`, and the script and test
  the exception below relies on (`scripts/build_plugin.py`,
  `tests_native/test_plugin.py`).
- Board config for both Librus repositories: `.agents/cos.json` here also
  drives `krzysztofbury/librus-python-api`.
- Legal and policy copy: `PRIVACY.md`, `SECURITY.md`, `LICENSE`,
  `LICENSE_REVIEW.md`, and the safety boundaries in `SPEC.md`.
- Anything that needs a live Librus run (`scripts/qualify_native.py`, a
  manual check against a real login); the PR merges only after the owner
  authorizes that run and its operation scope.

## Exception: plugin re-pin

A pull request that only re-pins the Claude plugin to a release the owner
already approved merges without a new question (#227). For it alone, the items
on `DISTRIBUTION.md`, version bumps, dependencies and the Claude plugin above
do not apply. Every condition must hold; if one fails or cannot be checked,
escalate. Check condition 1 before running anything from the head: `uv run`
installs and runs whatever the head contains.

1. **Files.** It changes nothing outside this list:
   - `plugin/pyproject.toml` and `plugin/uv.lock`;
   - `plugin/.claude-plugin/plugin.json`, the `version` line only. CI cannot
     see an edit to its other fields, so read this diff;
   - `CHANGELOG.md`, `DISTRIBUTION.md` and `NATIVE_TEST_PLAN.md`, only as
     condition 2 allows.
2. **Release records.** These three files only gain lines; a removed or
   changed line escalates. The added lines are only:
   - `CHANGELOG.md`: the entry about this re-pin under `[Unreleased]`, with
     its `### Changed` heading if missing;
   - `DISTRIBUTION.md`: results of the checks run after publishing this
     version, under "Verified and not verified";
   - `NATIVE_TEST_PLAN.md`: this version's "release live check" section.

   A new or reworded step, rule, promise or instruction is not a record.
3. **Script output.** The `Lint, test, and build` and `Claude plugin files`
   CI jobs passed on the head being approved. The first runs
   `tests_native/test_plugin.py`, which compares the three plugin files with
   what `scripts/build_plugin.py` writes for that version. The second runs the
   same comparison and, unlike the first, restores no uv cache from earlier
   runs. Another test module could switch that test off, so also run
   `uv run python scripts/build_plugin.py --check` on that head, with the
   release tag fetched; it must pass.
4. **Published.** `gh release view vX.Y.Z --json isDraft,isPrerelease,publishedAt`
   shows a published release of this repository, neither a draft nor a
   prerelease, and X.Y.Z is newer than the version `main` pins.
5. **Approved.** An `Owner:` comment in this repository or in
   `librus-python-api` approves publishing that version: it names the version,
   or stands on its release pull request or on the issue it ships. Its author
   is the repository owner's account (`user.login` is `krzysztofbury`); anyone
   can comment on a public repository. A go to prepare a release, or the
   approval of the publish job alone, is not enough. Link the comment in the
   `APPROVE`.
6. **Reviews.** `reviewer` and `security-auditor` (for the lock) passed on the
   same head as the approval. A `VERDICT:` comment counts only when its author
   is the repository owner's account (`user.login` is `krzysztofbury`), as in
   condition 5.

This covers no release pull request, tag, publication or other dependency
update.

## May merge without the owner

When review passed, CI is green and nothing under "Always escalate" applies:

- Fixes in result presentation (`src/librus_mcp/presentation.py`) and
  internal refactors that leave the catalog byte-identical, as measured by
  `release_verification/measure_tools.py`.
- `librus-mcp doctor`, `inspect-page` and other offline CLI fixes
  (`src/librus_mcp/cli.py`, `src/librus_mcp/doctor.py`) with tests.
- Tests with synthetic fixtures (`tests_native/**`) and docs other than the
  ones listed above (`README.md` setup steps are a contract: escalate when
  they change).
