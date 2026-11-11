from __future__ import annotations

import ast
from typing import ClassVar

from pylint.checkers import BaseChecker

MAX_SINGLE_LINE_LENGTH = 80


class PreferSingleLineDocstringChecker(BaseChecker):
    name = "tyrant-prefer-single-line-doc"
    msgs: ClassVar = {
        "C9005": (
            "Short docstrings with a single content line should stay on one line. Read docs/Documentation.md.",
            "prefer-single-line-doc",
            "Used when a multi-line docstring contains only one short "
            "non-empty content line, which should use the better concise "
            "single-line form.",
        ),
    }

    def visit_module(self, node) -> None:
        filename = getattr(node, "file", None)

        if not filename or not filename.endswith(".py"):
            return

        # Use the exact bytes Pylint parsed, including unsaved stdin content.
        with node.stream() as stream:
            source = stream.read().decode(node.file_encoding)
        parsed = ast.parse(source, filename=filename)

        for docstring_node in self._iter_docstring_nodes(parsed):
            if not self._should_prefer_single_line(source, docstring_node):
                continue

            self.add_message(
                "prefer-single-line-doc",
                node=node,
                line=docstring_node.lineno,
            )

    def _iter_docstring_nodes(self, module: ast.Module) -> list[ast.Expr]:
        docstring_nodes: list[ast.Expr] = []

        for node in ast.walk(module):
            body = getattr(node, "body", None)

            if not isinstance(body, list) or not body:
                continue

            first_statement = body[0]

            if (
                isinstance(first_statement, ast.Expr)
                and isinstance(first_statement.value, ast.Constant)
                and isinstance(first_statement.value.value, str)
            ):
                docstring_nodes.append(first_statement)

        return docstring_nodes

    def _should_prefer_single_line(
        self,
        source: str,
        docstring_node: ast.Expr,
    ) -> bool:
        source_segment = ast.get_source_segment(source, docstring_node)

        if source_segment is None or "\n" not in source_segment:
            return False

        docstring_value = docstring_node.value.value
        non_empty_lines = [
            line.strip()
            for line in docstring_value.splitlines()
            if line.strip()
        ]

        if len(non_empty_lines) != 1:
            return False

        preferred_docstring = f'"""{non_empty_lines[0]}"""'
        return len(preferred_docstring) < MAX_SINGLE_LINE_LENGTH
