# Native migration verification ownership

## 2.16.2 Refused opens on Windows, API 1.16.2

2.16.2 pins API 1.16.2: on Windows the library tries a refused open of a state
database or its journal again within the save's time budget. The change and its
tests are in the API (librus-python-api#286, `tests/test_windows_disk.py`);
no test in this repository makes Windows refuse an open.

The HTTP changes in the 2.16.2 changelog entry come from `mcp` 2.4.0 (#225),
and no test in this repository pins them. On 2026-12-29, on Linux, the same raw
requests went to the locked HTTP server of v2.16.1 and of this release
preparation, with synthetic credentials and no Librus call:

| Request | v2.16.1 | 2.16.2 |
| --- | --- | --- |
| `Host` in upper case | 421 | 200 |
| `Origin` in upper case, loopback default | 403 | 200 |
| `Host` port that is not a number | 200 | 421 |
| `Origin` port that is not a number, loopback default | 200 | 403 |
| `GET /mcp`, no protocol version header or 2025-06-18 | 200, open after 5 s | 405 |
| `GET /mcp`, protocol 2026-07-28 | 405 | 405 |

A body that is not JSON, or not a JSON-RPC message, got 400 from both, with the
error text and code the changelog describes.

The tool catalog equals v2.16.1's in both profiles, compared over stdio.
`release_verification/measure_tools.py`: 137293 bytes for 33 default tools and
150697 bytes for 37 tools (unchanged from 2.16.1).

## 2.16.2 release live check

Authorized by the owner and run read-only on the tagged commit (v2.16.2,
API 1.16.2) on 2026-12-29, `qualify_native.py --live` on the four owner
logins: academic 62 passed, 4 `VIEW_DISABLED` (completed lessons), 6 without a
reference; communication 23 passed, 1 without a sent reference, 4 expected
unsupported; homework_history 10 passed, 2 without a reference; v21 95 passed,
2 expected unsupported. These are the same counts as for 2.16.1. The check
runs on Linux over stdio, so it exercises neither the Windows fix nor the HTTP
server.

The API's release run (librus-python-api run 52559761232) passed on attempt 7,
after GitHub had no Mac for six attempts. Its live check, `--profile release`
on the wheel built from the tag, passed on four logins with no problems,
warnings or violations on the second run; the first got no answer from Librus.
Post-publication checks are in DISTRIBUTION.md.

## 2.16.1 Attendance tooltips with an unexpected line, API 1.16.1

2.16.1 pins API 1.16.1: one attendance entry whose tooltip has an unlabelled or
repeated line no longer fails `get_attendance` and `get_attendance_window`
with `PARSE` (#222). The parser change and its tests are in the API
(librus-python-api#278, `tests/test_attendance.py`), with synthetic tooltips:
the reporter's page was not seen. Before the merge, 1.16.0's and 1.16.1's
parsers read the same live attendance page of each of the four owner logins
and gave the same result; none of those pages has such a line.
`release_verification/measure_tools.py`: 137293 bytes for 33 default tools and
150697 bytes for 37 tools (unchanged from 2.16.0).

## 2.16.1 release live check

Authorized by the owner and run read-only on the tagged commit (v2.16.1,
API 1.16.1) on 2026-12-27, before publication, `qualify_native.py --live` on
the four owner logins: academic 62 passed, 4 `VIEW_DISABLED` (completed
lessons), 6 without a reference; communication 23 passed, 1 without a sent
reference, 4 expected unsupported; homework_history 10 passed, 2 without a
reference; v21 95 passed, 2 expected unsupported. These are the same counts as
for 2.16.0, and every attendance read passed on every login. No login has an
attendance entry with an unexpected tooltip line, so that layout is covered by
offline tests only. Post-publication checks are in DISTRIBUTION.md.

After publication, on 2026-12-27, the reporter of #222 ran the published image
and confirmed that `get_attendance` and `get_attendance_window` read the login
that had failed on 2.16.0. They found a lesson topic on several lines and no
entry with an empty or repeated label, so the further topic line is the likely
cause, not a proven one. This was the reporter's own run, not an owner live
check.

## 2.16.0 Messages by date, API 1.16.0

2.16.0 pins API 1.16.0 and adds `date_from` and `date_to` to `get_messages`
(#218). The API owns the request and its limits (librus-python-api#152).
`tests_native/test_v21_stdio.py` covers over stdio, with a synthetic mailbox
that filters by date:

- the received, sent and archived received lists with both dates, one date and
  none, the first and last minute of the range, and the published schema;
- a cursor that continues only the same dates, and the filtered total in it;
- a cursor without dates, as issued before 2.16, continuing an undated list;
- the refused lists and combinations, with their `hint` and no request, and no
  `hint` when a supported dated list is refused for another reason.

`qualify_native.py --phase v21` reads the received list from 30 to 7 days ago
on every login and records `dated`, `item_count` and `outside_count`. A message
outside the range gives the status `outside_dates` and exit code 1. The range
ends before today, so a list that ignored the dates would show newer messages.
A range with no messages passes and is reported as `empty`. Its first recorded
live run is in "2.16.0 release live check" below; sent, archived received and
one date alone are covered by offline tests only.
`release_verification/measure_tools.py`: 137293 bytes for 33 default tools and
150697 bytes for 37 tools (each 1021 bytes more than 2.15.0, for the two inputs,
the result and cursor fields and the description).

## 2.16.0 release live check

Authorized by the owner and run read-only on the tagged commit (v2.16.0,
API 1.16.0) on 2026-12-24, before publication, `qualify_native.py --live` on
the four owner logins: academic 62 passed, 4 `VIEW_DISABLED` (completed
lessons), 6 without a reference; communication 23 passed, 1 without a sent
reference, 4 expected unsupported; homework_history 10 passed, 2 without a
reference; v21 95 passed, 2 expected unsupported. These are the same counts as
for 2.15.0 plus the four new dated `get_messages` reads, which returned
messages on every login and none outside the asked dates. A list with one date
alone, and dates on the sent and archived received lists, are covered by
offline tests only. Post-publication checks are in DISTRIBUTION.md.

## 2.15.0 Behaviour points without a tally, API 1.15.0

2.15.0 pins API 1.15.0: a `Zachowanie` row that shows behaviour-point entries
and no tally no longer fails `get_grades` and `get_grades_window` with `PARSE`;
`tally` is null there. The parser change and its tests are in the API
(librus-python-api#269). `tests_native/test_v21_stdio.py` reads such a page
over stdio with both tools and checks each result against the published
schema, and `test_catalog_schema.py` checks the schema itself.
`release_verification/measure_tools.py`: 136272 bytes for 33 default tools and
149676 bytes for 37 tools (each 106 bytes more than 2.14.4, for the nullable
`tally` and its description).

## 2.15.0 release live check

Authorized by the owner and run read-only on the tagged commit (v2.15.0,
API 1.15.0) on 2026-12-23, before publication, `qualify_native.py --live` on
the four owner logins: academic 62 passed, 4 `VIEW_DISABLED` (completed
lessons), 6 without a reference; communication 23 passed, 1 without a sent
reference, 4 expected unsupported; homework_history 10 passed, 2 without a
reference; v21 91 passed, 2 expected unsupported. These are the same counts as
for 2.14.4. No login shows behaviour points without a tally, so that layout is
covered by offline tests only. Post-publication checks are in DISTRIBUTION.md.

## 2.14.4 Recipient types with an underscore, API 1.14.5

2.14.4 pins API 1.14.5: `get_recipient_types` on the modern mailbox no longer
fails with `PARSE` since Librus began listing recipient type ids with an
underscore (`specialistRegister_1`, librus-python-api#257). Such a type is
listed with `lookup_supported` false. The parser change and its tests are in
the API (librus-python-api#258, `tests/test_modern_messages.py`).
`release_verification/measure_tools.py`: 136166 bytes for 33 default tools and
149570 bytes for 37 tools (unchanged from 2.14.3).

## 2.14.4 release live check

Authorized by the owner's release request, on the tagged commit (v2.14.4,
API 1.14.5) on 2026-12-19, `qualify_native.py --live` on the four owner
logins: academic 62 passed, 4 `VIEW_DISABLED`, 6 without a reference;
communication 23 passed, 1 without a sent reference, 4 expected unsupported
(`get_recipient_types` passed on every login again); homework_history 10
passed, 2 without a reference; v21 91 passed, 2 expected unsupported.
Post-publication checks are in DISTRIBUTION.md.

## 2.14.3 release live check

Deferred by the owner during a Librus technical break on 2026-12-18 (the first
login answered `ACCESS_DENIED`) and run on the published tag (v2.14.3, API
1.14.4) on 2026-12-19, `qualify_native.py --live` on the four owner logins:
academic 62 passed, 4 `VIEW_DISABLED`, 6 without a reference; homework_history
10 passed, 2 without a reference; v21 91 passed, 2 expected unsupported;
communication 15 passed, with `get_recipient_types` `PARSE` on all four
logins (the Librus change fixed in 2.14.4) and `get_recipients` therefore not
exercised. `get_grades`, `get_grades_window` and `get_final_grades` passed on
every login.

## 2.14.3 Behaviour row over a predicted column, API 1.14.4

2.14.3 pins API 1.14.4 and fixes #197: a behaviour row whose period cell also
spans that period's predicted mid-year column no longer fails `get_grades`
and `get_grades_window` with `PARSE`. The API skips that column for the
behaviour row, which holds no predicted value there; a predicted behaviour
grade in its own cell is still read and any other overlap still fails. The
parser change and its tests are in the API (librus-python-api#255,
`tests/test_grade_behaviour_predicted.py`).
`release_verification/measure_tools.py`: 136166 bytes for 33 default tools and
149570 bytes for 37 tools (unchanged from 2.14.2).

## 2.14.2 A school subject named Zachowanie, API 1.14.3

2.14.2 pins API 1.14.3 and fixes #187: a grades page with an ordinary subject
named `Zachowanie` as well as the behaviour row no longer fails
`get_grades`, `get_grades_window` and `get_final_grades` with `PARSE`. The
API reads the two rows as one behaviour subject and counts each entry once;
any other repeated subject still fails. The parser change and its tests are in
the API (librus-python-api#252, `tests/test_grade_records.py`).
`release_verification/measure_tools.py`: 136166 bytes for 33 default tools and
149570 bytes for 37 tools (unchanged from 2.14.1).

## 2.14.2 release live check

Authorized by the owner's release request, on the tagged commit (v2.14.2,
API 1.14.3) on 2026-12-15, `qualify_native.py --live` on the four owner
logins: academic 64 passed, 4 `VIEW_DISABLED`, 4 without a reference;
communication 23 passed, 1 without a sent reference, 4 expected unsupported;
homework_history 10 passed, 2 without a reference; v21 91 passed, 2 expected
unsupported. `get_grades`, `get_grades_window`, `get_final_grades` and
`get_grade_detail` returned data on every login, with the same `get_grades`
and `get_final_grades` item counts as 2.14.1. Post-publication checks are in
DISTRIBUTION.md.

## 2.14.1 Predicted mid-year grades without a period title, API 1.14.2

2.14.1 pins API 1.14.2 and fixes #189: a predicted mid-year column titled only
`Przewidywana ocena śródroczna` (or naming its period on a second title line)
is read, so a grade entered there no longer fails every grade read with
`UNSUPPORTED_CAPABILITY`. The parser change and its tests are in the API
(librus-python-api#247, `tests/test_grade_business.py`).
`release_verification/measure_tools.py`: 136166 bytes for 33 default tools and
149570 bytes for 37 tools (unchanged from 2.14.0).

## 2.14.1 release live check

Authorized by the owner's release request, on the tagged commit (v2.14.1,
API 1.14.2) on 2026-12-14, `qualify_native.py --live` on the four owner
logins: academic 64 passed, 4 `VIEW_DISABLED`, 4 without a reference;
communication 23 passed, 1 without a sent reference, 4 expected unsupported;
homework_history 10 passed, 2 without a reference; v21 91 passed, 2 expected
unsupported. `get_grades`, `get_grades_window`, `get_final_grades` and
`get_grade_detail` returned data on every login. Post-publication checks are
in DISTRIBUTION.md.

## 2.14.0 Send confirmation form, API 1.14.1

2.14.0 keeps API 1.14.1. `send_message` asks the person to confirm each send in
a form when the client can show one (#181): `tests_native/test_send_stdio.py`
covers each answer on the 2025-11-25 and 2026-07-28 handshakes, which
capability shapes get the form, and the escaping of hidden characters in the
subject and body; `tests_native/test_http_transport.py` covers the stateless
HTTP transport, where only a 2026-07-28 client is asked. The Claude plugin's
skills and Allow sending messages setting (#180, #182) ship with the next
plugin re-pin. `release_verification/measure_tools.py`: 136166 bytes for 33
default tools (unchanged) and 149570 bytes for 37 tools (+63 from the
description sentence).

## 2.14.0 release live check

Authorized by the owner's release request, on the tagged commit (v2.14.0,
API 1.14.1) on 2026-12-11, `qualify_native.py --live` on the four owner
logins: academic 64 passed, 4 `VIEW_DISABLED`, 4 without a reference;
communication 23 passed, 1 without a sent reference, 4 expected unsupported;
homework_history 10 passed, 2 without a reference; v21 91 passed, 2 expected
unsupported. Post-publication checks are in DISTRIBUTION.md.

## 2.13.1 Bounded grades page 1 at limit=256, API 1.14.1

2.13.1 pins API 1.14.1 (requiring `lxml>=6.2.1`, librus-python-api#238) and
fixes #169: `get_grades` and `get_grades_window` now check the byte budget
while selecting grades and yield behaviour-head space for a large first grade
(and omit the head when grades are empty), so page 1 at `limit=256` with a
half-budget behaviour head returns under 512 KiB with `next_cursor` instead of
`LIMIT`. `tests_native/test_v21_stdio.py` exercises 256 grades with 100-character
comments and 322 multi-line behaviour entries over real stdio at the real 512
KiB cap; `tests_native/test_read_boundaries.py` covers head yielding, limit
changes across pages, oversized first-grade continuation and uneven entries
with empty grades. `release_verification/measure_tools.py`: 136166 bytes for 33
default tools and 149507 bytes for 37 tools (unchanged from 2.13.0).

## 2.13.1 release live check

Authorized by the owner's release request, on the tagged commit (v2.13.1,
API 1.14.1) on 2026-12-07, `qualify_native.py --live` on the four owner
logins: academic 62 passed, 4 `VIEW_DISABLED`, 6 without a reference;
communication 23 passed, 1 without a sent reference, 4 expected unsupported;
homework_history 10 passed, 2 without a reference; v21 91 passed, 2 expected
unsupported. The API's release live check of the 1.14.1 wheel (`lxml==6.2.1`)
passed on the same four logins. Post-publication checks are in DISTRIBUTION.md.

## 2.13.0 Behaviour points paged by size, ReFS folders

2.13.0 pins API 1.14.0, which accepts state and download folders on ReFS as
well as NTFS (librus-python-api#229). `get_grades` and `get_grades_window` page
`behaviour_points` by size under the grades' cursor (#157):
`tests_native/test_v21_stdio.py` follows the cursors over 500 multi-line
entries, which returned `LIMIT` before, and sees every grade and behaviour
entry exactly once; `test_read_boundaries.py` covers the `grades_page` split.
`release_verification/measure_tools.py`: 136166 bytes for 33 default tools
and 149507 bytes for 37 tools.

## 2.13.0 release live check

Authorized by the owner's release request, on the tagged commit (v2.13.0,
API 1.14.0) on 2026-12-02, `qualify_native.py --live` on the four owner
logins: academic 62 passed, 4 `VIEW_DISABLED`, 6 without a reference;
communication 23 passed, 1 without a sent reference, 4 expected unsupported;
homework_history 10 passed, 2 without a reference; v21 91 passed, 2 expected
unsupported. The API's release live check of the 1.14.0 wheel passed on the
same four logins. Post-publication checks are in DISTRIBUTION.md.

## 2.12.0 Full grade comments

2.12.0 pins API 1.13.2. Librus shortens a long grade comment in the grades list
to about 100 characters ending in an ellipsis; the API's new
`AccountClient.grade_detail` reads the grade's own detail page with the whole
comment (librus-python-api#225). `get_grade_detail` exposes it, and grade
items gain `comment_truncated`. `tests_native/test_grade_detail_stdio.py`
proves both grades tools flag a shortened comment without requesting a detail
page, the detail returns the whole comment with its line break, and a
non-numeric `grade_id` is refused before any request. The catalog budget
rose to 256 KiB for both profiles
([ADR 0001](docs/adr/0001-catalog-budget-256-kib.md)).
`release_verification/measure_tools.py`: 136042 bytes for 33 default tools
and 149383 bytes for 37 tools.

## 2.12.0 release live check

Authorized by the owner's release request, on the tagged checkout (v2.12.0,
API 1.13.2) on 2026-12-02, `qualify_native.py --live` on the four owner
logins: academic 62 passed, including `get_grade_detail` populated on all
four (a shortened comment read whole on two), 4 `VIEW_DISABLED`, 6 without a
reference; communication 23 passed, 1 without a sent reference, 4 expected
unsupported; homework_history 10 passed, 2 without a reference; v21 91 passed,
2 expected unsupported. Post-publication checks are in DISTRIBUTION.md.

## 2.11.1 School-year archive rows mixing marks and text

2.11.1 pins API 1.12.1. The API's weekly live check failed on 2026-11-30: after
the yearly archive fill, a login's archive showed four years and grade rows
with three marks for one year and a descriptive cell for each other year,
which the archive parser rejected as `UNSUPPORTED_CAPABILITY`. The fix and its
tests are in the API (`tests/test_school_year_archive.py`); no MCP code
changed. `release_verification/measure_tools.py`: 133689 bytes for 32 default
tools and 147030 bytes for 36 tools, unchanged.

## 2.11.1 release live check

Authorized by the owner's release request, on the tagged checkout (v2.11.1,
API 1.12.1) on 2026-11-30, `qualify_native.py --live` on the four owner
logins: academic 60 passed, 4 `VIEW_DISABLED`, 4 without a reference;
communication 23 passed, 1 without a sent reference, 4 expected unsupported;
homework_history 10 passed, 2 without a reference; v21 91 passed, including
`get_school_year_archive` on all four (populated on two, empty on two), 2
expected unsupported. Post-publication checks are in DISTRIBUTION.md.

## 2.11.0 School attendance types, unresolved subjects and grade comments

2.11.0 pins API 1.12.0. Found by comparing each tool in #136 with public Librus
clients before the tester's run of 2.10.5:

- A school's own attendance types are resolved through the gateway type list,
  read only when a record has a type outside the fixed policy.
- `get_subject_frequency` counts the records of a lesson or subject Librus does
  not give in the new `unresolved` output field instead of failing.
- Grade comment, skill and grading-area lines holding a colon stay text.

The MCP change is the `unresolved` field, which the native academic test
checks (`tests_native/test_academic_stdio.py`, a lesson with no route).
`release_verification/measure_tools.py`: 133689 bytes for 32 default tools and
147030 bytes for 36 tools (+170 each, within 132 and 144 KiB).

## 2.11.0 release live check

Authorized by the owner's release request, on the tagged checkout (v2.11.0,
API 1.12.0) on 2026-11-24, `qualify_native.py --live` on the four owner
logins, with the same results as 2.10.5: academic 60 passed (including
`get_grades`, `get_grades_window`, `get_attendance_frequency` and
`get_subject_frequency` on all four), 4 `VIEW_DISABLED`, 4 without a reference;
communication 22 passed, 2 without a sent reference, 4 expected unsupported;
homework_history 10 passed, 2 without a reference; v21 83 passed,
`get_school_year_archive` `TEMPORARILY_UNAVAILABLE` on all four, 2 expected
unsupported. A first attempt at 13:49 UTC stopped at sign-in with
`CONNECTION` and `TIMEOUT`: Librus Synergia answered no HTTP request, from this
machine or from an outside fetch, until 13:59 UTC. None of these logins has a
school's own attendance type or a lesson Librus does not give; those changes
are verified offline only.

## 2.10.5 Parent-login attendance frequency and long grade tooltips

2.10.5 pins API 1.11.5 for the two failures left in #136 on 2.10.4: gateway
attendance records whose ID is not a number failed `get_attendance_frequency`
and `get_subject_frequency` with `PARSE`, and a grade tooltip of more than 32
lines failed `get_grades` and `get_grades_window` with `LIMIT`. No MCP code
changed. `release_verification/measure_tools.py`: 133519
bytes for 32 default tools and 146860 bytes for 36 tools, unchanged.

## 2.10.5 release live check

Authorized by the owner's release request, on the tagged checkout (v2.10.5,
API 1.11.5) on 2026-11-23, `qualify_native.py --live` on the four owner
logins: academic 60 passed, 4 `VIEW_DISABLED`, 4 without a reference, with
`get_grades`, `get_grades_window`, `get_attendance_frequency` and
`get_subject_frequency` passing on all four; communication 22 passed, 2
without a sent reference, 4 expected unsupported; homework_history 10 passed,
2 without a reference. v21 on all four logins at once stopped with `LIMIT` at
the script's own 160-request budget: the mailboxes had grown to one more
continuation page, 161 requests in all. Run as two pairs of logins it
completed: 83 passed, `get_school_year_archive` `TEMPORARILY_UNAVAILABLE` on
all four, 2 expected unsupported. The budget is 240 requests since; with it
v21 on all four logins at once completed with the same results in 161
requests.

## 2.10.4 release live check

Authorized by the owner's release request, on the tagged checkout (v2.10.4,
API 1.11.4) on 2026-11-23, `qualify_native.py --live` on the four owner
logins: academic 60 passed, 4 `VIEW_DISABLED`, 4 without a reference (two
more checks had a reference than on 2.10.3; none that passed then fails);
communication 22 passed, 2 without a sent reference, 4 expected unsupported;
homework_history 10 passed, 2 without a reference; v21 81 passed,
`get_school_year_archive` `TEMPORARILY_UNAVAILABLE` on all four, 2 expected
unsupported.

## 2.10.4 Parent-login fixes and audit fixes

2.10.4 pins API 1.11.4 (krzysztofbury/librus-python-api#201, #195, #196,
#199), for the parent login in #136. After a call that ended the Synergia
session, the messages sign-in recovers. `get_justifications` returns
`VIEW_DISABLED` where the module is off for a parent login. A descriptive
grade's skill or area may wrap onto a second tooltip line. A gateway envelope
that fails validation names its field in `at`. `get_subject_frequency` covers
more than 256 lessons, and `get_completed_lessons` rejects contradictory item
ranges. No MCP code changed. `release_verification/measure_tools.py`: 133519
bytes for 32 default tools and 146860 bytes for 36 tools, unchanged.

## 2.10.3 No behaviour points as a final grade

2.10.3 pins API 1.11.3, whose `final_grades()` fails with `PARSE` instead of
reading a merged `Zachowanie` cell that covers a current-grades column as a
summary value (krzysztofbury/librus-python-api#192). No MCP code changed;
`get_final_grades` reports the failure through the existing error path with
`at`. `release_verification/measure_tools.py`: 133519 bytes for 32 default
tools and 146860 bytes for 36 tools, unchanged.

## 2.10.3 release live check

Authorized by the owner's release request, on the tagged checkout (v2.10.3,
API 1.11.3) on 2026-11-22, `qualify_native.py --live` on the four owner
logins gave the same status counts as 2.10.2: academic 58 passed, 4
`VIEW_DISABLED`, 6 without a reference, with `get_final_grades`, `get_grades`
and `get_grades_window` passing with data on all four; communication 22
passed, 2 without a sent reference, 4 expected unsupported; homework_history
10 passed, 2 without a reference; v21 81 passed, `get_school_year_archive`
`TEMPORARILY_UNAVAILABLE` on all four, 2 expected unsupported.

## 2.10.2 Error results as text; a behaviour row wider than the grade table

2.10.2 pins API 1.11.2, which reads a `Zachowanie` row whose last cell spans
one column past the grade table's header, for exactly the cell spans
reported (krzysztofbury/librus-python-api#189). Error results are text only,
without `structuredContent`, because hosts on the TypeScript MCP SDK 1.x
validated it against the output schema even on an error. Every error test
reads the payload through `tests_native/errors.py::closed`, which asserts that
`structuredContent` is absent. `test_failure_stdio.py` checks the new `at`
field over stdio, on standard error, and that the planted marker appears in
neither. `release_verification/measure_tools.py`: 133519 bytes for 32 default
tools and 146860 bytes for 36 tools, unchanged.

## 2.10.2 release live check

Authorized by the owner's release request, on the tagged checkout (v2.10.2,
API 1.11.2) on 2026-11-21, `qualify_native.py --live` on the four owner
logins gave the same counts and request totals as 2.10.1: academic 58
passed, 4 `VIEW_DISABLED`, 6 without a reference (122 requests);
communication 22 passed, 2 without a sent reference, 4 expected unsupported
(66 requests); homework_history 10 passed, 2 without a reference (42
requests); v21 81 passed, `get_school_year_archive` `TEMPORARILY_UNAVAILABLE`
on all four, 2 expected unsupported (149 requests).

## 2.10.0 Windows page reads (#121), archive unavailable for now

2.10.0 pins API 1.11.0 (2.9.1 was tagged, never published).
`release_verification/measure_tools.py`: 133519 bytes for 32 default tools
(unchanged) and 146860 bytes for 36 tools (+26: `send_message`'s `reason` enum
gains `temporarily_unavailable`), 596 bytes under the 144 KiB budget.

- `test_failure_stdio.py::test_inspect_page_reads_a_page_with_browser_repairs`:
  `inspect-page profile` reads a page with a repeated attribute, a stray quote
  in a start tag, `nobr` and `&nbsp` without `;`. With API 1.10.2 it fails on
  libxml2 2.11.9 (a local lxml build, as in lxml's Windows wheels) and passes
  with 1.10.3; the Windows CI jobs run it on that libxml2.
- `test_check_tools.py::test_only_a_view_unavailable_for_now_passes_as_unavailable`:
  the archive's loading notice is reported as unavailable
  (`TEMPORARILY_UNAVAILABLE`, API 1.11.0), not as a failed check, while an
  HTTP 503 (`MAINTENANCE`) is still a failed check.
- `test_v21_stdio.py::test_the_live_qualifier_goes_on_past_a_view_unavailable_for_now`:
  `qualify_native.py` records `TEMPORARILY_UNAVAILABLE` and goes on with the
  login; `MAINTENANCE` still ends it.
- CI `Installed wheel (windows-11-arm)` runs the consumer tests with the x64
  Python the README recommends on Windows on ARM.

## 2.10.1 release live check

Authorized by the owner's release request, on the tagged checkout (v2.10.1,
API 1.11.1) on 2026-11-21, `qualify_native.py --live` on the four owner
logins gave the same counts as 2.10.0: academic 58 passed, 4 `VIEW_DISABLED`,
6 without a reference (122 requests); communication 22 passed, 2 without a
sent reference, 4 expected unsupported (66 requests); homework_history 10
passed, 2 without a reference (42 requests); v21 81 passed,
`get_school_year_archive` `TEMPORARILY_UNAVAILABLE` on all four, 2 expected
unsupported (149 requests).

## 2.10.1 Windows stores shared by several processes

2.10.1 pins API 1.11.1, whose Windows sidecar check treats a SQLite journal
deleted by another process's commit as absent
(krzysztofbury/librus-python-api#187). That repository's two-process
durable-send test failed in 36 of 180 repeated Windows CI runs before the fix
and in none after. No MCP code changed. `release_verification/measure_tools.py`:
133519 bytes for 32 default tools and 146860 bytes for 36 tools, unchanged.

## 2.10.0 release live check

Authorized by the owner's release request, on the tagged checkout (v2.10.0,
API 1.11.0) on 2026-11-21, `qualify_native.py --live` on the four owner
logins: academic 58 passed, 4 `VIEW_DISABLED`, 6 without a reference (122
requests); communication 22 passed, 2 without a sent reference, 4 expected
unsupported (66 requests); homework_history 10 passed, 2 without a reference
(42 requests); v21 81 passed, `get_school_year_archive`
`TEMPORARILY_UNAVAILABLE` on all four, 2 expected unsupported (149 requests).
On the unpublished v2.9.1 tag (API 1.10.3) the same archive notice was
`MAINTENANCE` and ended the v21 phase on the first login.

## 2.9.0 release live check

Authorized by the owner's release request, on the tagged checkout (v2.9.0,
API 1.10.2) on 2026-11-17, `qualify_native.py --live` on the four owner
logins: academic 58 passed, 4 `VIEW_DISABLED`, 6 without a reference (122
requests); communication 22 passed, 2 without a sent reference, 4 expected
unsupported (66 requests); homework_history 10 passed, 2 without a reference
(42 requests); v21 85 passed, 2 expected unsupported (149 requests), the same
counts as 2.8.1. `get_agenda` and `get_homework` results validated against the
new paged schemas on all four logins.

## 2.9.0 paged agenda and homework (#117)

2.9.0 pins API 1.10.2. `release_verification/measure_tools.py`: the catalog
measures 133519 bytes for 32 default tools and 146834 bytes for 36 tools,
within the 132 and 144 KiB budgets (135168 and 147456 bytes), 2644 bytes
more than 2.8.1 in each profile because both tools gain the paging inputs and
outputs.

- `test_school_paging.py`: through `NativeServer.call_tool` with the API
  client's agenda and homework reads stubbed, 40 items of about 5 KB come back
  page by page, every item in order, each page within 512 KiB and valid
  against the published schema, with `size_limit` reasons. A cursor sent with
  another year, month, `date_from` or `date_to` gets `INVALID_INPUT` before any
  read; a changed collection gets `STALE_CURSOR`; small and empty results are
  one page and `limit` pages by count. Before the fix, the developer recorded
  `LIMIT` for both large cases on `main` (#117).
- The installed-wheel gate (`release_verification/verify_wheel.py`) checks the
  default catalog against 132 KiB, as `test_native_stdio.py` does.

## 2.8.1 release live check

Authorized by the owner's release request, on the tagged checkout (v2.8.1,
API 1.10.1) on 2026-11-15, `qualify_native.py --live` on the four owner
logins: academic 58 passed, 4 `VIEW_DISABLED`, 6 without a reference (122
requests); communication 22 passed, 2 without a sent reference, 4 expected
unsupported (66 requests); homework_history 10 passed, 2 without a reference
(42 requests); v21 85 passed, 2 expected unsupported (149 requests), the same
counts as 2.8.0. `get_grades` and `get_grades_window` passed on all four
logins in the academic and v21 phases.

## 2.8.1 descriptive grades shown as boxes

2.8.1 pins API 1.10.1, which reads a descriptive grades table whose cells show
grade boxes and whose detail rows are filled in, without the gateway.
`release_verification/measure_tools.py`: the catalog is unchanged at 130875
bytes for 32 default tools and 144190 bytes for 36 tools.

- `test_v21_stdio.py`: over stdio, `get_grades` and `get_grades_window` return
  the grades of a synthetic box table, and no `/Auth/` gateway request is
  made. The test fails on API 1.10.0 and passes on 1.10.1.
- The box layout parsing and its fail-closed cases are covered by the API's
  `tests/test_gateway_grades.py` (1.10.1); the API's 1.10.1 release live check
  passed on the four owner logins.

## 2.8.0 release live check

Authorized by the owner's release request, on the tagged checkout (v2.8.0,
API 1.10.0) on 2026-11-14, `qualify_native.py --live` on the four owner
logins: academic 58 passed, 4 `VIEW_DISABLED`, 6 without a reference (122
requests); communication 22 passed, 2 without a sent reference, 4 expected
unsupported (66 requests); homework_history 10 passed, 2 without a reference
(42 requests); v21 85 passed, 2 expected unsupported (149 requests).
`get_justifications` passed with populated coverage on both parent logins and
was `expected_unsupported` on both student logins.

## 2.8.0 behaviour points (#103)

2.8.0 pins API 1.10.0. `release_verification/measure_tools.py`: the
catalog measures 130875 bytes for 32 default tools and 144190 bytes for 36
tools, within the 128 and 144 KiB budgets (131072 and 147456 bytes), 1734
bytes more than main at 7c67e3f (with #109 and #110) in each profile.

- `test_v21_stdio.py`: over stdio, `get_grades` and `get_grades_window` return
  `behaviour_points` from a synthetic `Zachowanie` row (tally 50 with entries
  +5 and -3 in semester 1, -7 alone in semester 2) and an empty list without
  that row; grade `items` and `pagination` are equal with and without it, and
  a cursor from the page without points continues the page with them; every
  page carries the points; a window keeps the tally with only the entries in
  its range and leaves out an item without one; every result matches the
  published schema; no behaviour detail page is requested.
- The behaviour-row parsing itself is covered by the API's
  `tests/test_grade_records.py` (1.10.0).
- Live qualification on main at 6e8c5d9 (API 1.10.0), authorized by the
  owner on 2026-11-14 and run on the four owner logins: `qualify_native.py
  --live --phase academic` 58 passed, 4 `VIEW_DISABLED` (completed lessons),
  6 without a reference (122 requests, as in 2.5.0); `get_grades` and
  `get_grades_window` passed on all four, their results validated by the MCP
  client against the published output schemas. The qualifier does not record
  `behaviour_points`; the API's 1.10.0 live check found none on these logins,
  so a populated row is still unproven live.

## 2.8.0 e-Justifications (#102)

Pins API 1.10.0. `release_verification/measure_tools.py`: the catalog
measures 129141 bytes for 32 default tools and 142456 bytes for 36 tools,
within the 128 and 144 KiB budgets (131072 and 147456 bytes).

- `test_v21_stdio.py`: over stdio on a parent login, `get_justifications`
  returns a range entry and a one-day entry with lessons, in page order, with
  the page's default window as `date_from` and `date_to`; a cursor pages
  them, is refused for another login before any request, and every result
  matches the published schema; the explicit empty list is `items: []`; the
  list is only read with GET, never filtered by a POST. A login without the
  parent account group gets `UNSUPPORTED_CAPABILITY` with no request to the
  list.
- `test_v21_stdio.py`: the live qualifier's `call` records a parent result
  as passed with either coverage (`populated` or `empty`) and a student
  login's refusal as `expected_unsupported`; `get_justifications` is in the
  `v21` phase.
- `test_check_tools.py`: `check-tools` reads the tool on a parent login and
  reports a student login as unavailable without requesting the list.
- The list parsing and the account-group guard are covered by the API's
  tests (1.10.0).
- Live qualification on main at 6e8c5d9, authorized by the owner on
  2026-11-14: `qualify_native.py --live --phase v21` on the four owner logins
  85 passed and 2 `expected_unsupported` (149 requests). `get_justifications`
  passed with populated coverage on both parent logins (3 and 1 entries) and
  was `expected_unsupported` on both student logins.

## 2.7.0 grade IDs and correction links

2.7.0 pins API 1.9.0. `release_verification/measure_tools.py`: the catalog
measures 126132 bytes for 31 default tools and 139463 bytes for 35 tools,
within the 128 and 144 KiB budgets.

- `test_v21_stdio.py`: over stdio, `get_grades` and `get_grades_window`
  return `grade_id`, and in the `all` scope `corrects` and `corrected_by`
  from a correction bracket; the `week` and `last_login` scopes leave both
  null; a date window keeps a link whole from either side; every result
  matches the published schema; no detail page is requested. Directly: a
  chain of three links each grade to the ones before and after it, and a
  grade without an ID keeps null links.
- The bracket parsing itself is covered by the API's
  `tests/test_grade_corrections.py` (1.9.0).
- Release live check at the tagged commit acd25e8 with the published API 1.9.0
  (`qualify_native.py --live`, four owner logins, 2026-11-08):
  - academic: 58 passed, 4 `VIEW_DISABLED` (completed lessons, expected), 6
    without a reference (122 requests);
  - communication: 22 passed, 2 without a sent reference, 4 expected
    unsupported (66 requests);
  - homework_history: 10 passed, 2 without a reference (42 requests);
  - v21: 83 passed (147 requests).
  - `librus-mcp check-tools` from the tag: 81 results OK and schema-valid,
    completed lessons reported as unavailable.

## 2.6.0 check-tools coverage, announcement pages, calendar consent

2.6.0 pins API 1.8.4. `release_verification/measure_tools.py`: the catalog
measures 125293 bytes for 31 default tools and 138624 bytes for 35 tools,
within the 128 and 144 KiB budgets.

- `test_check_tools.py`: every tool in the three catalog profiles is either
  checked or refused with a reason; derived arguments validate against the
  published input schemas on a Sunday, 31 December, 1 January and a leap day;
  a refused `--tool` makes no request; a default run on the loopback wire
  touches no route the API marks as consuming, mark-read or send (modern and
  legacy, modern-only tools not applicable on legacy).
- `test_read_boundaries.py`: four announcements of about 60000 characters of
  quotes (about 960 KiB returned at once, `LIMIT` on 2.5.3) come back in two
  pages ending with `size_limit`, each under 512 KiB, in order; a cursor is
  bound to its login and source; short items page by `limit`.
- `test_notification_stdio.py`: agenda without consent is `CONSENT_REQUIRED`
  with `requires: allow_consume_events` and no Librus request; repeated
  categories stay `INVALID_INPUT`.
- Authorized live run on the four owner logins (2026-11-08, branch build with
  the 1.8.4 wheel):
  - `check-tools` with `LIBRUS_MCP_LOG_OPERATIONS=1`: 21 tools per login plus
    `list_accounts`. Every result matched its schema, with 80 operation
    lines.
  - `get_completed_lessons` is `VIEW_DISABLED` on all four logins and is
    reported as unavailable.
  - One `get_student_information` returned a 17 KiB document instead of the
    usual 50 KiB profile and failed as `PARSE`. A rerun passed on all four.
  - `get_new_notifications` in a throwaway state directory gave
    `CONSENT_REQUIRED` with `requires` for `["agenda"]` and
    `["grades", "agenda"]` with no operation line, and `INVALID_INPUT` for
    repeated categories. Nothing was staged.
  - Two logins first failed every all-view grade tool with `PARSE`, with API
    1.8.3 too, on multi-line formative tooltips and repeated `Poprawa oceny`
    lines. API 1.8.4 fixes both.
- Release live check at the tagged commit 2533448 with the published API 1.8.4
  (`qualify_native.py --live`, four owner logins, 2026-11-08):
  - academic: 58 passed, 4 `VIEW_DISABLED` (completed lessons, expected), 6
    without a reference (122 requests);
  - communication: 22 passed, 2 without a sent reference, 4 expected
    unsupported (66 requests);
  - homework_history: 10 passed, 2 without a reference (42 requests);
  - v21: 83 passed (147 requests).

## 2.5.3 community reports, stable grade paging

2.5.3 pins API 1.8.3. Successful result shapes are unchanged; grade items
within a subject follow semester, day and content instead of page order.

- `test_v21_stdio.py`: grade continuations survive a cell whose grades come
  back in a different order on alternate reads (fails without the change);
  same-day point items follow their content.
- `test_native_stdio.py`: `get_recipient_types`, `get_recipient_choices` and
  `get_recipients` are not read-only and not destructive (#66).
- The catalog measures 123891 bytes for 31 default tools and 137222 bytes for
  35 tools.
- Authorized live runs on the four owner logins with the published API 1.8.3,
  before publication: `qualify_native.py --live` academic 60 passed, 4
  `VIEW_DISABLED`, 4 without a reference (124 requests); communication 22
  passed, 2 without a sent reference, 4 expected unsupported (66 requests);
  homework_history 10 passed, 2 without a reference (42 requests); v21 83
  passed (147 requests). With API 1.8.2 the same day, attendance failed with
  `PARSE` on two logins (the e-Usprawiedliwienia notice) and v21 grade
  continuations returned `STALE_CURSOR` on two logins.

## 2.5.2 audit fixes

2.5.2 pins API 1.8.2 and changes no successful result shape.

- `test_notification_stdio.py`: with every archive name taken, adoption returns
  `STORAGE`, keeps the source and each preserved file, and resumes once a name
  is free (POSIX; 1.x pending events are not read on Windows).
- `test_config.py`: configuration ownership follows the effective user.
- `test_catalog_schema.py`: `get_agenda` publishes the years the API accepts.
- The catalog measures 123731 bytes for 31 default tools and 137062 bytes for
  35 tools, unchanged from 2.5.1.
- Authorized live runs on the four owner logins with the published API 1.8.2,
  before publication: `qualify_native.py --live` academic 58 passed, 4
  `VIEW_DISABLED`, 6 without a reference (122 requests); communication 22
  passed, 2 without a sent reference, 4 expected unsupported; homework_history
  10 passed, 2 without a reference; v21 81 passed.

## 2.5.1 lucky number and page summaries

2.5.1 pins API 1.8.1 and changes no successful result shape. `get_timetable`
accepts any date in the week; a received message opens without a separate
consent unless `mark_read_consent` is on, and a refused open returns
`CONSENT_REQUIRED`.

- `test_inspect_page_needs_no_configuration` also runs `inspect-page profile`
  through the CLI.
- `test_academic_stdio.py` reads a timetable by a Thursday and gets its week;
  an impossible calendar date stays `INVALID_INPUT` without a request.
- `test_message_stdio.py`: by default a received message opens without
  `allow_mark_read`; `false` returns `CONSENT_REQUIRED` with `requires` and
  dispatches nothing. With `mark_read_consent` the server instructions say so,
  an open without `true` is refused before dispatch and `true` opens it.
  `test_read_boundaries.py`: a binding failure stays `INVALID_INPUT` with or
  without consent.
- The catalog measures 123731 bytes for 31 default tools and 137062 bytes
  for 35 tools (116 more than 2.5.0: the `get_timetable` date and
  `get_message_content` descriptions and its nullable consent input).
- Authorized live runs on the four owner logins with the published API 1.8.1:
  `qualify_native.py --live` academic 60 passed, 4 `VIEW_DISABLED`, 4 without
  a reference (124 requests); communication 22 passed, 2 without a sent
  reference, 4 expected unsupported; homework_history 10 passed, 2 without a
  reference; v21 81 passed. Through an MCP client: `get_timetable` for
  Thursday 2026-10-29 returned the week of Monday 2026-10-26; on an
  already-read received message `allow_mark_read=false` returned
  `CONSENT_REQUIRED` with `requires`, an omitted consent opened it, and with
  `mark_read_consent` an omitted consent returned `CONSENT_REQUIRED`.
  `check-tools` with `LIBRUS_MCP_LOG_OPERATIONS=1`: `get_student_information`
  OK on all four, lines carry `status=200`. Session recovery, the lucky number
  and the consent error were verified live in the API before its release.

## 2.5.0 failure diagnostics

- `test_failure_stdio.py` serves a grade tooltip the parser rejects, with a
  marker in the subject and tooltip and an alias that looks like a name. The
  error result's `where` ends at `markup:tooltip_fields`, and neither the
  result nor the server's stderr contains the marker or the alias. With
  `LIBRUS_MCP_DIAGNOSE_FAILURES=1` stderr also holds the masked tooltip
  structure. `inspect-page` runs without configuration.
- `tests_native/errors.py` checks the diagnostic fields of every asserted
  error result: code locations only, a class name, both versions.
- `test_output_schemas_accept_fields_a_later_release_adds`: no published
  output schema has `additionalProperties: false`; input schemas keep it.
- The 2.4 report reproduced: a 2.4.1 grade result fails validation against the
  2.3.1 catalog (`point_results`, `record_type: "point"`) and passes against
  2.4.x, matching the tester's `Invalid structured content` error.
- The catalog measures 123615 bytes for 31 default tools and 136927 bytes for
  35 tools.
- Authorized live run on the four owner logins with the published API 1.8.0:
  `qualify_native.py --live` academic 58 passed, 4 `VIEW_DISABLED`, 6 without
  a reference (122 requests, 20 more than 2.4.1: the gateway reads of the one
  new-schema login, two logins); communication 22 passed, 2 without a sent
  reference, 4 expected unsupported; homework_history 10 passed, 2 without a
  reference; v21 81 passed. `check-tools` with `LIBRUS_MCP_LOG_OPERATIONS=1`:
  20 tool calls OK, 20 operation lines, no alias or login in either output.

## 2.4.1 grade fixes

2.4.1 pins API 1.7.1 and changes no tool, input or result shape.

- The real point-grade page relayed by the school that reported 2.4.0 parses
  offline through the API and the MCP item mapping: 19 `point` items, one
  `numeric` formative mirror with its `formative_id`, 63 `point_results` and
  21 final summaries. The page is not committed; API 1.7.1 has original
  fixtures that follow its structure.
- An authorized live read found two owner logins failing every grade tool
  with `PARSE` on 2.4.0, from a multi-line teacher comment. On 2.4.1,
  `scripts/qualify_native.py --live --phase academic` passed every grade tool
  on all four logins: 58 passed, 4 `VIEW_DISABLED` (completed lessons, as
  before) and 6 detail checks without a reference, 102 requests.
- The catalog is unchanged: 126051 bytes for 31 default tools and 139595 bytes
  for 35 tools.

## 2.4.0 point grades

API 1.7.0 reads the "Oceny punktowe" table; MCP 2.4.0 adds the `point`
grade record type. The cause, both grade reads failing with `PARSE`, was
reproduced offline from a relayed screenshot: the point table is a second
table with current-grade headers, and an annual title in it made the summary
read ambiguous too.

- `test_point_grades_are_scores_with_their_period_result` serves an original
  point table over loopback. It checks the `point` items of both grade tools
  against the published output schema, their scale category and metadata, the
  "Wyn.I" result in `point_results` and not in `averages`, the point subject
  in final grades, and the point entries in grade notifications. It fails on
  API 1.6.4.
- An authorized live read of `grades`, `grades_window` and `final_grades` on
  the four owner logins, none of which has point grades, returned the same
  counts on API 1.7.0 as on 1.6.4, both from source and from the tagged wheel.
- `scripts/qualify_native.py --live --phase academic` on 2.4.0 with the
  published API 1.7.0: every grade tool passed on all four logins; 58 checks
  passed, 4 `get_completed_lessons` returned `VIEW_DISABLED` as before, and 6
  detail checks had no reference, two more than in 2.3.x because two logins'
  calendars currently list no detail entry. 102 requests.
- A live check on a point-grade account is pending.
- The catalog measures 126051 bytes for 31 default tools and
  139595 bytes for 35 tools.

## 2.3.1 tool definitions

2.3.1 rewrites tool and parameter descriptions; names, titles, annotations
and schemas are unchanged apart from descriptions and the alias pattern. A
comparison of the 2.3.0 and 2.3.1 all-feature catalogs with every
`description` removed found no difference other than the `account_alias`
pattern, whose new form accepted the same strings as the old one in Python
`re`, pydantic-core and ECMAScript over all 402234 strings of up to five
characters from an alphabet of printable, space, control and Unicode space
characters.

- `test_catalog_schema.py` also asserts a description on every input property
  in all three profiles; on 2.3.0 the default, minimal and all-feature
  profiles fail.
- pytest-timeout fails a test after 120 seconds; a parametrized test hanging
  inside `asyncio.run` failed with its parameter id. The slowest test takes
  about five seconds.
- The catalog measures 125729 bytes for 31 default tools and 139273 bytes for
  35 tools.

## 2.3.0 distribution qualification

2.3.0 adds the self-hosted HTTP transport, the container image, the MCP Bundle,
the MCP Registry listing and a single environment login; tools, inputs and
results are unchanged apart from titles and explicit destructive hints.

- `test_http_transport.py` owns HTTP: only one matching bearer token reaches
  MCP (missing, wrong, other scheme, non-ASCII and duplicate headers and
  `OPTIONS` get 401, lifespan always passes), token sources fail closed, the CLI
  refuses transport options outside serving and refuses HTTP without a token,
  WebSocket scopes are closed, and a real subprocess serves two logins over
  HTTP with grade reads from the synthetic wire, answers 421 for an unlisted
  Host, accepts a proxy's bare Host name under `NAME:*` and answers 413 above
  1 MiB. Blocking the lifespan in the middleware fails 25 cases; matching
  `NAME:*` only with a port fails the bare-name case. With stand-ins for every
  parser, event loop and WebSocket library `uvicorn` would pick on its own, the
  server still runs on h11 and asyncio without WebSocket support (#230);
  removing any of the three settings fails that case. A server started through
  the CLI, on the loopback default and with `--allowed-host`, answers 421 to a
  foreign, look-alike or non-numeric-port `Host`, 403 to a foreign, `null` or
  doubled `Origin` and 401 without the token, each on the handshake, 2026-07-28
  and `GET` requests, which `mcp` checks separately (#241). With `--allowed-host`
  it also answers 421 to a subdomain of the allowed name and 403 to a loopback
  origin or an `http` or `https` origin of that name. With `mcp` 2.3.0 both
  cases fail.
- `test_config.py` owns the environment login, whose 8 cases fail without it,
  and the read-only mount error for a shared configuration file.
- `test_catalog_schema.py` asserts a title and explicit effect hints on every
  tool in the default, minimal and all-feature profiles; 3 profiles fail
  without the metadata. The catalog measures 120521 bytes for 31 default tools
  and 133772 bytes for 35 tools.
- `release_verification/test_registry_metadata.py` keeps `server.json`, the
  README marker and the Dockerfile label in step with the version.
- `verify_mcpb.py` starts the bundle through its own `mcp_config` command, and
  CI runs it on Linux, macOS and Windows. `verify_image.py` checks the image
  label, version, unprivileged user and contents, a stdio session from a
  read-only two-login file, and HTTP as the image user with a named volume:
  401 without the token, 421 for an unlisted Host, served with the token. CI
  builds the image from source and starts an arm64 build under QEMU; the
  release builds it from the verified wheel and verifies the pushed image.

Locally, on the candidate: 143 passed and 1 Windows-only skip from source, 137
passed and 1 skip from the isolated wheel built from the sdist, ruff, format,
strict mypy, Bandit, pre-commit, `mcp-publisher validate` and `mcpb validate`
passed. The README Docker Compose setup was followed with a locally built image:
401 without the token, 421 for an unlisted Host, both logins served, state kept
in `./data`.

On 2026-10-26 the candidate passed the installed MCP academic profile over
stdio: **56 reads** plus four identity checks with strict schema validation.
Four disabled completed-lesson views and four absent homework-detail references
were reported separately, using **104 requests and 3695812 response bytes**.
The live profile does not exercise HTTP; the transport serves the same runtime
and is verified offline and in the container checks.

## 2.2.2 security-update qualification

API 1.6.4 replaces the backtracking regular expression that decided whether a
message body is an XML wrapper with a linear scan (GHSA-c9qq-qqr2-hf23). The
library owns the regression tests; MCP source and tool catalog are unchanged.
Publishing moves to pypi-publish 1.14.3 and CI to setup-uv 10.3.2.

On 2026-10-26, after API 1.6.4 was published and its PyPI hashes matched the
lock, `pip-audit` of the full lock reported no known vulnerabilities, and the
candidate passed the source suite and the isolated wheel-from-sdist suite:
**89 passed, 1 Windows-only skip** in each. Ruff, format, strict mypy, Bandit,
native MIT archive inventory and installed CLI/stdio identity checks passed.
The installed MCP academic profile passed **56 reads** plus four identity
checks with strict schema validation. Four disabled completed-lesson views and
four absent homework-detail references were reported separately, using **104
requests and 3675065 response bytes**. The live profile does not open message
bodies; the fixed rendering is verified by the library's tests and a crafted
63 KB body rendered in 6 ms on the published 1.6.4.

## 2.2.1 attachment-namespace qualification

2.2.1 restores the optional `attachment_ref.archived` input that 2.2.0 removed.
It is the file's own namespace, which the API reads from the message detail's
`archive` field, so a current-mailbox message can carry archive-namespace files.
`test_attachment_stdio.py` owns the contract over real stdio:
- an omitted flag follows the message reference;
- an explicit flag selects the file's namespace;
- an archive message with `archived=false` fails before HTTP;
- a current message whose detail reports `archive: 1` downloads through the
  archive route, using the flag `get_message_content` returned.

Against the 2.2.0 implementation all three new cases fail. Against 2.1.3 only
the omitted-flag archive case fails. The catalog measures 119222 bytes for 31
default tools and 132354 bytes for 35 tools with all features. `pip-audit` of
the full lock reports no known vulnerabilities.

On 2026-10-25 the candidate passed the source suite and the isolated
wheel-from-sdist suite: **89 passed, 1 Windows-only skip** in each. Ruff,
format, strict mypy, Bandit, native MIT archive inventory and installed
CLI/stdio identity checks passed. The installed MCP academic profile passed
**56 reads** plus four identity checks with strict schema validation. Four
disabled completed-lesson views and four absent homework-detail references were
reported separately, using **104 requests and 3656389 response bytes**. The live
profile does not download attachments, so namespace selection is verified
offline only.

## 2.2.0 attachment-mailbox qualification

`download_attachment` drops its outer `attachment_ref.archived` input and takes
the mailbox from the message reference (#57, #58). `test_attachment_stdio.py`
owns the change over real stdio: current and archive references reach their own
attachment routes, and the retired field is rejected before any request. Both
cases fail against the 2.1.3 implementation. The catalog now measures 119149
bytes for 31 default tools and 132281 bytes for 35 tools with all features.
opentelemetry-api moves to 1.45.1; `pip-audit` of the full lock reports no
known vulnerabilities.

On 2026-10-25 the candidate passed the source suite and the isolated
wheel-from-sdist suite: **88 passed, 1 Windows-only skip** in each. Ruff,
format, strict mypy, Bandit, native MIT archive inventory and installed
CLI/stdio identity checks passed. The installed MCP academic profile, with the
newest permitted dependencies and strict schema validation for every successful
result, passed **56 reads** plus four identity checks. Four disabled
completed-lesson views and four absent homework-detail references were reported
separately. The shared budget recorded **104 requests and 3640413 response
bytes**. The live profile does not download attachments, so the mailbox
selection is verified offline only. No message bodies, sends, read-once
endpoints or production durable state were used.

## 2.1.3 security-update qualification

API 1.6.3 only raises its aiohttp floor. The MCP lock moves aiohttp, mcp,
mcp-types, multidict, PyJWT and yarl to releases without known advisories; MCP
source is unchanged. On mcp 2.3.0 the catalog still measures 119195 bytes for 31
default tools and 132327 bytes for 35 tools with all features.

On 2026-10-22, after API 1.6.3 was published and its PyPI hashes matched the
lock, `pip-audit` of the full lock reported no known vulnerabilities, and the
2.1.3 candidate passed the source suite and the isolated wheel-from-sdist suite:
**86 passed, 1 Windows-only skip** in each. Ruff, format, strict mypy, Bandit,
native MIT archive inventory and installed CLI/stdio identity checks passed.
API's installed release profile passed all 60 checks across four independent
authorized logins using 98 requests. The installed MCP academic profile, in an
environment resolved with the newest permitted dependencies (mcp 2.3.0, aiohttp
3.14.5, multidict 7.1.0, PyJWT 2.15.1), passed **58 reads** plus four identity
checks with strict schema validation for every successful result. Four disabled
completed-lesson views and two absent homework-detail references were reported
separately. The shared budget recorded **106 requests and 3640262 response
bytes**. No message bodies, sends, read-once endpoints or production durable
state were used.

## 2.1.2 school-layout qualification

API 1.6.2 accepts behaviour points in the grades `Zachowanie` row (validated and
left out of the results) and another school's completed-lesson layout. MCP code
changes are behaviour-preserving refactors, and the catalog still measures
119195 bytes for 31 default tools and 132327 bytes for 35 tools with all
features.

On 2026-10-19, after API 1.6.2 was published and its PyPI hashes matched the
lock, the 2.1.2 candidate passed the source suite and the isolated
wheel-from-sdist suite: **86 passed, 1 Windows-only skip** in each. Ruff,
format, strict mypy, Bandit, native MIT archive inventory and installed CLI/stdio
identity checks passed. API's installed release profile passed all 60 checks
across four independent authorized logins using 98 requests. The installed MCP
academic profile, with strict schema validation for every successful result,
passed **58 reads** plus four identity checks, including both grade tools on
each login. Four disabled completed-lesson views and two absent homework-detail
references were reported separately, so the new completed-lesson layout is
verified offline only. The shared budget recorded **106 requests and 3517193
response bytes**. No message bodies, sends, read-once endpoints or production
durable state were used.

## 2.1.1 school-read regression qualification

API 1.6.1 accepts both Sunday grade-date suffixes and preserves calendar closure
events without an ordinary-detail reference. MCP publishes clock fields with
an offset-optional ISO time pattern, preserving school wall time.

`test_academic_stdio.py` now validates all successful results against their
published output schemas. The strict `time` checker in `published_schema.py`
requires the RFC 3339 offset that strict hosts enforce, unlike jsonschema's
built-in time checker. This regression failed on the timetable before the fix.
An independent AJV 8.17.1 + ajv-formats 3.0.1 check of an actual synthetic stdio
timetable result passed with the corrected schema; restoring `format: time`
produced 14 format-validation errors on the same payload.

On 2026-10-12, paired local wheels passed the installed consumer suite:
**86 passed, 1 Windows-only skip**. API's installed release profile passed all
60 checks across four independent authorized logins using 98 requests. The MCP
academic profile, with strict schema validation for every successful result,
passed **60 reads**, including both grade tools, timetable and agenda on each
login. Four disabled completed-lesson views and four absent homework-detail
references were reported separately. The shared budget recorded **104 requests
and 3395782 response bytes**. No message bodies, sends, read-once endpoints or
production durable state were used. Disposable builds and environments were
removed. This is pre-publication evidence, not proof of deployment.

The updated catalog measures 119195 bytes for 31 default tools and 132327 bytes
for 35 tools with all features, within the existing 128/144 KiB budgets.

After API 1.6.1 was published and its PyPI hashes confirmed, the exact 2.1.1
candidate passed the source suite and isolated wheel-from-sdist suite again:
**86 passed, 1 Windows-only skip** in each. Ruff, format, strict mypy, Bandit,
native MIT archive inventory and installed CLI/stdio identity checks passed.

## 2.1 qualification

The 2.1 candidate pins API 1.6.0. `test_v21_stdio.py` owns the new consumer
contracts over real stdio and independently authored loopback responses:
formative paging/mirror IDs/date filtering/source drift; archive years and
achievements with empty/raw marks; class-free date/lesson ranges; modern
directory paging, unread counter projection, archive/filter continuation and
pre-I/O account/context/folder/query rejection. Existing suites retain ownership
of send, notification and attachment persistence/consent.

`test_message_stdio.py` covers the new legacy receipt class field, and
`test_native_stdio.py` covers redacted module-unavailable outcomes without a
second authentication. POSIX directory tests establish their starting modes
explicitly so they exercise the same boundary under a private umask.

Local Linux/Python 3.14.7 source qualification on 2026-10-09: **86 passed,
1 Windows-only skip**. Ruff/format, strict mypy, Bandit, lock consistency and
changed-file pre-commit checks pass. The MIT sdist rebuilds a wheel successfully.
Catalogs measure 119021 bytes/31 tools by default and 132153 bytes/35 tools with
all features, with typed outputs throughout. The isolated wheel rebuilt from
sdist also passes **86 tests, 1 Windows-only skip**, installed CLI/stdio identity,
schema and catalog-budget checks. Hosted
[CI run 37915990868](https://github.com/krzysztofbury/librus-mcp/actions/runs/37915990868)
passed on PR head `73b2c8e`: installed Linux/macOS 86 passed/1 skip each, Windows
65 passed/22 declared-profile skips, plus the Linux lint/test/build job.
PR #44 merged as `f569f19`; the annotated `v2.1.0` tag points to that commit.
The retained mutation report is migration-era evidence, not a refreshed 2.1 baseline.

### Published 2.1.0 artifacts

[Publish run 37916417945](https://github.com/krzysztofbury/librus-mcp/actions/runs/37916417945)
passed release identity, source, installed artifact and checksum verification,
then published through the protected `pypi` environment on 2026-10-09.
Downloaded PyPI bytes and PyPI metadata independently match the sealed workflow
artifact's SHA256 manifest:

- Wheel: `712d8b3fa1a07fbef317a963cd083388d9e21a966073e4af6633f779026438b1`.
- Sdist: `7aa1ffa47c2ab38ac422268fd446b888f892f911c3ab23b810613af4ea35652b`.

A fresh `uvx --no-config --isolated --python 3.14 --from librus-mcp==2.1.0
librus-mcp` installation with an empty disposable cache, outside the checkout,
reported version 2.1.0 and passed private synthetic config validation, stdio
initialization, all 31 default tool schemas, the catalog byte budget and offline
account listing. Metadata pins API 1.6.0. No live account was used for this
post-publication smoke check. All task-owned verification scratch was removed.

### Pre-publication live qualification

Authorized live qualification on 2026-10-09 used the locally built wheel and API
1.6.0 outside the checkout: **82 successful checks across four independent
logins**, using **126 requests and 1164769 response bytes**, within the shared
budget. Both grade tools returned formative data. School-year archives covered
populated and explicit empty results. Class-free-day and teacher-subject paging,
received/sent correspondent discovery and filters, current/archive inbox/outbox
summaries, unread filtering and available continuation paths passed. Counter
responses were typed successfully; the check does not establish additional
semantics for upstream counter names.

These are bounded samples, not exhaustive histories: one continuation at most
per returned cursor, and filters only when discovery supplied a reference.
Empty lists are recorded as empty, not populated coverage. No bodies, downloads,
sends, notification polling or production durable-state changes were exercised.
The qualifier's disabled feature profile was also checked with a synthetic config.
All task-owned build, installation and qualification scratch was removed.

For separately authorized ordinary live reads only:

```bash
uv run python scripts/qualify_native.py --live --phase v21 --config /private/path/config.json
```

This profile checks both grade tools, school-year history, class-free days,
modern discovery/counters, current/archive inbox/outbox lists, unread filtering,
one continuation per available cursor and one filter per available correspondent
list. The shared invocation budget is 240 requests, 360 seconds and 16 MiB.
Outputs contain slot numbers, tool/status/coverage and counts, never account
aliases, school text or references. Optional stores, sends and files are explicitly
disabled. No received/sent body open, download, notification poll, read-once
consumption or production-state migration is part of this profile. Authentication
still changes last-login baselines and grade scope selects the session view.

## Baseline and current test selection

The apix-era suite passed **569 tests** before dependency removal on 2026-10-05.
It is retained in `legacy_reference/tests/` as a GPL-scoped migration reference, not installed with the native
package and not executed by native CI. Many tests import apix/private wrappers or
assert deliberate 1.x contracts; they cannot truthfully validate 2.0 unchanged.
No apix dependency is retained to make that suite importable.

The active suite is `tests_native/`, selected by the pytest configuration and CI.
New tests exercise the public native application rather than legacy manager
mocks. The reduced initial test count alone was **not full 1.x safety parity**.
The owner map below identifies the retained native consumer invariants.
Historical wrapper mocks are not release requirements;
do not remove an independent safety proof without identifying its owner.

## Proof-owner map

| Legacy tests/concerns | Final owner and required evidence |
| --- | --- |
| CLI, config, credential files, feature gates | MCP; native tests cover selection, redaction, private-file limits, duplicate aliases, unavailable features, persistent context-key provisioning and explicit offline doctor/storage diagnostics. |
| MCP stdio/catalog/output models, tool errors, context budgets | MCP; native tests cover 32 default, 36 all-feature and 28 minimal tools, schema compilation, effects/projections, input/domain redaction, whole-result byte caps, pre-I/O cursor/reference guards and host-wide budget exhaustion. Installed profiles enforce 132/144 KiB catalog bounds. |
| Login cookies, retries, request limits, metadata caches, parser rules | API; use its existing public transport/parser proof. MCP retains real service-to-loopback tests for routing/traffic integration, not duplicate parsers. |
| Notification files, locks, pending spools, collision handling | API owns native transactions; MCP tests cover real old files -> reviewed bootstrap -> restart -> historical poll/ack, mirror/hash conflicts, malformed input, capacity rejection, manifest interruption and per-account quarantine. Raw checkpoint retention, archive round-trip and loss-consenting uncertainty resolution use public contracts. Supported platform profiles pass hosted acceptance; no automatic rollback is promised. |
| Send preview/confirmation, feature consent and UNKNOWN recovery | API owns durable claims/outcomes; MCP stdio tests cover both backends, exact token/payload binding, consent, native HTTP, restart recovery, accepted/rejected/unknown outcomes, cancellation/disconnect and no resubmission. Store-error projection is consumer-owned; claim/save transaction internals remain API-owned. |
| Attachment destination policy, consent and resources | API owns stream/publication; MCP stdio tests cover both backends, context binding, private publication, credential-free download, no implicit body open, incomplete-stream cleanup, inert snapshots/restart and post-publication snapshot fallback. Resource tests own capacity/expiry/no-follow checks. Windows native publication and POSIX snapshots pass their declared hosted profiles. |
| Wheel, sdist, installed console entry, stdio identity | MCP; verifier updated for native namespace/CLI/catalog and absence of apix. Include full installed public integration tests in local qualification. |

The original synthetic HTTP fixture in `tests_native/wire.py` was authored in this
repository from source-informed API requirements. It is not copied from API tests
or an upstream capture, and does not claim live compatibility. It exercises real
authentication and public service operations through stdio with four independent
logins representing the same student, one denied account, malformed HTML, native
grades/attendance and one shared concurrency budget. Modern fixtures also prove
native handoff, message paging/content consent and directory selection without
copied upstream captures or another project's tests. Result projection tests must
not substitute mocked API returns for that runtime path.
