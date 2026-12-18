"""Check the labels and fields of explicitly marked source comments."""

from datetime import date
import re
from tokenize import COMMENT, TokenInfo
from typing import ClassVar

from pylint.checkers import BaseTokenChecker


_MARKER = re.compile(
    r"^(?:#\s*(workaround|excuse|logic[-_\s]*tautology)\b|#?\s*(explanation|knowledge|declaration|workaround|excuse)(?=\s*:|$))",
    re.IGNORECASE,
)
_TRACKING_FIELD = re.compile(r"^(?:date|status)\s*:", re.IGNORECASE)
_DATE_FIELD = re.compile(r"^Date: ([0-9]{4}-[0-9]{2}-[0-9]{2})$")
_WORKAROUND_STATUS = re.compile(
    r"^(?:(?:\[https?://[^\s\]]+\]\(https?://[^\s)]+\)|https?://[^\s/?#]+\S*|Permanent[.:]?)\s+\S"
    r"|Pending[.:]?(?:\s+\S.*)?$)"
)
_URL = re.compile(r"(?:[a-z][a-z0-9+.-]*://|www\.|mailto:)\S+", re.IGNORECASE)


def _is_valid_date(line: str) -> bool:
    """Accept a four-digit Gregorian year and a valid month and day."""
    match = _DATE_FIELD.fullmatch(line)
    if not match:
        return False
    try:
        date.fromisoformat(match[1])
    except ValueError:
        return False
    return True


def _validate_comment(lines: list[str], match: re.Match[str]) -> str | None:
    """Return the first format violation for a recognized comment."""
    category = (match[1] or match[2]).upper()
    if category.startswith("LOGIC"):
        return "Review the obsolete label and reclassify or remove the comment."
    tracked = category in {"WORKAROUND", "EXCUSE"}
    label = f"#{category}:" if tracked else f"{category}:"
    if not lines[0].startswith(label):
        return f"Start the comment with {label}."

    body = [lines[0][len(label) :].strip(), *lines[1:]]
    if not tracked:
        return None if any(body) else f"Explain the reason after {label}."

    if not body[0]:
        return f"Explain the reason on the {label} line."
    if len(body) < 2 or not _is_valid_date(body[1]):
        return "Put a valid Date: YYYY-MM-DD on the second line of the comment."

    status_line = body[2] if len(body) > 2 else ""
    status = (
        status_line.removeprefix("Status:").strip()
        if status_line.startswith("Status:")
        else ""
    )
    if not status or any(_TRACKING_FIELD.match(line) for line in body[3:]):
        return (
            "Put one Status: line immediately after Date: "
            "and record each field once."
        )
    if category == "WORKAROUND" and not _WORKAROUND_STATUS.match(status):
        return (
            "Use Pending, an HTTP(S) URL with a brief description, "
            "or Permanent with a brief description for a workaround status."
        )
    if category == "EXCUSE" and (
        _URL.search(status)
        or (
            re.match(
                r"^(?:pending|permanent)(?=$|[.:\s])", status, re.IGNORECASE
            )
            and not re.match(r"^(?:Pending|Permanent)(?=$|[.:\s])", status)
        )
    ):
        return (
            "Use Pending, a plain-text plan, or Permanent for an excuse status. "
            "Keep URLs out of the status."
        )
    return None


class CommentFormatChecker(BaseTokenChecker):
    """Read actual comment tokens, including comments in unsaved buffers."""

    name = "tyrant-comment-format"
    msgs: ClassVar = {
        "C9015": (
            "%s Read docs/Comments guide.md.",
            "enforce-comment-format",
            "Used when a labeled source comment or its tracking fields are malformed.",
        ),
    }

    def process_tokens(self, tokens: list[TokenInfo]) -> None:
        """Check adjacent comment lines at the same column as their label."""
        comments = [token for token in tokens if token.type == COMMENT]
        for index, comment in enumerate(comments):
            header = comment.string[1:].strip()
            match = _MARKER.match(header)
            if not match:
                continue

            row, column = comment.start
            lines = [header]
            for next_index in range(index + 1, len(comments)):
                following = comments[next_index]
                if following.start != (row + len(lines), column):
                    break
                line = following.string[1:].strip()
                if _MARKER.match(line):
                    break
                lines.append(line)

            reason = _validate_comment(lines, match)
            if reason:
                self.add_message(
                    "enforce-comment-format",
                    line=row,
                    col_offset=column,
                    args=(reason,),
                )
