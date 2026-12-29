# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Changed

- The Claude plugin pins 2.16.2, so plugin installs get `librus-python-api`
  1.16.2 with its Windows save fix (librus-python-api#286), `mcp` and
  `mcp-types` 2.4.0 and `uvicorn` 0.58.0. The tool catalog is unchanged.

## [2.16.2] - 2026-12-29

Pins `librus-python-api==1.16.2`. The tool catalog is unchanged.

### Fixed

- From `librus-python-api` 1.16.2, a save on Windows no longer fails because
  another program keeps the database closed for a moment
  (librus-python-api#286). The server's send and notification state now tries a
  refused open again within its time budget. A database that stays refused still
  fails, after that wait instead of at once: with the default limits, after 5 s
  for an acknowledgement and for the save of consumed schedule events, of a
  notification batch or of a send outcome, and after 1 s otherwise.

### Changed

- The self-hosted HTTP server changes with `mcp` 2.4.0 (#225):
  - The `Host` header is accepted in upper or lower case. Without
    `--allowed-host` on a loopback address, so is the `Origin` header.
  - A port that is not a number is now refused, with 421 in `Host` and 403 in
    `Origin`.
  - Two `Origin` headers are now refused with 403 wherever `Origin` is checked
    (with `--allowed-host`, or without it on a loopback address). Only the first
    one was judged before.
  - `GET /mcp` with the token gets 405 at once. A client on a protocol version
    before 2026-07-28 was answered 200 with a stream that stayed open.
  - From such a client, a request body that is not JSON, or not a JSON-RPC
    message, still gets 400, with a short error that no longer quotes the parser
    or validator. The code for a body that is not a JSON-RPC message is
    `-32600`, not `-32602`.
  - For a 2026-07-28 client, a well-formed request that fails with `-32602`,
    such as a read of an unknown resource or one with invalid parameters, now
    gets HTTP 200 instead of 400, with the same error body.
- The Docker image and the desktop bundle lock `mcp` and `mcp-types` 2.4.0 and
  `uvicorn` 0.58.0 (#225). A PyPI install gets the HTTP changes above when it
  resolves `mcp` 2.4.0 or later; the requirement stays `mcp>=2.2.0,<3`.
- The self-hosted HTTP transport always uses `uvicorn` with h11 and asyncio,
  and no WebSocket library, whatever else is installed (#230). `uvicorn` picked
  `zttp` or `httptools`, `zuvloop` or `uvloop`, and `websockets` or `wsproto`
  when it could import them, so an install next to other packages could read a
  request with untested code before the token check. The locked Docker image and
  desktop bundle contain none of these packages, so this change does not alter
  how they behave. Where `websockets` or `wsproto` was installed, a WebSocket
  upgrade was refused with 403; it is now handled as a plain HTTP request and
  gets 401 without the token.
- The Claude plugin pins 2.16.1, so plugin installs read attendance entries
  whose tooltip has an unexpected line (#222) and get `librus-python-api`
  1.16.1. The tool catalog is unchanged.
- A pull request that changes only the Claude plugin, release records or agent
  rules no longer waits for a Mac: its required `Installed wheel
  (macos-latest)` check reports success from Linux without testing (#226). Any
  other changed file, or a file list that cannot be read, still runs the full
  macOS job. A CI job that GitHub never started is rerun up to five times
  instead of two.
- CI compares the Claude plugin's generated files with what
  `scripts/build_plugin.py` writes for the release they pin, so a hand edit in
  `plugin/pyproject.toml` or `plugin/uv.lock` fails (#227).

## [2.16.1] - 2026-12-27

Pins `librus-python-api==1.16.1`. The tool catalog is unchanged.

Thank you, @michamalin-creator, for the report (#222).

### Fixed

- `get_attendance` and `get_attendance_window` no longer fail with `PARSE`
  for a whole login when one entry's tooltip has an unexpected line (#222,
  librus-python-api#277). A lesson topic on several lines is returned whole in
  `topic`. Any other line without a label is kept in the entry's `metadata`
  with an empty label, and a repeated label keeps its first value in its own
  field and every line in `metadata`. A repeated date, lesson number or
  excursion flag still fails.

### Changed

- A line after the lesson topic whose label the server does not know is now
  part of `topic`. It was a `metadata` entry of its own.
- The Claude plugin pins 2.16.0, so plugin installs get `date_from` and
  `date_to` on `get_messages` (#218) and `librus-python-api` 1.16.0. Reconnect
  the assistant after updating the plugin to refresh its tool catalog.

## [2.16.0] - 2026-12-24

Pins `librus-python-api==1.16.0`. `get_messages` has two new inputs, and its
results and cursors two new fields; reconnect the assistant to refresh its tool
catalog.

### Added

- `get_messages` accepts `date_from` and `date_to`, so an assistant can read
  only last week's messages instead of paging through the list (#218,
  librus-python-api#152). Either works alone and both days are included. Dates
  work on a modern account's received, sent and archived received lists. A
  cursor continues only a list with the same dates. Calls without dates list the
  same messages as before; `date_from` and `date_to` are null there.
- Dates on the archived sent list, on a legacy account, or together with
  `correspondent` or `unread_only` return `UNSUPPORTED_CAPABILITY` with a new
  `hint` field that says which inputs to change.
- `scripts/qualify_native.py --phase v21` reads a dated received list and fails
  when a listed message lies outside the dates. It reports counts only.

### Changed

- `get_grades` and `get_grades_window` now fail with `PARSE` when a behaviour
  point entry has text beside its link, instead of skipping that text without a
  sign (librus-python-api#270). No known page has such text.
- The Claude plugin pins 2.15.0, so plugin installs read behaviour points
  without a tally (#210) and get `uvicorn` `0.57.0`. Reconnect the assistant
  after updating the plugin to refresh its tool catalog.

## [2.15.0] - 2026-12-23

Pins `librus-python-api==1.15.0`. `tally` in `behaviour_points` may now be null
in the output schema of `get_grades` and `get_grades_window`; reconnect the
assistant to refresh its tool catalog.

Thank you, @lukasz-wronski, for the report and the fix, here (#210) and in the
API (librus-python-api#266).

### Fixed

- `get_grades` and `get_grades_window` no longer fail with `PARSE` when the
  `Zachowanie` row shows behaviour-point entries and no number of its own
  (#210, librus-python-api#266). The entries are returned in
  `behaviour_points` with a null `tally`; do not read null as 0. Results with
  a tally are unchanged.

### Removed

- The optional mutation campaign and mutmut (#205): `scripts/run_mutations.py`,
  its test support, `MUTATION_TESTING.md`, the retained report and the `mutation`
  dependency group. The campaign no longer ran with the locked mutmut, CI never
  ran it and no release step needed it. The ordinary tests and the installed
  package are unchanged; the source distribution no longer carries the document.

### Changed

- Update locked `uvicorn` to `0.57.0` (#204). It serves the self-hosted HTTP
  transport; the container image and the bundle install this version. The same
  update moves the development tools `ruff` to `0.17.7` and `pytest-xdist` to
  `3.9.0`.
- CI runs `Installed wheel (macos-latest)` on pull requests only (#207). A push
  to `main` starts no macOS job, so a shortage of GitHub's macOS runners no
  longer turns `main` red; every other job still runs on both events.
- The Claude plugin pins 2.14.4, so plugin installs get the grade fix for a
  behaviour row over a predicted column (#197) and the recipient type fix
  (librus-python-api#257).
- Lower the uv floor (`required-version`) from 0.13.12 to 0.13.7, the version
  Dependabot ships, so its weekly Python updates run again (#202). CI, the
  publish workflow and the image build stay on 0.13.12, and a test fails when
  one of them drifts or falls below the floor, or when the floor passes the uv
  Dependabot ships.

## [2.14.4] - 2026-12-19

Pins `librus-python-api==1.14.5`. The tool catalog is unchanged.

### Fixed

- `get_recipient_types` no longer fails with `PARSE` on the modern mailbox
  since Librus began listing recipient types whose id contains an underscore,
  such as `specialistRegister_1` (librus-python-api#257). Such a type is
  listed with `lookup_supported` false; `get_recipients` refuses it with
  `UNSUPPORTED_CAPABILITY`.

## [2.14.3] - 2026-12-18

Pins `librus-python-api==1.14.4`. The tool catalog is unchanged.

### Fixed

- `get_grades` and `get_grades_window` no longer fail with `PARSE` when the
  behaviour row's period cell also spans that period's predicted mid-year
  column `Przewidywana ocena śródroczna` (#197). API 1.14.4 skips that column
  for the behaviour row, which holds no predicted value there; a predicted
  behaviour grade in its own cell is still read, and any other overlap still
  fails.

### Changed

- The Claude plugin pins 2.14.2, so plugin installs get the fix for a school
  subject named `Zachowanie` (#187).

## [2.14.2] - 2026-12-15

Pins `librus-python-api==1.14.3`. The tool catalog is unchanged.

### Fixed

- `get_grades`, `get_grades_window` and `get_final_grades` no longer fail
  with `PARSE` when the school has an ordinary subject named `Zachowanie`
  as well as the behaviour row (#187). API 1.14.3 reads the two rows as one
  behaviour subject and counts each entry once; any other subject that
  appears twice still fails.

### Changed

- The Claude plugin pins 2.14.1, so plugin installs get the predicted
  mid-year grade fix (#189).

## [2.14.1] - 2026-12-14

Pins `librus-python-api==1.14.2`. The tool catalog is unchanged.

### Fixed

- `get_grades` and `get_grades_window` no longer fail with
  `UNSUPPORTED_CAPABILITY` once a teacher enters a predicted mid-year grade
  in a column titled only `Przewidywana ocena śródroczna` (#189). API 1.14.2
  takes the period from the title when it names one, also on a second title
  line, and otherwise from the period group the column sits in.

### Changed

- The Claude plugin pins 2.14.0, so plugin installs get the send confirmation
  form, the two skills and the Allow sending messages setting.

## [2.14.0] - 2026-12-11

Pins `librus-python-api==1.14.1`. The tool catalog is unchanged apart from one
sentence in `send_message`'s description.

### Added

- `send_message` asks the person to confirm in a form when the client
  supports form elicitation: login, recipient count, subject and body, with a
  "Send it" box. Decline, cancel or an unticked box returns `CONSENT_REQUIRED`
  and leaves the preview pending; clients without forms keep the
  `confirm=true` flow. Over stdio it asks on 2025-11-25 and 2026-07-28; over
  the stateless HTTP transport only 2026-07-28 clients are asked. Control and
  bidi characters in the subject and body are shown escaped. The input schema
  is unchanged; the description gains one sentence.
- A Claude plugin in `plugin/`, with a marketplace file at the repository root:
  `/plugin install librus-mcp --marketplace krzysztofbury/librus-mcp` in
  Claude Code asks for the login and password in the plugin's settings. It
  starts the server with `uv run --frozen` from its own lock of the release's
  qualified dependencies, the form Anthropic's directory requires now that it
  no longer lists MCP Bundles. `scripts/build_plugin.py` re-pins it after each
  release.
- The Claude plugin ships two skills: `school-digest` for a daily or weekly
  summary of what is new and coming up, and `message-teacher` for the
  preview, approval and send flow. A test fails when a skill names a tool or
  field the catalog does not have.
- The Claude plugin's **Allow sending messages** setting, off by default,
  turns on the `send_message` feature for the plugin's login.

### Changed

- CI cancels a run only when a newer push to the same pull request arrives.
  Every other run gets a concurrency group of its own commit: a group per
  branch keeps one waiting run and replaces it with a newer one, so quick
  merges to `main` could skip the CI run of a middle commit.
- Require uv `>=0.13.12` through `required-version` in `pyproject.toml`, the
  one place the uv floor is stated. CI, the publish and dependency-drift
  workflows and the image build pin that exact version while newer uv releases
  (such as Glama's builder) still sync cleanly, and a test fails when any
  pinned step drifts.

## [2.13.1] - 2026-12-07

Pins `librus-python-api==1.14.1`. The tool catalog is unchanged.

### Fixed

- `get_grades` and `get_grades_window` now keep page 1 under the 512 KiB result
  cap at `limit=256` with a half-budget behaviour head (#169). Grades stop
  before exceeding the remaining budget with `pagination.reason` `size_limit`
  and return `next_cursor` instead of `LIMIT`, the head gives up entries when
  the first grade needs the room, and an empty grades list pages behaviour
  entries without overflowing the budget. Every grade and behaviour entry still
  arrives once across the cursor pages, and `limit=100` with a short behaviour
  list is unchanged.

### Changed

- Security: pin `librus-python-api==1.14.1`, which requires `lxml>=6.2.1` for
  GHSA-59qx-3jjv-x996 and GHSA-23p9-v872-36p9 (librus-python-api#238).
- Update locked `uvicorn` to `0.55.0` and `mutmut` to `3.9.0` (#170), and bump
  `sigstore/cosign-installer` in the publish workflow to `4.1.4` (#171).

## [2.13.0] - 2026-12-02

Pins `librus-python-api==1.14.0`. Grade pagination gains a reason; reconnect
the assistant to refresh its tool catalog.

### Changed

- Windows: state and download folders may be on ReFS as well as NTFS, through
  API 1.14.0 (librus-python-api#229). Resource snapshots stay POSIX-only.
- Windows: a configuration or credential file may be on ReFS, which Windows 11
  uses for a Dev Drive, as well as NTFS. The volume must report persistent
  ACLs; the owner-private ACL, reparse-point and hard-link checks are
  unchanged (librus-python-api#229).

### Fixed

- `get_grades` and `get_grades_window` page `behaviour_points` by size under
  the grades' cursor instead of repeating the whole list on every page. A long
  behaviour history, such as hundreds of multi-line remarks, used to push
  every grades page over the 512 KiB result cap and return `LIMIT` whatever
  `limit` was. A list that fits still comes whole on the first page; later
  pages now carry an empty list, so each entry comes once. Grade pagination's
  `reason` may be `size_limit`; reconnect the assistant to refresh its tool
  catalog.

## [2.12.0] - 2026-12-02

Pins `librus-python-api==1.13.2`. Adds one tool and one grade item field;
reconnect the assistant to refresh its tool catalog.

### Added

- `get_grade_detail` returns every field Librus shows for one grade, including
  the whole comment. The grades list cuts a long comment to about 100
  characters ending in `…`, so a teacher's longer remark was lost
  (librus-python-api#225).
- Grade items in `get_grades` and `get_grades_window` gain
  `comment_truncated`, true when Librus shortened the comment. `comment`
  keeps the shortened text, and grade notifications are unchanged, so seen
  grades are not announced again.

### Changed

- The default and all-feature catalog budgets are both 256 KiB (were 132 and
  144 KiB). The default catalog is 136042 bytes for 33 tools; all features
  give 149383 bytes for 37.

## [2.11.1] - 2026-11-30

Pins `librus-python-api==1.12.1`. The tool catalog is unchanged.

### Fixed

- `get_school_year_archive` no longer fails with `UNSUPPORTED_CAPABILITY`
  once Synergia has filled the archive with the previous school year and a
  grade row holds marks for one year and descriptive text for another. Each
  year lists that row under `subjects` or `descriptive` by its own cells.

## [2.11.0] - 2026-11-24

Pins `librus-python-api==1.12.0`. `get_subject_frequency` gains one output
field, `unresolved`; reconnect the assistant to refresh its tool catalog.

These come from checking each tool in #136 against public Librus clients
before the next run on that login, not from a new report.

### Added

- `get_subject_frequency` returns `unresolved`, a frequency measure of the
  records whose lesson or subject Librus does not give, or `null` when every
  record resolved. Such a lesson or subject used to fail the whole call.

### Fixed

- `get_attendance_frequency` and `get_subject_frequency` count a school's own
  attendance types as the standard type the school's type list names for them.
  Before, any such type was `unknown`, and every ratio was `null`.
- `get_grades` and `get_grades_window` no longer fail with `PARSE` when a
  grade's comment, skill or grading-area text holds a line such as
  `Word: text`; the line stays part of the text.
- A gateway validation failure in the diagnostics groups errors that repeat
  across records, such as `Attendances[*].Id string_pattern_mismatch x4`, so a
  different failing field is no longer hidden.

## [2.10.5] - 2026-11-23

Pins `librus-python-api==1.11.5`. The tool catalog is unchanged.

Thank you again, @mpietson, for rerunning #136 on 2.10.4: the `wire` line and
the `LIMIT` site named both of these.

### Fixed

- `get_attendance_frequency` and `get_subject_frequency` no longer fail with
  `PARSE` when the attendance gateway returns records whose ID is not a number.
  The ID is now read as an opaque token; it only detects duplicate records.
- `get_grades` and `get_grades_window` no longer fail with `LIMIT` on a grade
  whose tooltip has more than 32 lines. The bound of 32 now counts fields, and
  blank lines count toward nothing; non-blank lines have a bound of 256.

## [2.10.4] - 2026-11-23

Pins `librus-python-api==1.11.4`. The tool catalog is unchanged.

Thank you, @mpietson, for #136: the `check-tools` output with both diagnostic
variables pointed at every one of these.

### Fixed

- The message tools (`get_messages`, `get_recipient_types`,
  `get_message_correspondents`, `get_teacher_subjects`,
  `get_message_unread_counts`) no longer fail with `UNSUPPORTED_CAPABILITY`
  after a call that ended the Synergia session, such as `get_justifications`.
  Librus answered the messages sign-in with its logged-out page; the server
  now signs in again once and continues (librus-python-api#201). Sending is
  unchanged and never signs in again by itself.
- `get_justifications` returns `VIEW_DISABLED` instead of `PARSE` on a parent
  login whose school has e-Justifications switched off.
- `get_grades` and `get_grades_window` read a descriptive grade whose skill
  (`Umiejętność`) or area (`Obszar oceniania`) wraps onto a second tooltip line.
- `get_subject_frequency` no longer fails with `LIMIT` above 256 distinct
  lessons in a window (librus-python-api#199).
- `get_completed_lessons` fails with `PARSE` instead of returning a partial
  list when the page's item range contradicts its page count
  (librus-python-api#196).

### Changed

- When the attendance gateway's answer fails validation, the error's `at` names
  the field and rule, such as `wire Attendances[3].Lesson missing`, with no
  values. `get_attendance_frequency` and `get_subject_frequency` use it.

## [2.10.3] - 2026-11-22

Pins `librus-python-api==1.11.3`. The tool catalog is unchanged.

### Fixed

- `get_final_grades` never returns behaviour points as a final grade. When a
  merged `Zachowanie` cell also covers a current-grades column, it holds the
  behaviour points, and API 1.11.3 now fails with `PARSE` (with `at` naming
  the cell) instead of reading it as the midterm, predicted or annual grade
  (librus-python-api#192). Layouts seen live read as before; `get_grades` and
  `get_grades_window` are unchanged.

## [2.10.2] - 2026-11-21

Pins `librus-python-api==1.11.2`. The tool catalog is unchanged; error
results changed shape, see below.

Thank you, @emce, for librus-python-api#189 and the column count that located
it.

### Fixed

- Grades: at one school the `Zachowanie` row ends with a cell that spans one
  column past the grade table, so `get_grades`, `get_grades_window` and
  `get_final_grades` failed with `PARSE` for those logins. API 1.11.2 reads
  that exact layout (krzysztofbury/librus-python-api#189).
- Error results are text only, without `structuredContent`. Hosts on the
  TypeScript MCP SDK 1.x validate `structuredContent` against the tool's
  output schema even on an error, so they showed `Structured content does not
  match the tool's output schema` in place of every error and hid its `code`,
  `where` and `versions`. The text block holds the same JSON as before. A
  client that read the error from `structuredContent` now reads the text.

### Added

- An error for a page the library could not read (`PARSE`,
  `UNSUPPORTED_CAPABILITY`, `INTERNAL_ERROR`) has `at`: where in the page it
  failed, as the masked element path and the column counts compared, such as
  `table.stretch.decorated[1] > tbody[1] > tr.bolded.line0[2] > td.center[7];
  cells 7, columns 11, width 10`. No page text or values. The server's
  standard error line and `check-tools` show it too.

### Changed

- README troubleshooting is one path: copy the error, then run
  `inspect-page` if asked. It names both hosts' schema-error messages.
- Release verification installs the locked dependencies from a PEP 751
  `pylock.toml` with hashes, so a just-published API version no longer fails
  while PyPI's index catches up (#128). Post-release checks go into the
  release notes at once and into DISTRIBUTION.md with the next change (#130).

## [2.10.1] - 2026-11-21

Pins `librus-python-api==1.11.1`. The tool catalog is unchanged.

### Fixed

- Windows: with several server processes sharing one state directory, such
  as one per agent host session, a tool could fail with `STORAGE`, including
  `send_message` after the message was dispatched. Between the store's check
  of SQLite's rollback journal and its open, another process's commit could
  delete the journal. API 1.11.1 treats a journal that is gone as absent, as
  on Linux and macOS (krzysztofbury/librus-python-api#187).

### Changed

- CI requires the Windows on ARM installed-wheel job on every pull request.

## [2.10.0] - 2026-11-21

Pins `librus-python-api==1.11.0`. With sending enabled, refresh the host's
tool catalog: `send_message`'s `reason` can now be `temporarily_unavailable`.
The default catalog is unchanged. 2.9.1 was tagged but never published; its
changes are part of this release.

Thank you, @mpietson, for #121 and the libxml2 error counts that located it.

### Fixed

- Windows: every tool that reads a Synergia page failed with `PARSE`,
  because lxml's Windows wheels bundle libxml2 2.11.9 (#121). API 1.10.3
  accepts the repairs that version reports and decodes `&nbsp` without `;` as
  the Linux and macOS wheels do; on four live logins every `check-tools`
  result was the same with both libxml2 versions.
- API 1.10.3: a grades page whose detail table holds one `Brak ocen` row and
  no period headings no longer fails the read
  (krzysztofbury/librus-python-api#184).
- `get_school_year_archive` failed with `PARSE` while Synergia fills the
  archive with the previous school year. With API 1.11.0 it returns the new
  error code `TEMPORARILY_UNAVAILABLE`: only this view is unavailable for now,
  the rest of Librus works, and a later call can succeed. `MAINTENANCE` still
  means Librus itself is down.
- `check-tools` reports `TEMPORARILY_UNAVAILABLE` as unavailable on the
  login, not as a failed check. `scripts/qualify_native.py` records it and
  goes on with the login, as it does for `VIEW_DISABLED`.

### Changed

- README: on Windows on ARM, run the x64 Python
  (`--python cpython-3.14-windows-x86_64-none`). `cryptography`, which the MCP
  SDK needs, has no Windows ARM64 wheels since 46.0.4; `--no-build` would fall
  back to 46.0.3, which has known security advisories.
- CI also verifies the installed wheel on a Windows ARM64 runner with that
  Python. The API's CI and release qualification run its full suite on
  Windows x64 and ARM64.

## [2.9.0] - 2026-11-17

Pins `librus-python-api==1.10.2`. Refresh the host's tool catalog:
`get_agenda` and `get_homework` gain `cursor` and `limit`, and their
`pagination` changes shape.

### Fixed

- `get_agenda` and `get_homework` returned `LIMIT` and no items when a month
  or range held a lot of text (#117). They now page like `get_announcements`:
  `limit` (default 256) and a source-bound `cursor`, and a page also ends
  before it would push the result over 512 KiB (`pagination.reason`
  `size_limit`). A cursor is bound to its month or date range; with the
  default homework range, pass the returned `date_from` and `date_to` with the
  cursor.
- The upgrade guide, the SPEC title and the behaviour-notes notice no longer
  name 2.0 or 2.1 (#118).
- API 1.10.2: a date whose weekday label names another day and a
  completed-lesson subject/teacher cell with more than one comma now fail as
  `PARSE` instead of being read; a failed attendance metadata collection is
  read again on the next call instead of being cached as empty for an hour;
  both caches drop the entry refreshed longest ago.

### Changed

- The default catalog budget is 132 KiB (was 128); the paging inputs and
  outputs add about 1.1 KB per tool. The all-feature budget stays 144 KiB.

## [2.8.1] - 2026-11-15

Pins `librus-python-api==1.10.1`. No tool, schema or configuration changes;
the host's tool catalog stays the same.

### Fixed

- `get_grades` and `get_grades_window` failed with `UNSUPPORTED_CAPABILITY`
  for schools whose descriptive grading table shows grades as boxes, such as
  `O` or `C+` (librus-python-api#173). Those grades are now descriptive items
  with their date, teacher, comment and the tooltip's grading area and skill
  in `metadata`, and no extra Librus request is made for them.

### Changed

- Dependency updates from #114 (pydantic 2.14, uvicorn 0.54 and others) ship
  in this release.

## [2.8.0] - 2026-11-14

Pins `librus-python-api==1.10.0`. Refresh the host's tool catalog for the new
`get_justifications` tool. Grade results gain an optional field; a host that
keeps an old catalog still validates results (see MCP_CONTRACT.md, output
schema evolution).

### Added

- `get_justifications` (#102): on a parent login, the absence justifications
  sent through e-usprawiedliwienia in the window Librus shows by default
  (about the last month), with period, absence count, content, notified
  teachers, sent time, status and who decided it. Student logins get
  `UNSUPPORTED_CAPABILITY` without a request. The catalog has 32 default
  tools (36 with sending, 28 minimal); refresh the host's tool catalog.
  `check-tools` and the live qualifier's `v21` phase include it.

- `get_grades` and `get_grades_window` gain `behaviour_points`: the
  `Zachowanie` row's points per semester, apart from grade `items` (#103,
  API 1.10.0 `behaviour_points`). Each item has its `tally`, the number the
  cell shows, which is not interpreted, summed or compared with the entries,
  and its `entries`, each with `points`, `detail_id`, `category`, `day` and
  the tooltip's labelled lines in `metadata`. The list is empty on a page
  without points, and every page of a result carries it. In a window an item
  keeps only its entries dated in the range, and an item without one is left
  out. Grade items and cursors do not change; the field is
  optional, so a host with an older catalog still validates results.

- Agent workflow files: `.agents/cos.json` points the chief-of-staff role at
  the Librus project board for this repository and `librus-python-api`,
  `.agents/escalation.md` lists what the approver role must hand to the owner,
  and `.agents/retro.jsonl` keeps the retro history in the repository (union
  merge in `.gitattributes`).

### Changed

- `AGENTS.md` points reviews and test work at the `reviewer` and `developer`
  role skills, which replaced the `pair-programmer` and `test-audit` skills.
- Dependencies resolve only from releases at least 7 days old: a rolling
  `exclude-newer = "7 days"` replaces the fixed 2026-10-15 cutoff, so the lock
  no longer goes stale between manual bumps. Dependabot now proposes Python
  updates with a 7-day cooldown (`librus-python-api` stays pinned by hand),
  and the dependency-drift check stays inside the same window. The MCP bundle
  records its build time as a fixed cutoff, so hosts need no newer uv.
- `librus-python-api` is exempt from that window (`exclude-newer-package`
  `false`), so a new API release resolves as soon as it is on PyPI; its
  version stays pinned exactly and its dependencies stay windowed.
- A smaller tool catalog (126132 to 124930 bytes by default): the date-time
  and time patterns use plain groups, and the `FormativeGrade` and
  `GradeSummaryValue` docstrings, which repeated the grade tool descriptions,
  are no longer published.

## [2.7.0] - 2026-11-08

Pins `librus-python-api==1.9.0`. Thank you, @nawa,
for raising #88 with the markup and the use case. Grade items gain optional
fields; a host that keeps an old catalog still validates results (see
MCP_CONTRACT.md, output schema evolution). Restart grade cursors from 2.6.0.

### Added

- Grade items from `get_grades` and `get_grades_window` carry `grade_id`,
  the grade's own Librus ID from its detail link (API `grade_id`). It is the
  same across reads and scopes, so a client can key a grade by it instead of
  a hash of its fields, and two identical grades stay apart. It is null for
  formative mirrors (they keep `formative_id`), point entries and grades
  without a link. It is a different ID from a formative row's
  `assessment.detail_id` (#88).
- In the `all` scope, `corrects` lists the `grade_id`s a correction
  replaces and `corrected_by` the later corrections of a grade, read from
  the brackets Librus draws around a corrected grade and its corrections
  (`[1 5]`). Both are empty lists for a grade with a `grade_id` and no
  bracket. They are null, meaning unknown rather than "not corrected", for a
  grade without a `grade_id` and in the `week` and `last_login` scopes,
  which show no brackets. A correction's `Poprawa oceny` line in `metadata`
  never creates a link. In `get_grades_window` the link stays whole when
  only one of the grades is in the range, so `corrects` or `corrected_by`
  can name a grade outside `items` (#88).

### Changed

- A correction bracket in a layout not seen live makes the grade tools fail
  with `PARSE` instead of returning the grades without the link (API 1.9.0).

### Fixed

- Docs: 2.6.0 described a week-scope grade whose `Poprawa oceny` line
  repeats as correcting two grades. Both lines name the same original; the
  repeat is not a list of corrected grades. Parsing is unchanged.

## [2.6.0] - 2026-11-08

Pins `librus-python-api==1.8.4`. Refresh the host's tool catalog:
`get_announcements` gains inputs and a `pagination` that can be truncated.

### Fixed

- `get_announcements` pages with `limit` (default 256, so a collection that
  fitted before still arrives whole) and a source-bound `cursor`, like the
  archive tools (#90). A collection the API accepts could exceed the 512 KiB
  result cap once its text was sent twice (compact text and
  `structuredContent`), and failed as `LIMIT` with no smaller request
  possible. A page now ends before it outgrows the cap, with
  `pagination.reason` `size_limit`; its first item is always returned. Only
  a single announcement over the cap on its own, which takes tens of
  thousands of control characters, is still `LIMIT`.
- `get_new_notifications` asking for new calendar events without
  `allow_consume_events=true`, with no stored batch to replay, returns
  `CONSENT_REQUIRED` with `requires: allow_consume_events` instead of
  `INVALID_INPUT` (#91, API 1.8.4). Nothing is read from Librus. Repeated
  categories and other bad input stay `INVALID_INPUT`.
- `librus-mcp check-tools` checks what its documentation says (#89): every
  tool callable without a reference, with dates derived from today in
  Europe/Warsaw for `get_timetable`, `get_agenda` and `get_completed_lessons`,
  and `list_accounts` once. It used to call five grade and attendance tools.
  Modern-only tools are skipped on legacy logins and `VIEW_DISABLED` or
  `MODULE_UNAVAILABLE` is reported as unavailable, not as a failure. The
  local `get_notification_status` and `get_send_history` are checked too.
  Tools that need a reference or have an effect are never called: the detail
  tools, `get_message_content`, `get_recipient_choices`, `get_recipients`,
  `download_attachment`, `get_new_notifications`,
  `acknowledge_notifications`, `preview_message`, `send_message` and
  `get_send_outcome`. Naming one with `--tool` is refused before any read.
- Grade notifications and `get_grades`/`get_grades_window` in the week and
  last-login scopes fail on a new-schema descriptive table layout that the all
  scope already rejected, instead of returning summaries or nothing (API #123).
- Grade tools no longer fail with `PARSE` on two layouts found by this
  release's live check on two of the owner's logins (API 1.8.4; 2.5.3 fails
  the same way): a formative grade whose tooltip has a multi-line assessment
  text, which broke every scope, and a grade correcting two grades, whose
  `Poprawa oceny` line repeats in the week scope. The text continues `Ocena`
  in `metadata`; repeated corrections are one pair joined by a newline.

## [2.5.3] - 2026-11-06

Pins `librus-python-api==1.8.3`. Reports from the community; thank you,
@wiktorw and @Witoso. Successful result shapes are unchanged.

### Fixed

- `get_announcements` and the announcements notification category return an
  empty list for the "Aktualnie brak ogłoszeń" page instead of `PARSE`, which
  also stopped notification polls (API #120, reported by @Witoso).
- Grade reads no longer fail at two layouts, both reported by @wiktorw: a
  behaviour row holding grade symbols such as `wz` (API #114), which broke
  every grade tool and the grades notification category, and a new descriptive
  table the page already filled in (API #115), which broke `get_grades` and
  `get_grades_window` in the all scope. Behaviour symbols are `numeric` items
  whose `category` is the tooltip's first line, such as `wzorowe`; filled
  descriptive cells are `descriptive_summaries`.
- `get_attendance`, `get_attendance_window` and the attendance notification
  category no longer fail with `PARSE` on an absence excused through the
  e-Usprawiedliwienia module (API 1.8.3). Its tooltip notice is a `metadata`
  pair `["Usprawiedliwienie", "dodane za pomocą modułu e-Usprawiedliwienia"]`.
  Found in the live check for this release on two of the owner's logins.
- Grade continuation cursors no longer always return `STALE_CURSOR` when
  Librus lists one cell's grades in a different order on each read, seen live
  on 2026-11-06. `get_grades` and `get_grades_window` order items within a
  subject by semester, day and content instead of page order.

### Changed

- `get_recipient_types` and `get_recipient_choices` are annotated as not
  read-only and not destructive, like `get_recipients`: on legacy accounts they
  select a Librus messaging view (#66). Refresh the host's tool catalog.
- MIGRATION_2_0.md and the README state that going back to 1.x is supported
  only by restoring a copy of the state directory made before upgrading (#54).
- AGENTS.md lists what does not count as evidence and when to ask for a
  pair-programmer review (#71).

## [2.5.2] - 2026-11-01

Fixes from the 2026-11-01 audit on API 1.8.2. Successful result shapes are
unchanged.

### Fixed

- A cancelled mailbox read or a reached limit keeps the mailbox session (API
  1.8.2), so the next mailbox call needs no new launch.
- Adopting 1.x notification files with all 1000 archive names taken returns
  `STORAGE` and leaves the source in place; it used to replace the file kept at
  `.999`.
- The configuration ownership check uses the effective uid, like every other
  private-file check.

### Changed

- `get_agenda` publishes `year` as 2001-2100, the range the API accepts; other
  years already failed with `INVALID_INPUT`. Refresh the host's tool catalog to
  see the new bounds.
- Pins API 1.8.2, whose `User-Agent` carries the package version.

## [2.5.1] - 2026-10-29

Session recovery, lucky number and clearer reports from API 1.8.1, `get_timetable` takes any
date in the week, and reading a received message no longer needs a separate
consent unless the operator asks for it. Successful result shapes are
unchanged.

### Fixed

- After Librus forgot the server's session, every tool failed with `PARSE`
  until the server was restarted: Librus answers such a session with a "Brak
  dostępu" page, not a login redirect. API 1.8.1 recognizes that page, signs
  in again and repeats the read once. This was the `PARSE at
  parsers:parse_profile` a tester saw on `get_student_information` and
  `get_new_notifications`.
- `get_student_information` returns the lucky number. Every 2.x release
  reported it as unavailable because the library looked for markup the page
  does not use. A "?" shown by schools without lucky numbers stays
  unavailable.

- `get_timetable` accepts any date in the week and reads that week; its
  result's `monday` names the week. Earlier releases rejected any day other
  than a Monday with `INVALID_INPUT`, which agents asking for "today" hit.

### Changed

- `get_message_content` opens a received message, and Librus marks it read,
  without `allow_mark_read`, as the Librus app does. Agents asked to read a
  message reported it as unreadable when they left the consent out. The new
  `mark_read_consent` feature restores the earlier behaviour: each open needs
  `allow_mark_read=true`. `allow_mark_read=false` always leaves the message
  unopened.
- A refused received open returns `CONSENT_REQUIRED` with
  `"requires": "allow_mark_read"` instead of `INVALID_INPUT`, so an agent asks
  the user. Nothing is requested from Librus. A client that matches error codes
  sees the new code.

### Added

- `librus-mcp inspect-page profile FILE` checks a saved information page
  (`/informacja`, used by `get_student_information`). A page source saved as
  a macOS TextEdit document is named as such instead of failing as a layout.
- `LIBRUS_MCP_LOG_OPERATIONS=1` lines add `status=`, the HTTP status of the
  operation's last checked Librus response.
- With `LIBRUS_MCP_DIAGNOSE_FAILURES=1`, a failure on a whole page (such as a
  page without the expected table) is summarized as its notices and table
  rows, with known labels by name and other text as lengths, instead of the
  start of the page head.
- README: which page to save for each tool, how to save a page source on
  macOS, and what to send when a saved page passes `inspect-page` but the tool
  still fails.

## [2.5.0] - 2026-10-28

Failures say where they happened, output schemas tolerate fields added later,
and schools on the new descriptive grading schema get their descriptive
grades. Inputs are unchanged; other successful results are unchanged.

### Added

- Error results add `where`, the failure's code locations (for example
  `markup:tooltip_fields:113`, the original site last), and `versions`
  (`{"mcp":...,"api":...}`); `INTERNAL_ERROR` adds the exception class name.
  No alias, argument, message or school data is included.
- Each failed call writes a line to standard error with the tool, code,
  locations and versions; a tool name the client made up is shown as
  "unknown tool". `LIBRUS_MCP_DIAGNOSE_FAILURES=1` also writes the
  masked page structure around the failure.
- `librus-mcp inspect-page {grades,final-grades} FILE` parses a saved page or
  copied table offline, without configuration, and prints counts or the
  failure report, with all page text and values masked.
- `LIBRUS_MCP_LOG_OPERATIONS=1` writes one standard-error line per Librus read:
  operation, outcome, time, request and byte counts, and failure code
  locations from the library's diagnostic events. Off by default.
- `librus-mcp check-tools` calls the read tools for every configured login
  through a real MCP client session and checks each result against the
  published schema as hosts do. A mismatch is reported as a result path, the
  schema rule and the value type, never the value, so the cause of a host's
  `Invalid structured content` error can be shared.
- README troubleshooting: the stale-catalog error and how to report a layout.
- Schools on the new descriptive grading schema (an empty subject table whose
  grades load from gateway JSON) get those grades as `descriptive` items in
  `get_grades` (default `all` scope) and `get_grades_window`, from API 1.8.0.
  The routes and fields are source-informed; an authorized live read parsed
  populated records on one school's login.

### Changed

- Output schemas no longer publish `additionalProperties: false`, so a host
  that keeps an older catalog accepts results with fields added later. Hosts
  that cached a 2.3 catalog still need one reload for 2.4's `point` grades
  (Hermes: `/reload-mcp`). Input schemas are unchanged.
- Pins librus-python-api 1.8.0 (failure diagnostics, gateway descriptive
  grades).
- The catalog measures 123615 bytes for 31 default tools and 136927 bytes for
  35 tools, within the 128 and 144 KiB budgets.

## [2.4.1] - 2026-10-27

Grade fixes from API 1.7.1. Tools, inputs and results are unchanged.

### Fixed

- `get_grades`, `get_grades_window` and grade notifications failed with
  `PARSE` for any account with a multi-line teacher comment on a grade, in
  every 2.x release. The comment is now returned with its line breaks.
- The real point-grade page of the school that reported 2.4.0 failed every
  grade tool: a formative entry among the point entries, an over-wide empty
  footer and period titles split by a line break. Point midterm grades are
  now read, and the formative entry is its formative row's mirror.
- Formative assessments whose text has line breaks no longer fail.

## [2.4.0] - 2026-10-27

Point grades. Accounts at schools that grade in points or percentages
("Oceny punktowe") got `PARSE` from every grade tool and from grade
notifications; they now get their grades. For schools without point grades,
tools, inputs and results are unchanged apart from an empty `point_results`.

### Added

- `get_grades` and `get_grades_window` return point entries with
  `record_type: "point"`. `raw` is the score and `category` names its scale,
  such as `(0-100)`; it is not a grade symbol.
- `get_grades` has `point_results`: the school's period results ("Wyn.I") for
  point subjects, on the score scale. They are never mixed into `averages`.

### Changed

- `get_final_grades` includes point subjects when the point table has titled
  summary columns.
- Grade notifications carry point entries as numeric grades; their detail
  link, `category` scale and "Licz do wyniku" metadata identify them.
- API 1.7.0 recognises the point table beside, or instead of, the ordinary
  grade table. The layout was established offline from an affected user's
  screenshot and a public issue report on another Librus client; a live check
  on an account with point grades is pending.
- The catalog measures 126051 bytes for 31 default tools and
  139595 bytes for 35 tools, within the 128 and 144 KiB budgets.

## [2.3.1] - 2026-10-27

Clearer tool definitions for agents. Tool names, titles, annotations, inputs
and results are unchanged apart from descriptions and an equivalent alias
pattern.

### Changed

- Every tool description now starts with what the tool returns, names the tool
  to use instead where two overlap, and says when a call changes the view,
  week, month or date range that Librus remembers for the login. Terms such as
  "stage/replay", "bound type" and "source drift" are gone.
- Every input parameter has a description. In 2.3.0 only four tools described
  `account_alias`, because a second definition of the alias type had none.
- The `account_alias` pattern has a shorter form that accepts exactly the same
  strings. The catalog measures 125729 bytes for 31 default tools and 139273
  bytes for 35 tools, within the 128 and 144 KiB budgets.
- A hung test in the source suite fails after two minutes, and every CI and
  release job has a timeout. AGENTS.md describes the project rules for coding agents.

## [2.3.0] - 2026-10-26

New ways to install and run the server. Tools, inputs and results are
unchanged; existing configuration, context keys and state keep working.

### Added

- **Self-hosted HTTP transport.** `--transport http` serves streamable HTTP at
  `/mcp` for agents on other machines you control. Every request needs a bearer
  token from `LIBRUS_MCP_TOKEN` or the private `LIBRUS_MCP_TOKEN_FILE`; the
  server refuses to start without one. `--generate-token` creates a token,
  `--host` (or `LIBRUS_MCP_HOST`) and `--port` choose the address (default
  `127.0.0.1:8000`) and `--allowed-host` restricts the Host header, where
  `NAME:*` accepts `NAME` with any port or none. Sessions are stateless, request
  bodies are capped at 1 MiB and there is no TLS in process: use a reverse proxy
  or a private network. One token grants every configured login.
- **Container image** `ghcr.io/krzysztofbury/librus-mcp` for amd64 and arm64.
  It runs as an unprivileged user, keeps state in `/data`, serves stdio by
  default and HTTP on every container interface with `--transport http`.
  Release images install the exact wheel published to PyPI and are verified
  after they are pushed. README.md has a Docker Compose
  setup with a multi-login configuration file and a Hermes Agent example.
- **Desktop bundle** `librus-mcp-2.3.0.mcpb` on each GitHub release (preview):
  one-click install in apps that support MCP Bundles, with the login and
  password entered in the app. It installs Python 3.14 and the exact dependency
  versions this release was tested with.
- **MCP Registry listing** as `io.github.krzysztofbury/librus-mcp`, with the
  PyPI package, the container image and the bundle, published by the release
  workflow.
- **One login from environment variables**: `LIBRUS_USERNAME` and
  `LIBRUS_PASSWORD`, optionally `LIBRUS_ALIAS` (default `librus`). Empty values
  count as unset; combining them with `LIBRUS_CONFIG` or `LIBRUS_ACCOUNTS`
  fails at startup. Several logins still use the configuration file or
  `LIBRUS_ACCOUNTS`.
- Every tool has a display title, and every tool that is not read-only states
  whether it is destructive. Tools that only change Librus's remembered view,
  `preview_message` and `download_attachment` are not destructive; opening a
  received message, sending, polling and acknowledging notifications are.
- [PRIVACY.md](PRIVACY.md) and [DISTRIBUTION.md](DISTRIBUTION.md).

### Changed

- Without any configuration the server now says which sources it accepts,
  instead of reporting an unreadable file.
- A configuration file that others can read on a read-only mount, as in a
  container, now reports that its mode must be 0600 instead of a generic read
  error. Errors about the token file name the token file.
- `account_alias` inputs describe themselves as the alias from `list_accounts`.
- The catalog measures 120521 bytes for 31 default tools and 133772 bytes for 35
  tools, within the 128 and 144 KiB budgets.

## [2.2.2] - 2026-10-26

### Security

- Pin API 1.6.4, which fixes a denial of service in message body rendering
  (GHSA-c9qq-qqr2-hf23). With 1.6.3, `get_message_content` on a crafted body of
  a few hundred bytes, which any Librus user can send, blocked the server for
  minutes. Tools, schemas and outputs are unchanged.
- Publishing uses pypi-publish 1.14.3. Releases up to 1.14.2 trusted the revoked
  emSign root CA in the Sigstore chain used for Trusted Publishing
  (GHSA-5xjx-3w67-w9x9). CI and publishing use setup-uv 10.3.2.

### Changed

- SECURITY.md adds GitHub private vulnerability reporting beside email and lists
  the repository protections; Dependabot's Actions updates run on a fixed Monday
  schedule.

## [2.2.1] - 2026-10-25

### Fixed

- Restore the optional `attachment_ref.archived` input of `download_attachment`.
  2.2.0 removed it on the premise that it duplicated the message reference's
  `archived` field, but it is the file's own namespace: a current-mailbox
  message's detail can place its attachments in the archive, and
  `get_message_content` reports that on each attachment reference. In 2.2.0
  those files were requested from the current route, the archive route was
  unreachable, and clients forwarding the reported flag got `INVALID_INPUT`.
  Every 2.1.3 call works again. When omitted, the namespace still follows the
  message reference (the #57 fix), and an archive message with
  `archived=false` is rejected before any request.

## [2.2.0] - 2026-10-25

### Breaking changes

- `download_attachment` no longer accepts `attachment_ref.archived`. The
  message reference's own `archived` field, as returned by `get_messages`, now
  selects the current or archive mailbox. Clients that sent the outer field must
  omit it and refresh the tool catalog; it is rejected with `INVALID_INPUT`
  before any request, even when it matched (#57, #58).

### Fixed

- An archive message reference passed to `download_attachment` without the
  outer flag requested the current mailbox's attachment route, and a current
  reference with the flag set requested the archive route (#57, #58).

### Security

- Lock opentelemetry-api 1.45.1 (GHSA-xcq7-p3pf-p88h, quadratic-time parsing of
  an unbounded `tracestate` header). It is pulled in by the MCP SDK and not used
  on stdio. `pip-audit` of the full lock reports no known vulnerabilities.
- Update the pinned `astral-sh/setup-uv` action to 10.3.0 (#55).

## [2.1.3] - 2026-10-22

### Security

- Pin native API 1.6.3, which requires `aiohttp>=3.14.4`. Earlier 3.14 releases
  could send a Secure cookie from the shared jar over plain HTTP
  (GHSA-494j-54xm-rwp3) and let a subdomain strip a parent-domain cookie's
  host-only flag (GHSA-gx76-c99x-2c96).
- Require `mcp>=2.2.0`. Earlier 2.x releases never reclaimed idle Streamable
  HTTP sessions (GHSA-84m7-p3x7-pcfv). This server only uses stdio, so it was
  not reachable here, but `uvx` installs can no longer resolve the affected
  range.
- Lock aiohttp 3.14.5, mcp and mcp-types 2.3.0, multidict 6.9.1 (reference leak,
  GHSA-54p9-h82j-f925), PyJWT 2.15.1 (14 advisories in the MCP SDK's HTTP auth
  path, unused on stdio) and yarl 1.25.1. `pip-audit` of the full lock reports
  no known vulnerabilities.
- Pin uv 0.13.5 in CI and publishing. uv 0.12.7 trusted a compromised CA root
  (GHSA-hq85-5cpj-mr62) and could write outside the install prefix on Windows
  (GHSA-2cv4-cqwr-gwf7). The lockfile format revision moves from 3 to 5, and
  the project quarantine cutoff moves to 2026-10-15.

## [2.1.2] - 2026-10-19

### Fixed

- Pin native API 1.6.2. `get_grades` and `get_grades_window` no longer fail for
  schools that score behaviour (`Zachowanie`) with points. The points are
  validated and left out of the grade results, because they are not grades.
  `get_completed_lessons` accepts the item range, date-filter table, `e-Tablica`
  column, closing spacer row and bold subject cell seen in another school's
  layout, and splits subject and teacher correctly there.

### Changed

- Share one numeric-grade projection between both grade tools and drop
  unreachable guards. Published schemas and results are unchanged.
- Remove unused 1.x tooling leftovers (`secrets.json.template`, the
  `measure_tools.py --contracts` and `qualify_native.py --first-account-from`
  options) and finished 2.0 planning documents (`TODO.md`, `MCP_2_0_PLAN.md`).
- Share one release version reader and error type in release verification,
  stop persisting checkout credentials in the publish job, and update pinned
  GitHub Actions.

## [2.1.1] - 2026-10-12

### Fixed

- Publish offset-free school clock values with an ISO time pattern instead of
  RFC 3339 `format: time`, which strict hosts reject without a timezone offset.
  Timetable lesson and recess times retain their original values.
- Pin native API 1.6.1, fixing grade dates with the Sunday suffix `nd.` and
  calendar months containing closure events. Both `nd.` and `ndz.` work; closure
  events keep their date and text without an incorrect ordinary-detail reference.
- Validate academic stdio results against published schemas with strict clock
  format checks, covering the host-validation failure previously missed by the
  default Python JSON Schema time checker.

## [2.1.0] - 2026-10-09

### Added

- `get_school_year_archive` pages earlier school years and achievements, preserving
  native marks, descriptive text, raw behaviour fields and absence counts.
- `get_class_free_days` pages native civil-date and optional lesson ranges.
- Modern-only `get_message_correspondents`, `get_teacher_subjects` and
  `get_message_unread_counts` expose bounded discovery and current/archive counters.
- `get_messages` accepts `archived`, a context/account/folder-bound `correspondent`
  and received-only `unread_only`. Query fields round-trip in cursors and results;
  archived references remain archive-bound. Archived content and archive filters
  return `UNSUPPORTED_CAPABILITY`; legacy accounts have no modern fallback.
- Both grade tools include `record_type="formative"` items with a typed
  `assessment`, including observation-card rows. Numeric/descriptive items expose
  `formative_id` to identify mirrors. All item types share one pagination limit;
  date windows apply to formative items too. Formative view semantics remain
  unverified, and standalone formative notifications are not added.
- Bounded, redacted `--phase v21` live qualification, including continuation and
  correspondent filters. Qualification explicitly disables optional stores/files
  and sends instead of inheriting the server's default-on features.

### Changed

- Pin `librus-python-api==1.6.0` (previously 1.0.2). Existing legacy sent-message
  content now accepts recipient receipts with a class-label column and exposes
  `recipient_class`. Native module-unavailable outcomes pass through as the
  redacted `MODULE_UNAVAILABLE` MCP error, distinct from access denial.
- Catalogs have 31 default, 35 all-feature and 27 minimal tools. The default
  catalog budget remains 128 KiB; the all-feature budget becomes 144 KiB.
  Complete duplicated results remain capped at 512 KiB without silent truncation.
- Unknown formative page markup now fails the grades read instead of being
  silently ignored by the API. Existing configuration and durable stores are reused;
  consumers matching grade item variants must handle `formative`.

## [2.0.1] - 2026-10-06

### Fixed

- Publish date-time fields as an ISO 8601 pattern with an optional offset instead
  of `format: date-time`. Message and homework times are school wall time
  without an offset, so hosts that enforce RFC 3339 (such as Claude Code)
  rejected every `get_messages`, `get_message_content` and
  `get_new_notifications` result.

## [2.0.0] - 2026-10-06

### Setup without operator steps

- Create and reuse a persistent context key in `state_dir/context.key` when none
  is configured. An explicit key still wins; a damaged key file stops startup
  instead of being replaced.
- Restrict the current user's own shared configuration file (0600) and state/
  download directories (0700) in place on POSIX, with a notice, instead of
  refusing to start. Files owned by others, symlinks and special files still fail.
- Adopt 1.x notification files on an account's first poll: import consumed but
  undelivered agenda events, start the native baseline from Librus' own "new"
  views and move the originals to `state_dir/legacy-1x`. Malformed files stay in
  place and keep that account's polls blocked.
- Keep notifications and attachments on by default, as in 1.x; sending stays
  opt-in. The default catalog is 26 tools, within a 128 KiB budget.
- Accept the 1.x default `~/.config/librus-mcp/secrets.json` when `config.json`
  is absent, and ignore the removed `behaviour_notes` setting with a notice.
- Page `get_grades` and `get_attendance` with `limit`/`cursor` (grade averages on
  every page), so whole-year results stay within the response limit.
- Report a completed send even if the follow-up local outcome read fails
  (`durable: null`; `get_send_outcome` has the record).
- Require `librus-python-api==1.0.2`. 1.0.1 bounds subject-frequency requests
  (1.0.0 failed with `LIMIT` for students with about 15 or more subjects), and
  1.0.2 raises the shared request policy to 10 requests/second, burst 20 and
  four in flight (one per login).
- Publish tool schemas without generated `title` annotations: the default tool
  list shrinks from about 115 KB to 93 KB with identical validation.

- License the independent native package under MIT after the source/dependency
  review. Preserve unshipped apix-era references under GPL-3.0-only and leave
  historical release licenses untouched.
- Qualify both messaging backends, dispatch cancellation/disconnects, explicit
  notification uncertainty recovery and interrupted migration manifests offline.
- Harden Windows credential-file reads with pinned local-NTFS handles and
  conservative private ACL checks. Snapshot failures after native file publication
  return the complete local file instead of reporting a failed transfer.
- Create absent private ancestors of the state/download directories, so enabling a
  durable feature with the default `~/.librus-mcp` paths works on a fresh host.
  Unusable existing directories stop startup with one redacted line instead of a
  lifespan traceback; permissions are still never repaired implicitly.
- Serialize the text duplicate of typed results as compact JSON. It carries the
  same value as `structuredContent` and is about 40% smaller for live grade and
  timetable reads.
- Align the publishing workflow with native CI: native lint paths, strict typing
  and audited sdist rebuild with installed consumer acceptance before publication.

### Breaking changes

- Replace the `librus-apix` backend with the independently implemented
  `librus-python-api`. **All versions before 2.0 use `librus-apix`; 2.0 serves
  exclusively through the native API, without an apix dependency or fallback.**
- Rename the installed Python package to `librus_mcp`, retaining the `librus-mcp`
  console command via `librus_mcp.cli:main`.
- Replace `list_students` / `student_alias` with `list_accounts` / `account_alias`,
  and grade/attendance `sort_by` with `scope`. Return explicit typed native records
  and observation envelopes rather than preserving 1.x response shapes.
- Remove cwd/project credential discovery. Require explicit config/environment or
  XDG config selection and a persistent caller-provided context key.

### Implemented development slice

- Pin the published native API and share one async service across
  independent account logins. Serve account listing, profiles, final grades,
  academic reads and messaging/directory operations without an eager login or
  consumer transport wrapper.
- Add native attendance details/frequencies, calendar/timetable/homework/detail
  reads, announcements, bounded completed lessons and date-filtered grade/attendance
  presentation cursors. Bind school/message references to account context.
- Select messaging backends explicitly, with no fallback. Require separate
  mark-read consent for received message content; expose bounded native mailbox
  cursors and backend-specific directory capabilities.
- Bound complete tool results and redact validation/domain errors. Annotate
  grade/attendance scope selection as session-changing rather than read-only.
- Add offline real-stdio/native-HTTP integration and native configuration tests;
  keep obsolete apix-era tests unshipped as a reference for invariant migration.
- Integrate opt-in durable send previews/claims/outcomes, native attachment
  publication and bounded runtime-only binary resource snapshots.
- Integrate opt-in native notification poll/status/ack, retained checkpoint
  recovery, POSIX legacy-state inventory/reviewed bootstrap, native archive export
  and explicit loss-consenting uncertainty resolution. Preserve original state.
- Add offline doctor and explicitly requested disposable native storage diagnostics.

Historical releases retain their original licenses. See
[migration guidance](MIGRATION_2_0.md).

## [1.7.0] - 2026-09-29

### Added

- Add bounded grade and attendance windows with inclusive optional date filters,
  compact rows, offsets, and explicit truncation. Legacy tool shapes remain unchanged.
- Filter notifications by requested categories without fetching or advancing
  unrequested state. The default still reads every category, including read-once
  schedule events.
- Report detected mailbox shifts on bounded received-message reads and withhold
  unsafe continuation cursors. Cross-request cursors remain best effort.

### Changed

- Deduplicate received messages by validated numeric ID and stop on repeated
  page signatures. Read pagination metadata from a requested received page
  rather than making an extra page-zero request.
- Cache validated lesson and subject gateway metadata per client for five minutes,
  with separate 512-lesson and 128-subject LRU caps; attendance itself stays fresh.

## [1.6.2] - 2026-09-29

### Changed

- Bound notification category work across all accounts with a process-wide
  three-worker pool and a six-request in-flight limit. Drain category workers
  before releasing an account's client lock when one category fails.
- Move notification state reads, writes, and cross-process lock operations off
  the MCP event loop. Finish in-progress filesystem work before unlocking on
  cancellation, including releasing a lock acquired during cancellation.

## [1.6.1] - 2026-09-29

### Added

- Add `get_completed_lessons_page` for bounded, resumable completed-lesson
  reads. It defaults to 100 lessons from one page and allows at most 1000
  lessons and 10 pages per call, with page/offset continuation metadata.
  The existing `get_completed_lessons` list response remains unchanged.
- Publish the new tool's input/output schema and include it in the reviewed
  MCP catalog snapshot. Document best-effort continuation when Librus changes
  between requests.

## [1.6.0] - 2026-09-29

### Added

- Add opt-in bounded message reads using `limit` and `max_pages`, with
  `next_page` and `next_offset` for best-effort continuation within a page.
  Keep the existing one-page and `all_pages` responses unchanged. Sent mailboxes
  have no reliable last-page count and may repeat rows across requests.
- Set whole-operation deadlines for multi-page messages (120 seconds) and
  completed lessons (180 seconds). A timeout returns an error, not partial data.
- Document native OpenCode V2 MCP setup separately from V1; confirm connection
  and discovery of 21 tools on V2 with synthetic credentials.

## [1.5.1] - 2026-09-29

### Changed

- Shorten repeated MCP tool descriptions while preserving paging, read-once,
  attachment and message-send guidance. The measured default `tools/list`
  response is 28,542 bytes; with all feature gates enabled it is 34,539 bytes.
- Snapshot every tool input schema, output schema and annotation through a real
  stdio session. A regression check covers both the default and opt-in catalog
  without freezing the prose descriptions.

## [1.5.0] - 2026-09-29

### Added

- Advertise a discriminated MCP output schema for the opt-in `send_message`
  tool's confirmation preview, successful delivery and rejected delivery.
  Preserve existing text responses and the single-use, two-step confirmation.
- Keep uncertain delivery on the MCP error channel, with actionable guidance
  to check the sent folder before trying again and without exposing upstream
  exception details. Sending is never automatically retried.
- Cover all send outcomes and token reuse through a real stdio MCP session.

## [1.4.1] - 2026-09-27

### Fixed

- Parse the merged cells in the behaviour summary on current grades pages,
  restoring `get_final_grades` without omitting behaviour or changing the
  response fields. Ordinary subject rows still reject unexpected cell spans.
- Preserve cookie domain, path, host-only, secure, and expiry restrictions when
  transferring a session to the attendance gateway. `get_subject_frequency`
  now accepts duplicate cookie names without flattening their scope or
  mutating the original account session.

### Testing

- Add a grades-table fixture with synthetic values and the current merged-cell
  layout; cover invalid spans and the inclusive column limit.
- Extend the bounded attendance-resolution test with scoped duplicate cookies,
  host isolation, secure transport, expiry, and session-preservation checks.

## [1.4.0] - 2026-09-27

### Added

- Publish typed MCP output schemas and validated `structuredContent` for all
  default-on tools and all optional tools except `send_message`, while retaining
  the existing text response payloads.
- Document the current input and output contracts, measure the `tools/list`
  catalog under default and opt-in feature profiles, and bound its size in CI.
- Exercise representative `tools/call` responses over stdio and verify the
  installed wheel's tool catalog and a credential-free call on all supported OSes.

### Documentation

- Refresh the post-1.3 roadmap and record remaining output-schema and upstream
  compatibility work.

## [1.3.2] - 2026-09-21

### Fixed

- Preserve every subject and teacher/classroom label in split-group timetable
  cells by upgrading the pinned `librus-apix` parser to 1.5.2.

## [1.3.1] - 2026-09-18

### Added

- Verify the installed wheel, local diagnostics, and MCP stdio initialization on
  Linux, macOS, and Windows in every pull request.
- Publish an evidence-based operating-system and MCP-client compatibility matrix,
  including tested client versions and explicit coverage limits.
- Document OpenCode setup alongside the existing MCP client instructions.

### Fixed

- Install IANA time zone data on Windows so the server can load the
  `Europe/Warsaw` school time zone during startup.

## [1.3.0] - 2026-09-18

### Added

- Add `--version`, `--check-config`, `doctor`, and explicit `doctor --live`
  commands with credential-safe, actionable output for end users.
- Add a first-class `--config PATH` option shared by MCP startup and diagnostics.
- Check notification storage, attachment storage, hard-link support, and optional
  read-only Librus access without exposing credentials or raw upstream errors.

### Documentation

- Use one version-pinned, explicit configuration path across supported clients;
  document deliberate upgrades, track-latest installs, GUI PATH recovery,
  reconnect requirements, and the local-only stdio and attachment-path model.

## [1.2.6] - 2026-09-17

### Fixed

- Automatically restrict an existing POSIX notification-state directory to
  mode `0700` when ownership and the path can be repaired safely. Default-path
  upgrades no longer require users to repair permissions manually, while
  symlinked, foreign-owned, and unsafe shared-parent paths remain rejected.

## [1.2.5] - 2026-09-17

### Security

- Replace assertions over upstream HTML and gateway JSON with explicit parse
  errors that remain active under optimized Python.
- Require every parsed behaviour note to contain a non-empty date and content;
  incomplete pages fail instead of returning partial or misleading records.
- Make behaviour notes experimental and default-off until a populated live page
  can be anonymized and added as an integration fixture.
- Cooperatively stop attachment workers after caller cancellation or timeout and
  serialize cancellation against atomic publication, preventing a worker from
  publishing a file after cancellation wins the commit boundary.

### Fixed

- Normalize malformed subject-frequency attendance envelopes and nested records
  to parse errors.
- Abort attachment response streams on cancellation, enforce the absolute
  deadline against slow-drip bodies, reject encoded response bodies that could
  buffer outside the download loop, and remove temporary files when cancellation
  is observed during or after streaming.

## [1.2.4] - 2026-09-17

### Security

- Limit ordinary Librus and gateway response bodies to 4 MiB while streaming,
  including responses without a trusted `Content-Length`. Attachment downloads
  retain their separate 50 MiB streaming limit.
- Process at most 500 recent schedule events per call. Each complete read-once
  result is checkpointed as one bounded atomic spool batch before the limit is enforced, so an
  oversized consumed result can drain safely across later calls instead of being
  discarded when one in-memory batch is too large.
- Bound message pages to 50 items, all-pages results to 2,000 items, completed
  lessons to 100 pages and 10,000 items, attendance to 10,000 records, and
  subject-frequency fan-out to 2,000 lessons and 500 subjects.
- Constrain `send_message` titles, content, recipient count, recipient ID length,
  and total UTF-8 payload size. Recipient IDs must be unique ASCII digit strings
  in both the MCP schema and runtime validation.

### Fixed

- Reject reversed `get_subject_frequency` date ranges before making a request.
- Treat the completed-lessons limit as 100 pages rather than accepting a
  zero-based last-page index of 100 and fetching 101 pages.
- Add `truncated` to single-page message results and truncate malformed upstream
  pages that contain more than the expected 50 messages.

### Release

- Refuse publication when the release tag, event commit, checked-out tag, and
  `project.version` disagree.
- Run lockfile, lint, format, security, test, build, and clean installed-wheel MCP
  handshake checks before trusted publication to PyPI.
- Pin every third-party GitHub Action to an immutable commit SHA.

## [1.2.3] - 2026-09-16

### Security

- Store account passwords as Pydantic `SecretStr` values and unwrap them only at
  the Librus authentication boundary. Configuration validation and startup errors
  omit input values, so malformed account entries cannot print sibling credentials.
- Reject POSIX credential files accessible by group or other users with an
  actionable `chmod 600` error. Invalid startup configuration now produces one
  redacted stderr diagnostic and exits without a traceback.
- Create notification state directories with mode `0700` and atomically published
  state, legacy-mirror, pending-event, and lock files with mode `0600` on POSIX.
- Require regular notification state files and bound reads to 4 MiB before JSON
  parsing. Pending schedule events are additionally bounded to 64 KiB each and
  128 KiB per save/load batch. Validate the exact schema, category size,
  notification ID type, and ID length before constructing upstream state objects
  or persisting new state.
- Reject account aliases with surrounding whitespace, control characters, or more
  than 80 characters. Unknown account fields are now configuration errors instead
  of being silently ignored.
- Centralize every `LIBRUS_*` environment variable, default, path expansion, and
  source-priority rule in `src/config.py` using Pydantic Settings. Feature modules
  now consume one validated `AppConfig` instead of reading the environment.

### Testing

- Add credential-redaction, startup-error, authentication-boundary, POSIX mode,
  oversized-state, malformed-ID, and alias-boundary coverage.

## [1.2.2] - 2026-09-15

### Security

- Treat a second authentication-class failure after a successful fresh login as
  persistent endpoint denial, evict the fresh client, and apply a 60-second
  cooldown scoped to that student alias and operation. Repeated calls now fail
  fast without creating unbounded login pressure, while unrelated tools and
  aliases remain available. Three distinct persistently denied operations in
  one window trigger an alias-wide cooldown to bound cross-operation cycling.
- Evict a cached client after an authentication-class failure from a
  non-idempotent operation without retrying the operation.

### Testing

- Add focused, repeatable Cosmic Ray campaigns for authentication and local-state
  safety logic, including explicit line and operator filtering.
- Add mutation-driven coverage for authorization cooldown boundaries, persistent
  denial across all supported authentication exceptions, state schema checks,
  collection-size bounds, recursive state-directory creation, content-addressed
  spool integrity, and stable Unicode event identities.

### License

- Relicense the project from MIT to GPL-3.0-only. The required
  `librus-apix==1.5.1` dependency declares MIT in its package metadata, but its
  repository and the license files shipped inside both PyPI distributions contain
  GPL-3.0. This project now follows the strongest terms actually conveyed with the
  dependency instead of relying on contradictory metadata.

## [1.2.1] - 2026-09-15

### Fixed

- Checkpoint read-once schedule events to independent,
  content-addressed local spool files before notification processing continues.
  After a successful local checkpoint, cancellation or a later seen-state write
  failure preserves those events for the next call instead of silently losing them.
- Run the standalone `get_recent_schedule_events` tool through the same
  in-process and cross-process state transaction as aggregate notifications.
- Replace schedule-event identities based only on MD5 of event text with
  canonical SHA-256 identities covering the added date, event type, and text.
  Existing MD5-only state migrates conservatively with a one-time replay rather
  than risking the loss of a later event that reuses the same text.

### Changed

- Mark `get_recent_schedule_events` as state-mutating and non-idempotent because
  Librus consumes this upstream view when it is read.
- Document interrupted schedule recovery as at-least-once delivery: a recovered
  event may be replayed rather than lost.
- Rewrite Quick Start for non-technical users around a private credentials file,
  copyable client commands, connection verification, and common setup failures.
- Add Cosmic Ray to the development dependencies for the next security work group.

## [1.2.0] - 2026-09-09

### Added
- Typed MCP output schemas for `get_recipient_groups` and `get_recipients`, so
  clients can validate recipient discovery results before constructing a send
  request

### Changed
- Adopt the focused, useful subset of ruff 0.16's expanded default checks:
  import ordering, modern type syntax, class-variable annotations, nested
  context-manager simplification, accurate exception types, timezone-aware
  date defaults, and removal of a blind configuration exception handler
- Interpret default homework, timetable, and notification ranges in the
  `Europe/Warsaw` school timezone. Date-only Librus inputs are represented as
  civil dates rather than naive datetimes

## [1.1.0] - 2026-09-01

### Changed
- **Requires the 2.x line of the MCP Python SDK** (`mcp>=2.1.1,<3`, up from
  `mcp>=1.25.0,<2`). The 1.x entry point this server was built on, `FastMCP`
  from `mcp.server.fastmcp`, was renamed to `MCPServer` in
  `mcp.server.mcpserver`, so the two SDK majors are not interchangeable: on
  mcp 2.x the previous release fails at import, and this release fails at
  import on mcp 1.x.

  **This is not a change to the tool surface.** All 22 tools, their argument
  schemas, their `ToolAnnotations`, and the protocol handshake are unchanged,
  so MCP hosts need no configuration change and `uvx librus-mcp` users need
  take no action. Only a caller that pins the SDK itself in a shared
  environment is affected.

  Verified on mcp 2.1.1: the `@mcp.tool()` decorator and its `annotations`
  argument are unchanged, and `run()` still defaults to the stdio transport.
  `ToolAnnotations` field names moved to snake_case upstream, so the tool
  annotation constants and the tests that assert on them now use the canonical
  snake_case spellings; the values still serialize to camelCase on the wire, as
  the protocol requires, which was confirmed by reading a real `tools/list`
  response over stdio rather than inferred.

- Refresh the lockfile and move the supply-chain quarantine cutoff from
  2026-06-14 to 2026-09-01. The locked set now matches what a current `uvx`
  launch resolves, so CI stops validating versions that no deployment runs
- Pin the ruff rule selection explicitly. ruff 0.16 widened its implicit
  default rule set, which turned a dev-dependency upgrade into 71 lint errors
  in unchanged code. `[tool.ruff.lint] select` now states the selection that
  was in effect through 0.15.x, so the enforced rules no longer depend on the
  installed tool version

### Fixed
- The `initialize` handshake advertised the MCP SDK's own version as this
  server's version, so hosts displayed the SDK version (for example 1.29.1)
  instead of the librus-mcp version. The server now passes its own version,
  read from installed package metadata, so there is a single source of truth
  and no value to keep in sync by hand

### Security
- Raise dependency floors to the first patched release for each published
  advisory affecting the previously locked versions: `lxml` 6.1.0 (XXE through
  the default `iterparse()` and `ETCompatXMLParser()` configuration),
  `requests` 2.33.0 (insecure temporary file reuse in
  `extract_zipped_paths()`), and `aiohttp` 3.14.2 (multipart CRLF injection,
  unbounded request pipelining, unbounded trailer headers, request smuggling
  on WebSocket upgrade). The move to mcp 2.x likewise clears three advisories
  that affected the previously locked 1.25.0 (unverified authenticated
  principal on HTTP transports, cross-client task access, missing WebSocket
  Host/Origin validation).

  None of these are reachable from this server: it runs the stdio transport
  only, and it uses `aiohttp` purely as a client with an in-memory cookie jar
  that is never persisted. The floors matter because the entry point is
  normally launched with `uvx`, which resolves from PyPI at launch, so an
  installed copy could otherwise be served an affected version.

### Added
- Scheduled `Dependency drift` workflow that resolves the newest permitted
  dependency versions past the project cutoff and runs the suite against them,
  so an upstream break surfaces in CI rather than at a user's launch

## [1.0.0] - 2026-08-21

### Changed
- **BREAKING**: require Python 3.14 or newer and test the package on Python
  3.14 in CI. Python 3.10 through 3.13 are no longer supported
- Keep per-account HTTP connection pools alive across Librus requests, stream
  attachments to atomically published temporary files, and avoid duplicate
  HTML parsing
- Deduplicate and bound gateway requests for per-subject attendance, fetch
  notification categories through isolated clients with at most three workers,
  and reuse the first response when paginating messages and completed lessons

### Fixed
- Apply login cooldowns only after authentication failures or confirmed login
  throttling, so transient network failures can be retried immediately
- Use full SHA-256 digests for sanitized notification-state filenames and
  migrate existing short-digest files without losing seen-notification history

## [0.6.0] - 2026-07-14

### Security
- `send_message` never retries an authentication failure after its POST. A retry
  could duplicate a real school message, so the server instead reports an
  uncertain result and directs the caller to inspect the sent folder
- Attendance and homework detail references must now be bare numeric IDs from
  Librus, preventing a tool call from traversing to an arbitrary authenticated
  Synergia route
- Notification seen-state transactions now use an advisory file lock in
  addition to the existing in-process lock, preventing two MCP processes that
  share `state_dir` from re-reporting or losing updates

### Fixed
- `send_message` reports `status: "failed"` when Librus rejects delivery
- Every upstream requests-based call, including login, has a 30-second HTTP
  timeout; each upstream operation also has a 120-second deadline, quarantines
  its alias while a timed-out worker finishes, and retires its client

## [0.5.2] - 2026-07-14

### Added
- Per-alias login cooldown: after a failed authentication, further login attempts for that account are refused for 60 seconds and fail instantly with the original reason. Librus throttles the login endpoint per account; a caller retrying a failing tool in a loop would otherwise deepen the throttle (or, with bad credentials, risk a lockout). A successful login clears the cooldown

### Fixed
- A throttled Librus login (non-JSON response from the token endpoint) surfaced as raw JSON-parse noise (`Expecting value: line 1 column 1`); it now says login throttling is the likely cause and to wait a few minutes

## [0.5.1] - 2026-07-14

### Fixed
- `get_attendance_frequency` failed with a bare `KeyError` (e.g. `'4766'`) for schools that define custom attendance types — upstream librus-apix hardcodes the gateway attendance-type map. The error is now actionable and points to `get_subject_frequency`, which scrapes the frequency page and is unaffected

## [0.5.0] - 2026-07-14

Security- and safety-focused release based on a full code audit.

### Security
- **Cross-account cookie isolation**: upstream librus-apix creates every client with the same shared mutable cookie jar, so under concurrent calls one child's request could authenticate with another child's session cookies. Each client now gets its own cookie jar, and all requests for one alias are serialized by a per-alias lock (different aliases still run concurrently)
- **Attachment download hardening**: the authenticated redirect is no longer followed blindly — the `Location` must be exactly `https://sandbox.librus.pl/GetFile/…`; the file itself is fetched **without any cookies** (the signed URL alone authorizes it), streamed with a 50 MiB cap and a deadline, and written with `O_EXCL|O_NOFOLLOW` — never overwriting an existing file (collisions get a ` (n)` suffix) and never following symlinks
- **`send_message` two-step confirmation**: the first call sends nothing and returns a preview plus a single-use `confirm_token` (5-minute TTL, bound to the exact payload); only the second call with that token delivers. All tools now carry MCP `ToolAnnotations` — `send_message` is marked destructive/non-idempotent
- Untrusted inputs (MCP tool arguments, config) are validated with explicit `ValueError`s instead of `assert`, which Python strips under `-O`; message/file IDs must be numeric, detail URLs must be relative, and input schemas carry `Literal`/bounds/regex constraints

### Added
- `get_attendance_detail(student_alias, detail_url)` — details of one attendance entry
- `get_attendance_frequency(student_alias)` — attendance ratio per semester and overall
- `get_schedule_detail(student_alias, href)` — details of one schedule event
- `get_grades` / `get_attendance` accept `sort_by`: `all` (default), `week`, `last_login`
- `get_homework` accepts an explicit `date_from`/`date_to` range (default unchanged: next 14 days)
- `get_timetable` accepts a `monday` date to fetch any week
- `get_messages` accepts `all_pages=true` — fetches the whole folder (newest first, bounded at 2000 messages, `truncated` flag), including the counter-less sent folder
- Duplicate or blank account aliases are rejected at config load
- CI now enforces the lockfile (`uv lock --check`, `uv sync --locked`) and runs the test suite and a package build

### Changed
- `get_message_content` returns the full message: `{author, title, date, content}` (previously only the content string)
- Expired sessions reported as upstream `TokenError` ("Brak dostępu") now re-authenticate once, like `AuthorizationError`/`TokenKeyError`; Librus maintenance windows and parse failures surface as actionable errors
- Notification state files for aliases needing filename sanitization get a digest suffix, so distinct aliases (e.g. `child/a` vs `child?a`) can never share a state file (plain aliases keep their existing files)
- Direct dependencies (`pydantic`, `beautifulsoup4`, `lxml`, `requests`) are declared explicitly, and all dependency ranges are bounded below the next major version
- `verify_connection.py` rewritten as a credential-gated live smoke test (`--all-accounts` flag)

### Fixed
- `send_message` success reporting: upstream librus-apix returns `success=False` on **every** send (its status check reads `status_code` off a BeautifulSoup object, which is always `None`, and its failure-text check misses the Polish diacritic). Success is now derived from the Librus result text; unrecognized text raises instead of guessing (the exact live strings still await verification with a real send)
- Attachment filenames that sanitize to `..`/`.`/empty now fall back to the ID-based name; the redirect check also pins the port and rejects query strings; the sandbox download honors the client proxy
- `get_completed_lessons` validates the date range (order, 370-day cap) and rejects implausible page counts with a clean error instead of an assert
- GitHub URL typos in `pyproject.toml` and `README.md` (`krzysztoofbury` → `krzysztofbury`)

### Known limitations
- Accounts requiring interactive 2FA are unsupported (no upstream flow)
- Upstream librus-apix v1.5.1 ships a GPL-3.0 `LICENSE` in its repository but MIT metadata on PyPI; an open question to clarify with the upstream maintainer

## [0.4.0] - 2026-06-11

### Added
- `get_final_grades(student_alias)` — end-of-year grade summary per subject: midterm (I), predicted annual (przewidywana roczna, R-in-parentheses column), and annual grade (R). Own scraping: librus-apix parses only current grades and skips these columns entirely. Header-title-driven column mapping handles account-type variants (preschool pages lack the predicted column); a page without the annual column fails loudly instead of returning an empty list

## [0.3.0] - 2026-06-11

### Added
- `get_new_notifications(student_alias)` — everything new since the previous call (grades, attendance, messages, announcements, schedule, homework). Seen-IDs are persisted per student under `state_dir` (default `~/.librus-mcp/state`, override with `LIBRUS_STATE_DIR`)
- `get_recent_schedule_events(student_alias)` — schedule events added since the last Librus login
- `get_message_attachments(student_alias, message_id)` — list attachments of a message (own scraping; librus-apix only exposes a boolean flag)
- `download_attachment(student_alias, message_id, file_id)` — download an attachment via the sandbox.librus.pl GetFile flow to `download_dir` (default `~/.librus-mcp/downloads`, override with `LIBRUS_DOWNLOAD_DIR`)
- `get_behaviour_notes(student_alias)` — behaviour notes (uwagi); own scraping, no Python library covers this
- `get_recipient_groups`, `get_recipients`, `send_message` — messaging tools, disabled by default (write action against the school)
- `features` config section (+ `LIBRUS_FEATURES` env override) to enable/disable optional tools: `notifications`, `attachments`, `behaviour_notes` (default on), `send_message` (default off)

### Changed
- `get_messages` now supports `page` and `folder` ('received'/'sent') and returns `{messages, folder, page, max_page}` instead of `{received}`
- First notifications run diffs against empty IDs instead of `get_initial_notification_data`, which fails with HTTP 403 on `/uczen/index` for parent (rodzic) accounts
- Unknown keys in `features` / `LIBRUS_FEATURES` (and unknown top-level config keys) now raise instead of being silently ignored — a typo must not weaken the send_message gate

### Fixed
- Message paging is 0-based in Librus (verified live: page 0 = newest); previous releases fetched hardcoded page 1, silently returning the older page on mailboxes with more than 50 messages
- Notification state writes use a unique temp filename and a per-alias lock, so concurrent calls can no longer corrupt state or re-report notifications
- Seen-notification IDs are pruned to the newest 500 per category, preventing unbounded state-file growth

## [0.2.0] - 2026-04-13

### Added
- `get_completed_lessons(student_alias, date_from, date_to)` — fetch completed lessons (subject, teacher, topic) for a date range
- `get_student_information(student_alias)` — fetch student profile (name, class, tutor, school, lucky number)
- `get_subject_frequency(student_alias, start?, end?)` — fetch per-subject attendance percentage with optional date range filtering
- `get_homework_detail(student_alias, detail_url)` — fetch full details of a specific homework assignment
- `get_grades` now returns GPA and descriptive grades alongside numeric grades
- Test suite with pytest and pytest-asyncio

### Changed
- Bumped `librus-apix` from `>=0.1.0` to `>=1.5.1` (new auth flow, grades bugfix)
- Bumped `mcp` from `>=0.1.0` to `>=1.25.0` (stdio robustness improvements)

### Removed
- `src/patches.py` — off-by-one grade averaging fix is now upstream in librus-apix 1.5.1

## [0.1.0] - 2026-03-10

### Added
- Initial release
- 9 MCP tools: list_students, get_grades, get_messages, get_message_content, get_attendance, get_homework, get_schedule, get_timetable, get_announcements
- Multi-account support with alias-based configuration
- Automatic token refresh on auth errors
- Three credential sources: env var, config file, secrets.json
- Runtime patch for librus-apix grade averaging bug
