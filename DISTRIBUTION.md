# Distribution

librus-mcp always runs on a machine its user controls. It is distributed as a
PyPI package, a container image, an MCP Bundle, an MCP Registry listing that
points at those three, and a Claude plugin. There is deliberately no hosted endpoint: a third party
would then hold Librus passwords and children's school data. Self-hosting over
HTTP on the user's own Docker host is supported; see README.md.

## Channels

| Channel | What users get | Credentials |
| --- | --- | --- |
| PyPI `librus-mcp` | `uvx --python 3.14 librus-mcp==X --config FILE` over stdio | configuration file, `LIBRUS_ACCOUNTS`, or `LIBRUS_USERNAME` and `LIBRUS_PASSWORD` |
| Image `ghcr.io/krzysztofbury/librus-mcp:X` | stdio by default; self-hosted HTTP with `--transport http` | the same, plus `LIBRUS_MCP_TOKEN` or `LIBRUS_MCP_TOKEN_FILE` for HTTP |
| MCP Bundle `librus-mcp-X.mcpb` | one-click install in apps that support bundles | the app's settings form (login and password marked sensitive) |
| MCP Registry `io.github.krzysztofbury/librus-mcp` | discovery and install in registry clients and aggregators | the client asks for the environment variables |
| Claude plugin `plugin/` | `/plugin install librus-mcp --marketplace krzysztofbury/librus-mcp` in Claude Code; not in Anthropic's directory, which lists it only from a Verified organization | Claude Code's plugin settings (login and password marked sensitive) |

## Release steps

`librus-python-api` follows the same steps in its `RELEASE.md` (with an optional
manual tag-qualification run for release candidates or platform-risky changes).
When a release of both is needed, publish that library first, then pin it here.

