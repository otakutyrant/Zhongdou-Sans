"""Fix Python doc-tag order explicitly, without modifying files during lint."""

from __future__ import annotations

import argparse
import ast
import io
from pathlib import Path
import re
import tokenize
import tomllib

from .doc_tag_order import reorder_tag_lines
from .prefer_single_line_docstring import MAX_SINGLE_LINE_LENGTH

LITERAL = re.compile(r"(?is)^([ru]*)(\"\"\"|''')(.*)\2$")


def fix_source(
    source: str,
    order: tuple[str, ...],
    *,
    compact: bool = False,
    spacing: bool = False,
) -> tuple[str, int]:
    """Reorder literal docstrings, preserving source outside their tokens.

    Escaped or concatenated literals are left for manual repair: sorting their
    source lines need not sort the runtime docstring lines checked by Pylint.
    """
    tree = ast.parse(source)
    # AST/token positions count physical newlines, not Unicode separators
    # occurring inside string data.
    lines = source.split("\n")
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line) + 1)

    def position(lineno: int, byte_column: int) -> tuple[int, int]:
        prefix = lines[lineno - 1].encode("utf8")[:byte_column].decode("utf8")
        return lineno, len(prefix)

    literals = {
        token.start: token
        for token in tokenize.generate_tokens(io.StringIO(source).readline)
        if token.type == tokenize.STRING
    }
    edits = []
    skipped = 0
    for node in ast.walk(tree):
        if not isinstance(
            node,
            (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef),
        ) or not ast.get_docstring(node, clean=False):
            continue
        value = node.body[0].value
        body = value.value
        content = [line.strip() for line in body.splitlines() if line.strip()]
        needs_compact = (
            compact
            and value.lineno != value.end_lineno
            and len(content) == 1
            and len(f'"""{content[0]}"""') < MAX_SINGLE_LINE_LENGTH
        )
        if reorder_tag_lines(body, order) == body and not needs_compact:
            continue
        token = literals.get(position(value.lineno, value.col_offset))
        if token is None or token.end != position(
            value.end_lineno, value.end_col_offset
        ):
            skipped += 1
            continue
        match = LITERAL.fullmatch(token.string)
        if match is None or "\\" in match[3]:
            skipped += 1
            continue
        replacement_body = (
            content[0] if needs_compact else reorder_tag_lines(match[3], order)
        )
        replacement = match[1] + match[2] + replacement_body + match[2]
        start = offsets[token.start[0] - 1] + token.start[1]
        end = offsets[token.end[0] - 1] + token.end[1]
        edits.append((start, end, replacement))
    for start, end, replacement in sorted(edits, reverse=True):
        source = source[:start] + replacement + source[end:]
    tree = ast.parse(source)
    if spacing and ast.get_docstring(tree, clean=False) is not None:
        doc = tree.body[0]
        updated_lines = source.split("\n")
        updated_lines = [
            line + "\n" for line in updated_lines[:-1]
        ] + updated_lines[-1:]
        # Inserting a newline after a complete source line preserves trailing
        # comments. A semicolon sharing that line needs a separate manual edit.
        tail = (
            updated_lines[doc.end_lineno - 1]
            .encode("utf8")[doc.end_col_offset :]
            .decode("utf8")
            .strip()
        )
        if tail and not tail.startswith("#"):
            skipped += 1
        elif (
            doc.end_lineno < len(updated_lines)
            and updated_lines[doc.end_lineno].strip()
            and any(line.strip() for line in updated_lines[doc.end_lineno :])
        ):
            newline = "\r\n" if "\r\n" in source else "\n"
            updated_lines.insert(doc.end_lineno, newline)
            source = "".join(updated_lines)
    ast.parse(source)
    return source, skipped


def main(*, documentation: bool = False) -> int:
    """Read the consumer's TOML order; preview by default and write explicitly."""
    parser = argparse.ArgumentParser(
        description=(
            "Fix Python docstring spacing, compact form, and configured tag order."
            if documentation
            else __doc__
        )
    )
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--config", type=Path, default=Path("pyproject.toml"))
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    try:
        config = tomllib.loads(args.config.read_text(encoding="utf8"))
        configured = (
            config.get("tool", {})
            .get("pylint", {})
            .get("tyrant-doc-tag-order", {})
            .get("tyrant-doc-tag-order", [])
        )
        if isinstance(configured, str):
            configured = [tag.strip() for tag in configured.split(",")]
        if (
            not isinstance(configured, list)
            or (not configured and not documentation)
            or not all(
                isinstance(tag, str) and tag.startswith("@")
                for tag in configured
            )
            or len(set(configured)) != len(configured)
        ):
            raise ValueError(
                "Configure a nonempty, unique tyrant-doc-tag-order list"
            )
        status = 0
        for path in dict.fromkeys(args.files):
            original = path.read_bytes()
            encoding, _ = tokenize.detect_encoding(
                io.BytesIO(original).readline
            )
            source = original.decode(encoding)
            fixed, skipped = fix_source(
                source,
                tuple(configured),
                compact=documentation,
                spacing=documentation,
            )
            if fixed != source:
                if args.write:
                    if path.read_bytes() != original:
                        raise ValueError(f"File changed during fixing: {path}")
                    path.write_bytes(fixed.encode(encoding))
                    print(f"Fixed {path}")
                else:
                    print(f"Would fix {path}; use --write to apply")
                    status = 1
            if skipped:
                print(f"{path}: {skipped} docstring(s) need manual repair")
                status = 1
        return status
    except (OSError, ValueError, SyntaxError, tokenize.TokenError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
