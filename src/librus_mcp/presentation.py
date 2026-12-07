"""Bounded MCP presentation paging, never upstream traversal or snapshot storage."""

import hashlib
import json
from collections.abc import Sequence
from typing import Any, Literal, TypeVar

from librus_python_api.exceptions import ErrorKind, LibrusError
from pydantic import TypeAdapter

from librus_mcp.schemas import (
    BehaviourPointEntryItem,
    BehaviourPointsItem,
    PresentationCursor,
    SizedWindowPagination,
    WindowPagination,
)

T = TypeVar("T")

# Why: see docs/adr/0003-results-fit-the-cap-in-both-copies.md
MAX_RESULT_BYTES = 512 * 1024
# Why: identity, observation, pagination and the envelope appear in both copies.
_ENVELOPE_RESERVE = 16 * 1024
_ANY_SEQUENCE: TypeAdapter[Sequence[Any]] = TypeAdapter(Sequence[Any])


def validate_window_cursor(
    cursor: PresentationCursor | None,
    context: str,
    query: tuple[str, ...],
) -> str:
    digest = hashlib.sha256(json.dumps(query, separators=(",", ":")).encode()).hexdigest()
    if cursor is not None and (cursor.context != context or cursor.query != digest):
        raise LibrusError(ErrorKind.INVALID_INPUT)
    return digest


def window_page(
    items: Sequence[T],
    *,
    context: str,
    query: tuple[str, ...],
    cursor: PresentationCursor | None,
    limit: int,
) -> tuple[tuple[T, ...], WindowPagination]:
    source, query_digest, offset = _start(items, context, query, cursor)
    selected = tuple(items[offset : offset + limit])
    next_cursor = _next(items, context, query_digest, source, offset + len(selected))
    return selected, WindowPagination(
        next_cursor=next_cursor,
        truncated=next_cursor is not None,
        reason="item_limit" if next_cursor else None,
    )


def sized_page(
    items: Sequence[T],
    *,
    context: str,
    query: tuple[str, ...],
    cursor: PresentationCursor | None,
    limit: int,
    max_bytes: int | None = None,
) -> tuple[tuple[T, ...], SizedWindowPagination]:
    """Like `window_page`, but a page also ends before it outgrows the result cap.

    An item costs its JSON in `structuredContent` plus that JSON again as an
    escaped string in the text block. The first item of a page is always
    returned, so a long collection never blocks its later items. An item larger
    than the whole budget on its own still fails at the server's cap as LIMIT
    and its cursor stops there; `max_bytes` defaults to that cap less a reserve.
    """
    if max_bytes is None:
        max_bytes = MAX_RESULT_BYTES - _ENVELOPE_RESERVE
    # Why: one encoding per item serves both the source digest and the size budget.
    encodings = [_encode(item) for item in items]
    source = hashlib.sha256(b"[" + b",".join(encodings) + b"]").hexdigest()
    source, query_digest, offset = _start(items, context, query, cursor, source=source)
    selected: list[T] = []
    used = 0
    reason: Literal["item_limit", "size_limit"] | None = None
    for item, encoded in zip(items[offset:], encodings[offset:], strict=True):
        if len(selected) == limit:
            reason = "item_limit"
            break
        cost = _cost(encoded)
        if selected and used + cost > max_bytes:
            reason = "size_limit"
            break
        selected.append(item)
        used += cost
    next_cursor = _next(items, context, query_digest, source, offset + len(selected))
    return tuple(selected), SizedWindowPagination(
        next_cursor=next_cursor,
        truncated=next_cursor is not None,
        reason=reason if next_cursor else None,
    )


