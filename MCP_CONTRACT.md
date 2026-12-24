# MCP 2.1 protocol contract

All MCP versions before 2.0 use apix. This native contract intentionally breaks 1.x
tool names/arguments, responses, configuration and durable workflows. There is no
compatibility adapter. See [MIGRATION_2_0.md](MIGRATION_2_0.md).

## Catalog and results

`tools/list` is authoritative, generated from `librus_mcp` annotations. Every input
and output schema is checked with the client's JSON Schema validator, including
representative reference/cursor payloads. All 32 default tools (including
notifications and attachments) have typed outputs. Enabling sending gives 36
tools; disabling notifications and attachments leaves 28. Behaviour notes
remain unregistered. Catalog listing is offline and does not authenticate.

School wall-clock and wall-datetime values retain their original offset-free
representation. Published schemas use ISO patterns with optional offsets instead
of RFC 3339 `time`/`date-time` formats, so strict hosts accept those values without
inventing a timezone or a DST fold.

```bash
uv run python release_verification/measure_tools.py
uv run python release_verification/measure_tools.py --all-features
```

The default and all-feature UTF-8 catalog budgets are both 256 KiB (132 and
144 KiB until 2.12.0, raised so a tool is not kept out for want of bytes). They count
descriptions, annotations, inputs and outputs. These are context-size gates, not
performance claims. The text block of a typed result is the same JSON value as
`structuredContent`, serialized compactly (UTF-8, no indentation) because many
hosts place it in model context. The complete result, including both
serializations, must fit 512 KiB or return `LIMIT`, never silently truncate.

Responses preserve native typed arrays, observations and explicit availability.
Attendance ratios use `0..1` or null, never inferred percentages. Collection
continuation is best effort, account/context/query-bound, and returns explicit
cursor/truncation information. Whole grade/attendance reads page by `limit`
(default 100) like the date-window tools, so results stay bounded by design.
Since 2.6.0 `get_announcements` pages too (`limit`, default 256, the API's
maximum, and a source-bound `cursor`). A page also ends before its items would
push the result over 512 KiB, with `pagination.reason` `size_limit` instead of
`item_limit`; its first item is always returned. A single announcement whose
own JSON is over the cap, which takes tens of thousands of control
characters, is still `LIMIT`, and the announcements after it are then out of
reach. Since 2.9.0 `get_agenda` and `get_homework` page the same way, with a
cursor bound to the month or date range. References are inert identifiers, not
upstream URLs.