1. Merge the release preparation PR after CI passes on its exact head and on
   `main`. The macOS job runs on pull requests only, so a release's macOS
   evidence is the merged PR's run (#207). A pull request that changes only
   `plugin/**`, `.agents/**`, `AGENTS.md`, `DISTRIBUTION.md`,
   `NATIVE_TEST_PLAN.md` or `CHANGELOG.md` uses no Mac: its `Installed wheel
   (macos-latest)` check passes on Linux without testing anything, so it is no
   macOS evidence (#226). A release PR changes `pyproject.toml` and always gets
   the Mac. A patch release of a single reviewed fix may carry its version bump
   in the fix pull request, which saves a review and CI round
   (librus-python-api#258). `main` requires signed
   commits: commit with GPG (`commit.gpgsign`) and check the PR head before replacing anything,
   `gh api repos/OWNER/REPO/commits/SHA --jq .commit.verification.verified`.
   Only if it is `false`, recreate the same tree as one signed commit with the
   GraphQL `createCommitOnBranch` mutation (GitHub signs it; a REST
   `git/commits` call is not signed), confirm the trees match and close the
   unsigned PR in its favour.
2. Create an annotated immutable tag at the intended merged commit. Push it and
   confirm the remote tag points to that commit. Never replace an uploaded tag.
3. Run the read-only live check, which a release request from the owner covers.
   Nothing is published until it passes. With the tag checked out and its lock on
   the published API, run
   `uv run python scripts/qualify_native.py --live --phase PHASE --config FILE`
   for each phase: `academic`, `communication`, `homework_history` and `v21`. It
   runs locally, never in CI. A failure blocks the release; fix it in a new
   version. Completed lessons reporting `VIEW_DISABLED` are expected on the
   owner's logins and make the script exit 1, so read each status in its report,
   not only the exit code.
4. Publish the GitHub Release, which starts publication:
   `gh release create vX.Y.Z --verify-tag --title "X.Y.Z - Summary" --notes-file FILE`.
   The summary is a few words from the changelog entry; the notes are that entry
   and the live check summary. Add `--prerelease` for a release candidate.
5. Inspect that run's tag, commit and results, then approve the publish job.
   `publish.yml` then runs as described below and attaches the wheel, sdist,
   `SHA256SUMS` and bundle to the release.
6. Check what users get, as in "Verified and not verified" below. Add those
   checks and the live counts to the GitHub Release notes at once
   (`gh release edit vX.Y.Z --notes-file FILE`), and record them in this file
   and `NATIVE_TEST_PLAN.md` in the next change merged to `main`, the next
   release pull request at the latest. Never open a pull request only for
   these records: it ships nothing and costs another CI cycle.
7. Once the release is on PyPI, re-pin the Claude plugin:
   `uv run python scripts/build_plugin.py X.Y.Z`, which reads the closure
   from the tag's `uv.lock`, then merge it in a pull request. Plugin
   installs from the marketplace follow `main`. The plugin is not listed in
   Anthropic's directory and its submission is on hold (see "The Claude
   plugin"), so a release has no developer portal step.

## How a release publishes them

`publish.yml` runs on a published GitHub Release:

1. `verify` checks that `server.json`, the README marker
   `<!-- mcp-name: io.github.krzysztofbury/librus-mcp -->` and the Dockerfile
   label `io.modelcontextprotocol.server.name` match the version and name
   (`release_verification/verify_release.py`), runs every gate, builds the
   wheel and sdist, then builds the bundle around that wheel
   (`scripts/build_mcpb.py`) and runs it as a host would
   (`release_verification/verify_mcpb.py`).
2. `publish` uploads the wheel and sdist to PyPI after `pypi` environment approval.
3. `image` builds the Dockerfile with the verified wheel as its `verified`
   build context, so the image installs exactly the published wheel, and runs
   `release_verification/verify_image.py` (ownership label, version, no
   excluded source, stdio with a read-only multi-login file, HTTP refusing a
   request without the token or with an unlisted Host and serving one with
   it). It then pushes amd64 and arm64 images tagged with the version, and
   `latest` when this is the newest release, pulls the pushed image and runs
   the same verification on it, and starts the arm64 image under QEMU.
4. `registry` attaches the wheel, sdist, `SHA256SUMS` and bundle to the GitHub
   Release, waits until PyPI serves
   the version, adds the bundle with its SHA-256 to `server.json`, and publishes
   it with a Sigstore-verified `mcp-publisher` using GitHub OIDC. No secret is
   needed: the `io.github.krzysztofbury` namespace is proven by the workflow's
   identity, PyPI ownership by the README marker of that version and image
   ownership by its label.

### Image visibility

The registry checks image ownership by pulling the image anonymously. On the
2.3.0 release the new GitHub Container Registry package inherited this
repository's public visibility, linked through the image's
`org.opencontainers.image.source` label, and the registry listed it at once.
If the package is ever private, the `registry` job stops before attaching the
bundle or listing anything, with an error that points here. Set the package
public at `https://github.com/users/krzysztofbury/packages/container/librus-mcp/settings`
and re-run the job; attaching the files is idempotent.

## Failures and recovery

A CI job GitHub never started (no runner, no steps, annotated "not acquired by
Runner") is rerun automatically by `rerun-unacquired.yml`, at most five times
per run (attempts 2 to 6), when it is the only kind of failure in the run. A job
that failed on a flake reruns with `gh run rerun ID --failed`, which keeps that
run's verified files for 7 days. Before upload, fix a real failure and do not waive a gate. To
stop a release, reject the waiting approval first, since a later approval would
publish with no release to attach to, then `gh release delete` it; the tag
stays. A fault in the tag's own source or workflow needs a new version, because
a release run uses the files at the tag.

For a few minutes after the library or this package is uploaded, uv may
report that the new version does not exist although PyPI's JSON API lists it:
the simple index is still catching up. A CI job pinning the just-published
API, or a `uvx` check, failing that way is not a packaging fault; rerun it a
few minutes later (seen for API 1.9.0 and 2.7.0).

Once anything reached PyPI, never delete and republish the release: a new run
builds again and cannot upload over an existing version. Rerun the failed job
instead. A broken published release needs a yank and a corrected version.

## The image

The Dockerfile pins `python:3.14-slim` and uv by digest and installs every
dependency from `uv.lock` with hashes. Source builds (local, CI, Glama) install
the checkout; release builds install the verified wheel. `.dockerignore` is an
allowlist, so historical references, tests and local files never enter the
build context. The image runs as uid 10001, keeps state in `/data`, and carries
`io.modelcontextprotocol.server.name` for registry ownership. CI builds it and
runs `verify_image.py` on every change.

## The bundle

`mcpb/manifest.json` uses manifest 0.4 with the `uv` server type: the host
installs Python and the dependencies with uv. The bundle contains:

- the verified wheel, installed from a path source rather than PyPI;
- a `pyproject.toml` that constrains every dependency to the version in the
  project's `uv.lock`, and a `uv.lock` resolved from it, so the host installs
  the qualified closure. The build fails if any version differs.
- `.python-version` and `requires-python = "==3.14.*"`. Without them uv picks
  the newest Python; on 3.15 the locked `pydantic-core` has no wheel and the
  install falls back to a Rust source build, which fails on a normal machine.

The bundle is not signed (`mcpb sign`); hosts show it as unsigned.

## Verified and not verified

Verified by CI and the release workflow: `server.json` passes `mcp-publisher
validate`, the manifest passes `mcpb validate`, the unpacked bundle starts
through its own `mcp_config` command on Linux, macOS and Windows, and the image
serves stdio and HTTP as described above, on amd64 with arm64 started under
QEMU. The README Docker Compose setup was followed step by step against a
locally built image, and the HTTP test covers a proxy's bare Host name.

The 2.3.0 release passed the registry's PyPI, image and bundle ownership
checks; the listing shows all three packages.

The 2.5.0 troubleshooting commands in README.md were run as written after
publication, on Linux: `uvx --python 3.14 librus-mcp==2.5.0 inspect-page
grades page.html` and the same with `--config FILE check-tools` (four logins,
all calls OK); `docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/in:ro"
ghcr.io/krzysztofbury/librus-mcp:2.5.0 inspect-page grades /in/page.html`;
and `docker exec CONTAINER librus-mcp check-tools` in a container started
with `LIBRUS_USERNAME`/`LIBRUS_PASSWORD` from an env file and the data
volume. SELinux (`:z`) and macOS/Windows Docker were not run.

After the 2.5.1 publication on 2026-10-30, on Linux: `verify_image.py` on the
pulled `ghcr.io/krzysztofbury/librus-mcp:2.5.1` (stdio and HTTP) and
`verify_mcpb.py` on the downloaded `librus-mcp-2.5.1.mcpb` (31 tools) passed;
the MCP Registry lists 2.5.1. `uvx --python 3.14 librus-mcp==2.5.1
inspect-page profile page.html` and `--config FILE check-tools` (four logins,
20 calls OK) ran as written; `uvx` needed `--refresh` once minutes after
publication. The README Docker Compose service was started as written (with
both diagnostic variables), and `docker exec CONTAINER librus-mcp check-tools
--tool get_student_information --tool get_grades` returned OK for all four
logins with `status=200` operation lines.

After the 2.5.2 publication on 2026-11-01, on Linux: `verify_image.py` on the
pulled `ghcr.io/krzysztofbury/librus-mcp:2.5.2` (stdio and HTTP) and
`verify_mcpb.py` on the downloaded `librus-mcp-2.5.2.mcpb` (31 tools) passed;
the MCP Registry lists 2.5.2 with its PyPI, image and bundle packages. `uvx
--refresh --python 3.14 librus-mcp==2.5.2 --config FILE check-tools` (four
logins, 20 calls OK, `status=200`) ran as written. The README Docker Compose
service was not started for this release.

After the 2.6.0 publication on 2026-11-08, on macOS: the release files match
`SHA256SUMS`; `verify_mcpb.py` on the downloaded `librus-mcp-2.6.0.mcpb`
passed (31 tools, host login loaded) once uv 0.13.5 was first on `PATH`.
With uv 0.5.21 the bundle's own `uv run --locked` stopped at the unknown
`exclude-newer-package` setting, as 2.5.3's bundle would. ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.6.0` for amd64 and arm64, and the MCP
Registry lists 2.6.0 with its PyPI, image and bundle packages. `uvx
--refresh --python 3.14 librus-mcp==2.6.0 --config FILE check-tools` ran as
written on four logins: 81 results OK, completed lessons `VIEW_DISABLED`
(reported as unavailable), 80 operation lines with `status=200`. No Docker
runtime was available, so the image was not run locally; CI ran it over
stdio and HTTP.

After the 2.7.0 publication on 2026-11-08, on macOS: the wheel and sdist match
`SHA256SUMS`, and the downloaded `librus-mcp-2.7.0.mcpb` has the SHA-256 the
MCP Registry lists for it; `verify_mcpb.py` on it passed (31 tools, host login
loaded) with uv 0.13.7. ghcr serves `ghcr.io/krzysztofbury/librus-mcp:2.7.0`
for amd64 and arm64, and the MCP Registry lists 2.7.0 with its PyPI, image and
bundle packages. `uvx --refresh --python 3.14 librus-mcp==2.7.0 --config FILE
check-tools` ran as written on four logins: 81 results OK, completed lessons
`VIEW_DISABLED` (reported as unavailable). For a few minutes after upload, uv
reported that `librus-mcp==2.7.0` (and earlier `librus-python-api==1.9.0`)
did not exist although PyPI's JSON API listed it; it resolved once the simple
index caught up, as it did for one CI job of the release PR on its rerun. No
Docker runtime was available, so the image was not run locally; CI ran it over
stdio and HTTP.

After the 2.8.0 publication on 2026-11-14, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.8.0.mcpb` has
the SHA-256 the MCP Registry lists for it; `verify_mcpb.py` on it passed (32
tools, host login loaded) with uv 0.13.5. ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.8.0` for amd64 and arm64, `latest` points
at it, and the MCP Registry lists 2.8.0 as latest with its PyPI, image and
bundle packages. `uvx --refresh --python 3.14 librus-mcp==2.8.0 --config FILE
check-tools` with `LIBRUS_MCP_LOG_OPERATIONS=1` ran as written on four logins:
83 results OK, completed lessons `VIEW_DISABLED` on all four and
`get_justifications` `UNSUPPORTED_CAPABILITY` on the two student logins
(reported as unavailable), 82 operation lines with `status=200`. The image was
not run locally; CI ran it over stdio and HTTP.

After the 2.8.1 publication on 2026-11-15, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.8.1.mcpb` has
the SHA-256 the MCP Registry lists for it; `verify_mcpb.py` on it passed (32
tools, host login loaded) with uv 0.13.5. ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.8.1` for amd64 and arm64, `latest` points
at it, and the MCP Registry lists 2.8.1 as latest with its PyPI, image and
bundle packages. `uvx --refresh --python 3.14 librus-mcp==2.8.1 --config FILE
check-tools` with `LIBRUS_MCP_LOG_OPERATIONS=1` ran as written on four logins:
83 results OK, including `get_grades` and `get_grades_window` on all four,
completed lessons `VIEW_DISABLED` on all four and `get_justifications`
`UNSUPPORTED_CAPABILITY` on the two student logins (reported as unavailable),
82 operation lines with `status=200`. The image was not run locally; CI ran it
over stdio and HTTP.

After the 2.9.0 publication on 2026-11-17, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.9.0.mcpb` has
the SHA-256 the MCP Registry lists for it; `verify_mcpb.py` on it passed (32
tools, host login loaded) with uv 0.13.5. ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.9.0` for amd64 and arm64, `latest` points
at it, and the MCP Registry lists 2.9.0 as latest with its PyPI, image and
bundle packages. `uvx --refresh --python 3.14 librus-mcp==2.9.0 --config FILE
check-tools` with `LIBRUS_MCP_LOG_OPERATIONS=1` ran as written on four logins:
83 results OK, including `get_agenda` and `get_homework` on all four,
completed lessons `VIEW_DISABLED` on all four and `get_justifications`
`UNSUPPORTED_CAPABILITY` on the two student logins (reported as unavailable),
82 operation lines with `status=200`. The image was not run locally; CI ran it
over stdio and HTTP.

After the 2.10.0 publication on 2026-11-21, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.10.0.mcpb`
has the SHA-256 the MCP Registry lists for it; `verify_mcpb.py` on it passed
(32 tools, host login loaded). ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.10.0` for amd64 and arm64, `latest` points
at it, and the MCP Registry lists 2.10.0 as latest with its PyPI, image and
bundle packages. `uvx --refresh --python 3.14 librus-mcp==2.10.0 --config FILE
check-tools` with `LIBRUS_MCP_LOG_OPERATIONS=1` ran as written on four logins
and exited 0: 79 results OK, completed lessons `VIEW_DISABLED` and
`get_school_year_archive` `TEMPORARILY_UNAVAILABLE` (Synergia filling the
archive) on all four, and `get_justifications` `UNSUPPORTED_CAPABILITY` on the
two student logins, all reported as unavailable; 82 operation lines with
`status=200`. The image was not run locally; CI ran it over stdio and HTTP.

After the 2.16.2 publication on 2026-12-29, on Linux: the release run passed
its verify, PyPI, image and MCP Registry jobs on its first attempt; `uvx
--refresh --python 3.14 librus-mcp==2.16.2 --version` ran; the attached wheel
and sdist match `SHA256SUMS` and the files on PyPI; `verify_mcpb` on the
downloaded bundle passed (33 tools); `verify_image` on the pulled
`ghcr.io/krzysztofbury/librus-mcp:2.16.2` passed (stdio and HTTP), and the
image holds `librus-python-api` 1.16.2, `mcp` and `mcp-types` 2.4.0 and
`uvicorn` 0.58.0; and the MCP Registry lists 2.16.2 with its PyPI, image and
bundle packages, and lists the bundle's SHA-256. No `check-tools` run from the
published package is recorded for this release; its native live qualification
is in NATIVE_TEST_PLAN.md.

After the 2.16.1 publication on 2026-12-27, on Linux: the release run passed
its verify, PyPI, image and MCP Registry jobs; `uvx --refresh --python 3.14
librus-mcp==2.16.1 --version` ran; the attached wheel and sdist match
`SHA256SUMS` and the files on PyPI; `verify_mcpb` on the downloaded
`librus-mcp-2.16.1.mcpb` passed (33 tools), and the MCP Registry lists that
file's SHA-256; `verify_image` on the pulled
`ghcr.io/krzysztofbury/librus-mcp:2.16.1` passed (stdio and HTTP); and the MCP
Registry lists 2.16.1 with its PyPI, image and bundle packages. The library
installed with the published package read synthetic attendance pages with a
topic on two lines, an unlabelled line and a repeated label. No `check-tools`
run from the published package is recorded for this release; its native live
qualification is in NATIVE_TEST_PLAN.md.

After the 2.16.0 publication on 2026-12-24, on Linux: the release run passed
its verify, PyPI, image and MCP Registry jobs; `uvx --refresh --python 3.14
librus-mcp==2.16.0 --version` ran; the attached wheel and sdist match
`SHA256SUMS` and the files on PyPI; `verify_mcpb` on the downloaded
`librus-mcp-2.16.0.mcpb` passed (33 tools); `verify_image` on the pulled
`ghcr.io/krzysztofbury/librus-mcp:2.16.0` passed (stdio and HTTP); and the MCP
Registry lists 2.16.0 with its PyPI, image and bundle packages. No
`check-tools` run from the published package is recorded for this release; its
native live qualification is in NATIVE_TEST_PLAN.md.

After the 2.15.0 publication on 2026-12-23, on Linux: the release run passed
its verify, PyPI, image and MCP Registry jobs; `uvx --python 3.14
librus-mcp==2.15.0 --version` ran; the attached wheel and sdist match
`SHA256SUMS` and the files on PyPI; `verify_mcpb` on the downloaded
`librus-mcp-2.15.0.mcpb` passed (33 tools), and the MCP Registry lists that
file's SHA-256; `verify_image` on the pulled
`ghcr.io/krzysztofbury/librus-mcp:2.15.0` passed (stdio and HTTP); and the MCP
Registry lists 2.15.0 with its PyPI, image and bundle packages. No
`check-tools` run from the published package is recorded for this release; its
native live qualification is in NATIVE_TEST_PLAN.md.

After the 2.14.3 and 2.14.4 publications on 2026-12-18 and 2026-12-19, on
Linux: each release run passed its verify, PyPI, image and MCP Registry jobs,
and `uvx --refresh --python 3.14 librus-mcp==VERSION --version` installed and
reported each version. The downloaded bundle, the pulled image and
`check-tools` were not run for these two releases; the native live
qualification of each is in NATIVE_TEST_PLAN.md.

After the 2.14.2 publication on 2026-12-15, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.14.2.mcpb`
has the SHA-256 the MCP Registry lists for it; `verify_mcpb` on it passed
(33 tools, host login loaded). ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.14.2` for amd64 and arm64, `latest` points
at it, and `verify_image` on the pulled image passed (stdio and HTTP). The
MCP Registry lists 2.14.2 as latest with its PyPI, image and bundle packages.
`uvx --refresh --python 3.14 librus-mcp==2.14.2 --config FILE check-tools` with
`LIBRUS_MCP_LOG_OPERATIONS=1` ran as written on four logins and exited 0: 83
results OK; completed lessons `VIEW_DISABLED` on all four and
`get_justifications` `UNSUPPORTED_CAPABILITY` on the two student logins, all
reported as unavailable; 82 operation lines with `status=200`.

After the 2.14.1 publication on 2026-12-15, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.14.1.mcpb`
has the SHA-256 the MCP Registry lists for it; `verify_mcpb` on it passed
(33 tools, host login loaded). ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.14.1` for amd64 and arm64, `latest` points
at it, and `verify_image` on the pulled image passed (stdio and HTTP). The
MCP Registry lists 2.14.1 as latest with its PyPI, image and bundle packages.
`uvx --refresh --python 3.14 librus-mcp==2.14.1 --config FILE check-tools` with
`LIBRUS_MCP_LOG_OPERATIONS=1` ran as written on four logins and exited 0: 83
results OK; completed lessons `VIEW_DISABLED` on all four and
`get_justifications` `UNSUPPORTED_CAPABILITY` on the two student logins, all
reported as unavailable; 82 operation lines with `status=200`.

After the 2.14.0 publication on 2026-12-11, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.14.0.mcpb`
has the SHA-256 the MCP Registry lists for it; `verify_mcpb` on it passed
(33 tools, host login loaded). ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.14.0` for amd64 and arm64, `latest` points
at it, and `verify_image` on the pulled image passed (stdio and HTTP). The
MCP Registry lists 2.14.0 as latest with its PyPI, image and bundle packages.
`uvx --refresh --python 3.14 librus-mcp==2.14.0 --config FILE check-tools` with
`LIBRUS_MCP_LOG_OPERATIONS=1` ran as written on four logins and exited 0: 83
results OK; completed lessons `VIEW_DISABLED` on all four and
`get_justifications` `UNSUPPORTED_CAPABILITY` on the two student logins, all
reported as unavailable; 82 operation lines with `status=200`.

After the 2.13.1 publication on 2026-12-07, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.13.1.mcpb`
has the SHA-256 the MCP Registry lists for it; `verify_mcpb` on it passed
(33 tools, host login loaded). ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.13.1` for amd64 and arm64, `latest` points
at it, and `verify_image` on the pulled image passed (stdio and HTTP). The
MCP Registry lists 2.13.1 as latest with its PyPI, image and bundle packages.
`uvx --refresh --python 3.14 librus-mcp==2.13.1 --config FILE check-tools` with
`LIBRUS_MCP_LOG_OPERATIONS=1` ran as written on four logins and exited 0: 83
results OK; completed lessons `VIEW_DISABLED` on all four and
`get_justifications` `UNSUPPORTED_CAPABILITY` on the two student logins, all
reported as unavailable; 82 operation lines with `status=200`.

After the 2.13.0 publication on 2026-12-02, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.13.0.mcpb`
has the SHA-256 the MCP Registry lists for it; `verify_mcpb` on it passed
(33 tools, host login loaded). ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.13.0` for amd64 and arm64, `latest` points
at it, and `verify_image` on the pulled image passed (stdio and HTTP). The
MCP Registry lists 2.13.0 as latest with its PyPI, image and bundle packages.
`uvx --refresh --python 3.14 librus-mcp==2.13.0 --config FILE check-tools` with
`LIBRUS_MCP_LOG_OPERATIONS=1` ran as written on four logins and exited 0: 83
results OK; completed lessons `VIEW_DISABLED` on all four and
`get_justifications` `UNSUPPORTED_CAPABILITY` on the two student logins, all
reported as unavailable; 82 operation lines with `status=200`. The publish
workflow's first run of the release checks as modules (#155) passed.

After the 2.12.0 publication on 2026-12-02, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.12.0.mcpb`
has the SHA-256 the MCP Registry lists for it; `verify_mcpb.py` on it passed
(33 tools, host login loaded). ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.12.0` for amd64 and arm64, `latest` points
at it, and `verify_image.py` on the pulled image passed (stdio and HTTP). The
MCP Registry lists 2.12.0 as latest with its PyPI, image and bundle packages.
`uvx --refresh --python 3.14 librus-mcp==2.12.0 --config FILE check-tools` with
`LIBRUS_MCP_LOG_OPERATIONS=1` ran as written on four logins and exited 0: 83
results OK; completed lessons `VIEW_DISABLED` on all four and
`get_justifications` `UNSUPPORTED_CAPABILITY` on the two student logins, all
reported as unavailable; 82 operation lines with `status=200`.

After the 2.11.1 publication on 2026-12-01, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.11.1.mcpb`
has the SHA-256 the MCP Registry lists for it; `verify_mcpb.py` on it passed
(32 tools, host login loaded). ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.11.1` for amd64 and arm64, `latest` points
at it, and `verify_image.py` on the pulled image passed (stdio and HTTP). The
MCP Registry lists 2.11.1 as latest with its PyPI, image and bundle packages.
`uvx --refresh --python 3.14 librus-mcp==2.11.1 --config FILE check-tools` with
`LIBRUS_MCP_LOG_OPERATIONS=1` ran as written on four logins and exited 0: 83
results OK, including `get_school_year_archive` on all four (populated on two,
empty on two); completed lessons `VIEW_DISABLED` on all four and
`get_justifications` `UNSUPPORTED_CAPABILITY` on the two student logins, all
reported as unavailable; 82 operation lines with `status=200`.

After the 2.11.0 publication on 2026-11-24, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.11.0.mcpb`
has the SHA-256 the MCP Registry lists for it; `verify_mcpb.py` on it passed
(32 tools, host login loaded). ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.11.0` for amd64 and arm64, `latest` points
at it, and `verify_image.py` on the pulled image passed (stdio and HTTP). The
MCP Registry lists 2.11.0 as latest with its PyPI, image and bundle packages.
`uvx --refresh --python 3.14 librus-mcp==2.11.0 --config FILE check-tools` with
`LIBRUS_MCP_LOG_OPERATIONS=1` ran as written on four logins with the same
results as 2.10.5: exit 0, 79 results OK, the same unavailable results, 82
operation lines with `status=200`. The first attempt, minutes after the upload,
found no 2.11.0: PyPI's simple index did not list it yet while its JSON API
did.

After the 2.10.5 publication on 2026-11-23, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.10.5.mcpb`
has the SHA-256 the MCP Registry lists for it; `verify_mcpb.py` on it passed
(32 tools, host login loaded). ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.10.5` for amd64 and arm64, `latest` points
at it, and `verify_image.py` on the pulled image passed (stdio and HTTP). The
MCP Registry lists 2.10.5 as latest with its PyPI, image and bundle packages.
`uvx --refresh --python 3.14 librus-mcp==2.10.5 --config FILE check-tools` with
`LIBRUS_MCP_LOG_OPERATIONS=1` ran as written on four logins with the same
results as 2.10.4: exit 0, 79 results OK, the same unavailable results, 82
operation lines with `status=200`.

After the 2.10.4 publication on 2026-11-23, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.10.4.mcpb`
has the SHA-256 the MCP Registry lists for it; `verify_mcpb.py` on it passed
(32 tools, host login loaded). ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.10.4` for amd64 and arm64, `latest` points
at it, and `verify_image.py` on the pulled image passed (stdio and HTTP). The
MCP Registry lists 2.10.4 as latest with its PyPI, image and bundle packages.
`uvx --refresh --python 3.14 librus-mcp==2.10.4 --config FILE check-tools` with
`LIBRUS_MCP_LOG_OPERATIONS=1` ran as written on four logins with the same
results as 2.10.3: exit 0, 79 results OK, the same unavailable results, 82
operation lines with `status=200`.

After the 2.10.3 publication on 2026-11-22, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.10.3.mcpb`
has the SHA-256 the MCP Registry lists for it; `verify_mcpb.py` on it passed
(32 tools, host login loaded). ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.10.3` for amd64 and arm64, `latest` points
at it, and `verify_image.py` on the pulled image passed (stdio and HTTP). The
MCP Registry lists 2.10.3 as latest with its PyPI, image and bundle packages.
`uvx --refresh --python 3.14 librus-mcp==2.10.3 --config FILE check-tools` ran
as written on four logins with the same results as 2.10.2: exit 0, 79 results
OK, the same unavailable results. Operation lines were not enabled this time.

After the 2.10.2 publication on 2026-11-21, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.10.2.mcpb`
has the SHA-256 the MCP Registry lists for it; `verify_mcpb.py` on it passed
(32 tools, host login loaded). ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.10.2` for amd64 and arm64, `latest` points
at it, and the MCP Registry lists 2.10.2 as latest with its PyPI, image and
bundle packages. `uvx --refresh --python 3.14 librus-mcp==2.10.2 --config FILE
check-tools` with `LIBRUS_MCP_LOG_OPERATIONS=1` ran as written on four logins
with the same results as 2.10.1: exit 0, 79 results OK, the same unavailable
results, 82 operation lines with `status=200`. A first attempt minutes after
upload could not resolve 2.10.2 until PyPI's index listed it. The image was
not run locally; CI ran it over stdio and HTTP.

After the 2.10.1 publication on 2026-11-21, on Linux: the wheel and sdist match
`SHA256SUMS` and PyPI's digests, and the downloaded `librus-mcp-2.10.1.mcpb`
has the SHA-256 the MCP Registry lists for it; `verify_mcpb.py` on it passed
(32 tools, host login loaded). ghcr serves
`ghcr.io/krzysztofbury/librus-mcp:2.10.1` for amd64 and arm64, `latest` points
at it, and the MCP Registry lists 2.10.1 as latest with its PyPI, image and
bundle packages. `uvx --refresh --python 3.14 librus-mcp==2.10.1 --config FILE
check-tools` with `LIBRUS_MCP_LOG_OPERATIONS=1` ran as written on four logins
with the same results as 2.10.0: exit 0, 79 results OK, the same unavailable
results, 82 operation lines with `status=200`. The image was not run locally;
CI ran it over stdio and HTTP.

Not verified yet, needing a manual check:

- installing the bundle in Claude Desktop on macOS and Windows, including
  whether its uv runtime downloads Python 3.14;
- Hermes Agent and other HTTP clients against the stateless, JSON-response
  transport; the MCP Python SDK client is tested;
- the Claude plugin on macOS and Windows, and its install from GitHub rather
  than a local checkout.

## The Claude plugin

Anthropic's directory no longer lists MCP Bundles; a local server is listed
inside a plugin. `plugin/` is that plugin, and `.claude-plugin/marketplace.json`
at the repository root lets Claude Code install it from this repository before
or without the listing. The directory's checks shape it:

- it refuses `uvx librus-mcp==X`, since a PyPI version alone does not fix the
  code that runs. The server starts with `uv run --frozen` from
  `plugin/uv.lock`, in the exact form and option order the directory's
  pre-submission checklist gives, through `plugin/server.py`;
- `plugin/pyproject.toml` may hold no `[tool]` or `[build-system]` table, so
  it lists `librus-mcp` and the qualified runtime closure from `uv.lock` as
  exact pins, taken from the release tag's `uv.lock` because Dependabot moves
  `main`'s lock between releases. `scripts/build_plugin.py` writes it, locks
  it and fails if a version or a file hash differs from the tag's lock, a
  package is missing from it, or a package has no PyPI wheel. It runs after
  publication, since the lock needs the published wheel;
- the login and password are sensitive `userConfig` options that Claude Code
  keeps in the system credential store and passes as `LIBRUS_USERNAME` and
  `LIBRUS_PASSWORD`. `allow_sending` is a boolean option, off by default,
  that reaches the server as `LIBRUS_FEATURES={"send_message": true|false}`;
  Claude Code writes a boolean as `true` or `false` inside that string;
- `--no-python-downloads` is part of the required form, so the user needs
  Python 3.14 that uv can find (`uv python install 3.14`);
- `--no-build` is part of it too, so every package needs a wheel for the
  user's platform. `cryptography` 50.0.1 has none for Intel Macs or Windows on
  ARM, so the plugin runs on Linux (x86_64, arm64), Apple silicon Macs and
  64-bit Windows on x86.

Claude chat ignores local MCP servers, and Cowork skips a server whose
`userConfig` options have no default, as the login and password have none, so
the plugin runs in Claude Code only. The plugin has no icon: the Librus logo is
not ours to use.

The plugin is not listed in Anthropic's directory. On 2026-12-11 the portal's
Validate refused it: local MCP servers, files outside the directory's allowed
list (the plugin's `pyproject.toml`, `uv.lock` and `server.py`) and the
`network` field are accepted only from Verified organizations. With that
status, a plugin that runs a pinned package and a Python file is still held for
a person at Anthropic to review. The owner has put the submission on hold; these
steps apply only if it resumes. To submit, the owner opens
`claude.ai/directory/manage`, selects **Submit new** and **Plugin bundle**,
enters `krzysztofbury/librus-mcp` with plugin path
`plugin`, and runs **Validate**. `claude plugin validate ./plugin` runs the
local subset of those checks.

The plugin also ships skills in `plugin/skills/`: `school-digest` (what is new
and coming up, acknowledging notifications only after delivery) and
`message-teacher` (the preview, approval and send flow). They name tools and
fields of the current catalog; `tests_native/test_plugin.py` fails when a skill
names one the catalog lacks, so a renamed tool updates its skill in the same
change.

Verified on 2026-12-11 with Claude Code 2.1.341 on Linux, in a throwaway
`CLAUDE_CONFIG_DIR`: `claude plugin validate ./plugin` and
`claude plugin validate .` passed (one warning: no icon);
`claude plugin install librus-mcp --marketplace <this checkout> --config
username=... --config password=... --config alias=...` installed 2.13.1 and
stored the login and password in `.credentials.json`, not `settings.json`;
`claude mcp list` reported the plugin's server connected. The same `uv run`
command answered `tools/list` with 33 tools. Placeholder credentials, no
Librus call. The same install from a local checkout on 2026-12-11 copied both
skills into the plugin cache (`skills/school-digest/SKILL.md`,
`skills/message-teacher/SKILL.md`). Also on 2026-12-11, installs with
`--config allow_sending=true`, `=false` and no value passed the server
`{"send_message": true}`, `{"send_message": false}` and
`{"send_message": false}` (a copy of the plugin whose server only recorded
`LIBRUS_FEATURES`). The real plugin with `allow_sending=true` reported
connected, and its `uv run` command listed 37 tools with `send_message`
(33 with it off). Placeholder credentials, no Librus call.

## Directories

Aggregators such as Glama index the MCP Registry and GitHub. A personal-account
repository is claimed on Glama by signing in with GitHub; no `glama.json` is
needed.

Glama does not build this repository's Dockerfile. It generates its own image
from a build spec kept in its admin pages, which the inferred defaults got
wrong (Python 3.15 and a configuration path that does not exist). The spec
that passes its build test is:

- base image `debian:trixie-slim`, Python `3.14`;
- build steps `["uv sync --locked --no-dev"]`;
- command `["mcp-proxy", "--", "uv", "run", "--no-sync", "librus-mcp"]`;
- placeholder parameters `{"LIBRUS_USERNAME": "glama-placeholder",
  "LIBRUS_PASSWORD": "glama-placeholder"}`. Listing tools needs no Librus <!-- pragma: allowlist secret -->
  connection, so a placeholder login is enough.

Glama scores tool definitions (TDQS) per Glama release, from the built
image's catalog.