def grades_page(
    grades: Sequence[T],
    behaviour: Sequence[BehaviourPointsItem],
    *,
    repeated: Sequence[object],
    context: str,
    query: tuple[str, ...],
    cursor: PresentationCursor | None,
    limit: int,
) -> tuple[tuple[T, ...], tuple[BehaviourPointsItem, ...], SizedWindowPagination]:
    """Page grades and behaviour points by `limit` and size under one cursor.

    The first page carries the leading behaviour entries that fit half the
    result budget (leaving room for the first grade when it fits), so a short
    list comes whole with the first grades. Grades stop before exceeding the
    budget, with `size_limit`, and behaviour entries that do not fit follow the
    last grade: the cursor offset counts the grades, then those remaining
    entries, and later pages carry no others. `repeated` holds the sections
    every page carries whole, which the budget leaves room for. A semester's
    item is split by entry and keeps its tally on each page it reaches; a
    semester with no entries counts as one entry.
    """
    budget = MAX_RESULT_BYTES - _ENVELOPE_RESERVE - _cost(_ANY_SEQUENCE.dump_json(repeated))
    grade_encodings = [_encode(grade) for grade in grades]
    grade_costs = [_cost(encoded) for encoded in grade_encodings]
    origins, units = _behaviour_units(behaviour)
    unit_encodings = [_encode(unit) for unit in units]
    unit_costs = [_cost(encoded) for encoded in unit_encodings]
    head = 0
    head_bytes = 0
    if grade_costs:
        head_budget = min(budget // 2, max(0, budget - grade_costs[0]))
        while head < len(units) and head_bytes + unit_costs[head] <= head_budget:
            head_bytes += unit_costs[head]
            head += 1
    sequence: tuple[object, ...] = (*grades, *units[head:])
    source = hashlib.sha256(
        b"[" + b",".join(grade_encodings + unit_encodings[head:]) + b"]"
    ).hexdigest()
    source, query_digest, offset = _start(sequence, context, query, cursor, source=source)
    taken = list(range(head)) if cursor is None else []
    used = head_bytes if cursor is None else 0
    reason: Literal["item_limit", "size_limit"] = "item_limit"
    end = offset
    while end < len(grades):
        if end - offset == limit:
            break
        if end > offset and used + grade_costs[end] > budget:
            reason = "size_limit"
            break
        used += grade_costs[end]
        end += 1
    selected = tuple(grades[offset:end])
    while len(grades) <= end < len(sequence):
        index = head + end - len(grades)
        if end > offset and used + unit_costs[index] > budget:
            reason = "size_limit"
            break
        taken.append(index)
        used += unit_costs[index]
        end += 1
    next_cursor = _next(sequence, context, query_digest, source, end)
    return (
        selected,
        _merge_behaviour(origins, units, taken),
        SizedWindowPagination(
            next_cursor=next_cursor,
            truncated=next_cursor is not None,
            reason=reason if next_cursor else None,
        ),
    )


def _encode(item: object) -> bytes:
    return _ANY_SEQUENCE.dump_json([item])[1:-1]


def _cost(encoded: bytes) -> int:
    return len(encoded) + len(json.dumps(encoded.decode(), ensure_ascii=False).encode("utf-8"))


def _behaviour_units(
    behaviour: Sequence[BehaviourPointsItem],
) -> tuple[list[int], list[BehaviourPointsItem]]:
    origins: list[int] = []
    units: list[BehaviourPointsItem] = []
    for origin, item in enumerate(behaviour):
        split: list[tuple[BehaviourPointEntryItem, ...]] = [(entry,) for entry in item.entries]
        for entries in split or [()]:
            origins.append(origin)
            units.append(item.model_copy(update={"entries": entries}))
    return origins, units


def _merge_behaviour(
    origins: Sequence[int], units: Sequence[BehaviourPointsItem], taken: Sequence[int]
) -> tuple[BehaviourPointsItem, ...]:
    merged: list[BehaviourPointsItem] = []
    previous = None
    for index in taken:
        if merged and origins[index] == previous:
            entries = merged[-1].entries + units[index].entries
            merged[-1] = merged[-1].model_copy(update={"entries": entries})
        else:
            merged.append(units[index])
        previous = origins[index]
    return tuple(merged)


def _start(
    items: Sequence[T],
    context: str,
    query: tuple[str, ...],
    cursor: PresentationCursor | None,
    *,
    source: str | None = None,
) -> tuple[str, str, int]:
    # Why: cursors bind query and full source, not timestamps that change on every read.
    if source is None:
        adapter: TypeAdapter[Sequence[T]] = TypeAdapter(Sequence[T])
        source = hashlib.sha256(adapter.dump_json(items)).hexdigest()
    query_digest = validate_window_cursor(cursor, context, query)
    offset = 0
    if cursor is not None:
        if cursor.source != source or cursor.offset >= len(items):
            raise LibrusError(ErrorKind.STALE_CURSOR)
        offset = cursor.offset
    return source, query_digest, offset


def _next(
    items: Sequence[T], context: str, query: str, source: str, end: int
) -> PresentationCursor | None:
    if end >= len(items):
        return None
    return PresentationCursor(context=context, query=query, source=source, offset=end)