Domain/protocol errors return `isError=true` and one text block holding
`{"error":{"code":"CLOSED_CODE","where":[...],"versions":{"mcp":"X","api":"Y"}}}`.
Since 2.10.2 an error result has no `structuredContent`: hosts on the
TypeScript MCP SDK 1.x validate `structuredContent` against the tool's output
schema even when `isError` is set, so they replaced every error with
`Structured content does not match the tool's output schema`
(librus-python-api#189). Read the JSON from the text block. For a page the
library could not read (`PARSE`, `UNSUPPORTED_CAPABILITY`, `INTERNAL_ERROR`),
2.10.2 adds `at`: where in the page it failed, as the masked element path and
the column counts compared (API `diagnostics.failure_locator`), never page
text or values; omitted when no page element is involved.
Since 2.5, `where` lists the failure's code locations in `librus_mcp` and
`librus_python_api` (`module:function:line`, the original site last; omitted
when there is none) and `versions` names both packages; unanticipated errors
add `exception`, the exception class name. Since 2.5.1, `CONSENT_REQUIRED`
means a call with an effect the user must agree to was made without that
consent, before any request, and adds `requires`, the name of the input that
grants it (`allow_mark_read` for a received message; since 2.6.0
`allow_consume_events` for `get_new_notifications` asking for new calendar
events with no stored batch to replay). A `send_message` refusal in the
confirmation form is `CONSENT_REQUIRED` without `requires`: the person
declined. Other invalid inputs stay
`INVALID_INPUT` without `requires`. Since 2.16.0 a `get_messages` call whose
dates the list does not support adds `hint` to `UNSUPPORTED_CAPABILITY`: a
fixed English sentence that says which inputs to change, never input values.
A dated call refused for any other reason has no `hint`. Code locations are opaque and
change between releases: report them, do not parse them. No validation
inputs, aliases, messages, credentials, tokens, HTML, causes or raw exception
text are included. Unanticipated errors are
`INTERNAL_ERROR`. Unsupported capability and valid empty results are distinct.
`MODULE_UNAVAILABLE` means the school's product lacks a module; it is distinct
from `VIEW_DISABLED`, `ACCESS_DENIED` and parser failures. Since 2.10.0,
`TEMPORARILY_UNAVAILABLE` means Synergia says this one view is unavailable for
now, such as the school-year archive while it is filled with the previous
year; other tools still work and a later call can succeed. `MAINTENANCE`
means Librus itself is down (HTTP 503).

## Output schema evolution (2.5)

Hosts validate results against the tool catalog they cached, and some keep it
across a server upgrade. From 2.5, output schemas do not publish
`additionalProperties: false` (input schemas still do, and results are still
built from closed models), so a later release can add an optional result field
without breaking such a host. A new enum value, a changed type, a renamed or
removed field still needs the host to reload the catalog; the CHANGELOG says
so for each release that has one. The symptom of a stale catalog is the
host's own error on a successful result, `Invalid structured content returned
by tool <name>` (Python SDK) or `Structured content does not match the tool's
output schema` (TypeScript SDK).

## Additive message dates (2.16, #218)

- `get_messages` accepts `date_from` and `date_to` (`YYYY-MM-DD`, each
  optional, both days included). Librus filters the list (API `start` and
  `end`, 1.16.0); nothing is filtered here. They work on a modern account's
  received, sent and archived received lists.
- The result and its cursor carry both dates, null when not given. A cursor
  continues only a list with the same dates, else `INVALID_INPUT` before any
  request. The cursor's `total_count` counts the filtered list. Cursors issued
  before 2.16 have no dates and continue an undated list.
- Dates on the archived sent list, together with `correspondent` or
  `unread_only`, or on a legacy account are `UNSUPPORTED_CAPABILITY` before any
  request. That error adds `hint`, a fixed sentence that says which inputs to
  change. A `date_from` after `date_to` is `INVALID_INPUT`.

## Additive e-Justifications (#102)

- `get_justifications` lists the e-usprawiedliwienia entries (API 1.10.0
  `justifications()`) in page order, with `date_from` and `date_to`: the
  window the list page shows without a filter, about the last month. Entries
  sent before it are not returned; there is no range input, because a range
  goes through the page's filter form, which the API does not post. The read
  is one GET and changes no filter or view Librus remembers, so it is
  annotated as an ordinary read, not a view selection.
- Each item has `start` and `end` (a one-day entry has `start == end` and its
  `lessons`; a range has no lessons), `absence_count`, `content` (the
  parent's text, multi-line), `teachers` (the notified teachers), `sent_at`
  (school wall time), `status` (`sent`, `justified`, `rejected`), nullable
  `decided_by` and `has_attachment`. Attachments are never fetched.
- Only a login whose `Me.Account.GroupId` is the parent group reads the list;
  any other login fails with `UNSUPPORTED_CAPABILITY` before any request,
  because the page ends a student login's session. `check-tools` and the live
  qualifier report that outcome as expected for this tool only.
- An empty list is `items: []`. Pages follow `limit` (default 100) and also end
  by size, like announcements (`pagination.reason` `size_limit`), since one
  entry's content can be long. Cursors are bound to the login and the list.

## Additive grade details (2.12, librus-python-api#225)

- Librus shortens a long grade comment in the grades list to about 100
  characters ending in `…`. Numeric, point and descriptive grade items gain
  `comment_truncated` (default `false`): true when the comment ends in an
  ellipsis. `comment` keeps the list's text, so notification identities and
  stored grades are unchanged. Only a grade with a `grade_id` can be read
  whole; point grades, formative mirrors and unlinked grades have none
  ([ADR 0001 in librus-python-api](https://github.com/krzysztofbury/librus-python-api/blob/main/docs/adr/0001-grade-comments-on-demand.md)).
- `get_grade_detail(account_alias, grade_id)` reads that grade's detail page
  (`/przegladaj_oceny/szczegoly/<grade_id>`), one GET with no view selection,
  annotated as an ordinary read. `data` has `grade_id`, `comment` (the whole
  text with its line breaks, or null) and `fields`, every label and value
  Librus shows, in page order. A non-numeric `grade_id` fails before any
  request.
- The catalog budgets rose to 256 KiB for both profiles so this tool could be
  added; the default catalog is 136042 bytes for 33 tools.

## Additive 2.7 grade IDs and corrections (#88)

- Numeric, point and descriptive grade items gain nullable `grade_id`: the
  grade's own Librus ID from its `/przegladaj_oceny/szczegoly/<digits>` link
  (API `grade_id`). It is stable across reads and scopes and is null for
  formative mirrors (`formative_id`), point entries and grades without a link.
  It is not a formative row's `assessment.detail_id`, which is another ID
  space. The grade tools never fetch the detail page; `get_grade_detail`
  (2.12) does, one grade per call.
- They also gain `corrects` and `corrected_by`, lists of `grade_id`s. In the
  `all` scope Librus draws a bracket around a corrected grade and its
  corrections, original first (API `GradeRecords.corrections`). A grade's
  `corrects` lists the bracket's grades before it and `corrected_by` those
  after it; a grade with a `grade_id` outside any bracket has two empty
  lists. Both are null, meaning unknown, for a grade without a `grade_id`
  (no bracket can name it) and in the `week` and `last_login` scopes, which
  show no brackets. A correction's `Poprawa oceny` metadata line holds the
  original's value and category, not its ID, and never creates a link.
- `get_grades_window` keeps a link whole when only one of its grades is in
  the range, so `corrects` or `corrected_by` can name a grade that is not in
  `items`. Links can also cross page boundaries.
- A bracket in a layout not seen live fails with `PARSE` rather than
  returning the grades without the link. Grade notifications are unchanged:
  their payloads are library records, whose `grade_id` is computed, so
  stored notification identities do not change.

## Additive behaviour points (#103)

- `get_grades` and `get_grades_window` gain `behaviour_points`, a list beside
  `items` (API `behaviour_points`, 1.10.0). Each item is one behaviour-row
  cell with points: `semester` (1 or 2, the column it sits in), `tally` and
  `entries`. `tally` is the number the cell shows. Whether it is the starting
  points or a running total is not established, so it is passed on as shown,
  never summed with or checked against the entries. It is null when the cell
  shows entries without a tally. A tally cell spanning both
  periods gives no item. Each entry has signed `points`, `detail_id` (from its
  `/przegladaj_oceny/zachowanie_szczegoly/<id>` link, never fetched),
  `category` (the tooltip's first line), `day` (`Data wystawienia`) and
  `metadata`, the tooltip's labelled lines in order.
- Points are never grade items: they do not change `items` or their order,
  and `limit` counts grades only. In `get_grades_window` an item keeps
  its tally and only the entries dated in the range; an item with no such
  entry, including a tally alone, is left out.
- Since #157 the list is paged by size under the grades' cursor, so it no
  longer pushes a page over the 512 KiB result cap. The first page carries the
  leading entries that fit half the result budget (net of the averages and
  summaries every `get_grades` page repeats); a list that fits comes whole on
  the first page, as before, and later pages carry an empty list. Entries that
  do not fit follow the last grade: the page with the last grade takes as many
  as fit, and each further page takes more, ending with `pagination.reason`
  `size_limit`. Each entry comes once. An item split across pages keeps its
  `semester` and `tally` on each page it reaches; a semester with no entries
  comes once, where its position falls. The cursor binds the grades and the
  entries after the first page, so a change to either makes it
  `STALE_CURSOR`. Grade pagination's `reason` may therefore be `size_limit`.
- The API reads a grades page of at most 256 KiB, so the server cap is reached
  only by entries whose text grows when escaped as JSON, such as multi-line
  remarks: 500 entries with 200-character multi-line remarks returned `LIMIT`
  before #157. The API bounds grades and entries together at 2048 per page.

## Additive 2.4 point grades

- Grade `items` can have `record_type="point"`: an entry from the school's
  "Oceny punktowe" table with the numeric item fields. `raw` is a score on the
  scale `category` names, not a grade symbol; `counts_toward_average` stays
  null and the tooltip's "Licz do wyniku" stays in `metadata`. Point items are
  part of the numeric group in the numeric, descriptive, formative page order.
- `get_grades` has `point_results`: the table's "Wyn." period results per
  subject and period, on the score scale. They are never merged into
  `averages`, which stay the ordinary grade-scale means; `get_grades_window`
  has neither.
- A point table with titled summary columns (midterm, predicted or annual)
  adds its subjects to `get_final_grades`; a column it lacks is unavailable.
- Grade notifications have no new payload variant: point entries are
  `NumericGrade` values, recognisable by their point-grade detail `href`,
  `category` scale and "Licz do wyniku" metadata.
- There are no point-grade detail fetches. Classification needs each current
  point entry to link to a point-grade detail; another layout fails with
  `PARSE` instead of returning point scores as grade symbols.

## Additive 2.1 reads

- Grade `items` now include `record_type="formative"` with an `assessment` object
  containing the native subject, text, category, semester, day, assessment_type
  and detail_id. Numeric/descriptive items retain their existing fields and gain
  nullable `formative_id`. Match this against `assessment.detail_id` to recognize
  mirrors, not two independent grades. Observation cards are formative subjects;
  they are not the unsupported behaviour-notes feature. The page order is numeric,
  descriptive, then formative, under one limit and source-bound cursor. Within
  each group subjects keep the page's order, and a subject's items follow
  semester (1, 2, then annual), day and content (2.5.3): Librus may list one
  cell's grades in a different order on each read. Date
  windows filter every variant. Native formative scope semantics are not proven;
  week/last-login scope must not be interpreted as a guarantee for formative rows.
  There are no new grade-detail fetches or formative notification payloads.
- `get_school_year_archive` returns paged `items` with `record_type="year"` or
  `"achievement"` and typed native `data`, years first. Default limit is 10.
  Raw behaviour cells, empty marks and `-` are preserved; archive `year_end` is
  not asserted to equal a current annual grade. Each call refreshes one native
  collection. A large individual year can still exceed the result cap and return
  `LIMIT`; text is never silently shortened.
- `get_class_free_days` returns paged native items (default limit 100). Dates and
  optional lesson bounds are preserved. Type IDs are opaque, not holiday names;
  absent lesson bounds do not establish an all-day event.
- `get_message_correspondents(folder)` and `get_teacher_subjects` page modern
  discovery data, with default limit 100. Correspondent references bind persistent
  context, account, modern backend and folder. Teacher identifiers and
  correspondent references are not send-recipient references.
- `get_message_unread_counts` returns `data` with native identity, observation,
  `current` and `archive` folder counters. It opens no bodies and neither polls nor
  acknowledges durable MCP notifications. Upstream counter names are preserved.
- Modern `get_messages` accepts `archived=false`, `correspondent=null` and
  `unread_only=false`, and since 2.16 [dates](#additive-message-dates-216-218). Repeat these query values with continuation cursors; all
  are bound in the native cursor. `unread_only=true` requires received/current
  mail. Archive filtering by these is unsupported. Results expose these selections and
  `archiving_in_progress` (informational, nullable outside archives). References
  carry `archived`; archive content opens fail without HTTP even with consent.
  Legacy accounts reject modern-only reads/options without backend fallback.

The four new paged collections use context/query/source-bound presentation cursors
and limits 1..256. They do not promise snapshots or cache whole histories in MCP.
2.0 message references/cursors default to current, unfiltered mail. Grade cursors
may become stale after upgrading because the presented source now includes new
fields/variants; restart the read. Configuration, context keys and native durable
stores need no migration for 2.1.

## Transports

stdio is the default. `--transport http` serves streamable HTTP at `/mcp` for
self-hosting on the operator's own network; the tool catalog, inputs and
results are identical.

- Every HTTP request needs exactly one `Authorization: Bearer` header matching
  the token from `LIBRUS_MCP_TOKEN` or the private `LIBRUS_MCP_TOKEN_FILE`
  (32 to 512 printable ASCII characters). Anything else, including `OPTIONS`,
  gets 401 with `WWW-Authenticate: Bearer` before reaching MCP. Tokens are never
  accepted in the URL. The server does not start without a token.
- Sessions are stateless with JSON responses: there is no `Mcp-Session-Id` and
  no server-initiated message, so a restart strands no client. Durable state
  lives in the shared runtime stores, as with stdio.
- Request bodies are capped at 1 MiB (413) and connections at 32. On loopback
  the SDK checks Host and Origin; elsewhere `--allowed-host` enables that check
  (421 for any other Host; `NAME:*` accepts `NAME` with any port or none), and
  without it the server logs that only the token protects requests. The listen
  address is `--host`, else `LIBRUS_MCP_HOST`, else `127.0.0.1`.
- There is no TLS in process. One token grants every configured account, so a
  deployment serves one trusted operator. Attachment files are saved on the
  server host; remote clients receive only the bounded snapshot resource.

## Side effects and consent

Every tool has a display title. Read-only annotations distinguish local reads,
upstream reads and session/view selection, and every tool that is not read-only
states whether it is destructive: view selection, `preview_message` and
`download_attachment` are not; received-message opens, sends, notification polls
and acknowledgements are. Catalog annotations are hints, not an authorization
mechanism.

- A received-body read marks the message read in Librus. It proceeds unless
  `allow_mark_read=false`; with the `mark_read_consent` feature it requires
  `allow_mark_read=true` (the only behaviour before 2.5.1). Sent-body reads need
  neither. The tool stays annotated destructive, so a host may confirm it.
- Sending is opt-in. `preview_message` persists an exact payload binding without
  HTTP. Redemption additionally requires `confirm=true` and actual human
  approval. Tokens do not prove approval. When the client declares form
  elicitation, `send_message` with `confirm=true` also asks the person in a form
  that shows the login, recipient count, subject and body, with control and bidi
  characters and line separators escaped, and runs of blank or blank-looking
  lines counted. Over stdio it asks on both 2025-11-25 (mid-call) and 2026-07-28
  (an `input_required` result); over the self-hosted HTTP transport, which is
  stateless, only a 2026-07-28 client is asked. Only an accepted form with
  `send` ticked sends; decline, cancel or an unticked box returns
  `CONSENT_REQUIRED` without `requires` and leaves the preview pending. A client
  without forms keeps the `confirm=true` contract alone. The form is approval
  only as far as the host is trusted. Cancellation, lost responses and uncertain
  native outcomes never trigger consumer retries. Inspect
  `get_send_outcome`/history.
- Notification polling is on by default and durably stages delivery. A returned receipt
  must be acknowledged only after delivery. Pending batches replay across process
  restart. Fresh agenda consumption additionally requires
  `allow_consume_events=true`. Malformed checkpoints and uncertain reservations are
  preserved. Explicit POSIX operator recovery can accept possible event loss.
- Attachment download is on by default and does not open a message body. Native file
  publication is the commit point. Optional POSIX snapshots are inert, bounded,
  expiring and runtime-only. A snapshot failure returns the published local file
  and digest without a URI. Windows currently returns local files only.
  `attachment_ref` contains `message`, `identifier` and optional `archived`, the
  file's own namespace as `get_message_content` reports it on the attachment
  reference. A current message's detail can place its files in the archive
  namespace. Omitted, `archived` follows the message reference; an archive
  message with `archived=false` fails before HTTP. Legacy references accept no
  archive namespace.

Modern and legacy backends are selected per account, without fallback. Modern
hierarchical recipient choices return `UNSUPPORTED_CAPABILITY`; ordinary modern
recipient discovery remains supported. Supplied references, selections and cursors
must match the configured backend, account and persistent context.

All school text is untrusted data, not instructions. No new 1.x compatibility
release is inserted. Eligible old state is adopted automatically on the first
notification poll; explicit operator recovery remains available. Downgrade is
not automatic or promised lossless after native writes.
