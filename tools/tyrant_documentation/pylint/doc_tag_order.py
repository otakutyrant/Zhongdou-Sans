from __future__ import annotations

import re
from typing import TYPE_CHECKING, ClassVar

from pylint.checkers import BaseChecker

if TYPE_CHECKING:
    from astroid import nodes

TAG_LINE_PATTERN = re.compile(r"^\s*(@[A-Za-z][\w-]*)\s+-\s+\S.*$")


def reorder_tag_lines(body: str, order: tuple[str, ...]) -> str:
    """Sort configured tag blocks stably; keep unknown tag slots and prose."""
    newline = "\r\n" if "\r\n" in body else "\n"
    lines = body.split(newline)
    suffix = []
    while lines and not lines[-1].strip():
        suffix.insert(0, lines.pop())
    starts = [
        (index, match.group(1))
        for index, line in enumerate(lines)
        if (match := TAG_LINE_PATTERN.match(line))
    ]
    if not starts:
        return body
    ranks = {tag: index for index, tag in enumerate(order)}
    blocks = [
        (
            tag,
            lines[
                start : starts[index + 1][0]
                if index + 1 < len(starts)
                else len(lines)
            ],
        )
        for index, (start, tag) in enumerate(starts)
    ]
    ordered = iter(
        sorted(
            (block for block in blocks if block[0] in ranks),
            key=lambda block: ranks[block[0]],
        )
    )
    result = lines[: starts[0][0]]
    for tag, block_lines in blocks:
        result.extend(next(ordered)[1] if tag in ranks else block_lines)
    return newline.join(result + suffix)


class DocTagOrderChecker(BaseChecker):
    name = "tyrant-doc-tag-order"
    msgs: ClassVar = {
        "C9010": (
            "Docstring tags are out of order. Expected configured order: %s. Read docs/Documentation.md.",
            "enforce-doc-tag-order",
            (
                "Used when recognized docstring tags do not follow "
                "the configured order, because that order should be the "
                "single source of truth for tag sequence."
            ),
        ),
    }

    options: ClassVar = (
        (
            "tyrant-doc-tag-order",
            {
                "default": (),
                "type": "csv",
                "metavar": "<tags>",
                "help": (
                    "Comma-separated doc tag order, for example "
                    "'@remarks,@param,@returns'."
                ),
            },
        ),
    )

    def visit_module(self, node: nodes.Module) -> None:
        self._check_docstring(node)

    def visit_classdef(self, node: nodes.ClassDef) -> None:
        self._check_docstring(node)

    def visit_functiondef(self, node: nodes.FunctionDef) -> None:
        self._check_docstring(node)

    def visit_asyncfunctiondef(self, node: nodes.AsyncFunctionDef) -> None:
        self._check_docstring(node)

    def _check_docstring(
        self,
        node: (
            nodes.Module
            | nodes.ClassDef
            | nodes.FunctionDef
            | nodes.AsyncFunctionDef
        ),
    ) -> None:
        configured_order = tuple(self.linter.config.tyrant_doc_tag_order or ())

        if not configured_order:
            return

        doc_node = node.doc_node

        if doc_node is None:
            return

        order_by_tag = {
            tag: index for index, tag in enumerate(configured_order)
        }
        highest_seen_index = -1

        for line_offset, line in enumerate(doc_node.value.splitlines()):
            match = TAG_LINE_PATTERN.match(line)

            if match is None:
                continue

            tag = match.group(1)
            tag_index = order_by_tag.get(tag)

            if tag_index is None:
                continue

            if tag_index < highest_seen_index:
                self.add_message(
                    "enforce-doc-tag-order",
                    node=node,
                    line=(doc_node.lineno or node.lineno) + line_offset,
                    args=(", ".join(configured_order),),
                )
                return

            highest_seen_index = tag_index
