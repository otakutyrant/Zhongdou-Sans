from __future__ import annotations

import ast
from typing import ClassVar

from pylint.checkers import BaseChecker


class FileDocChecker(BaseChecker):
    name = "tyrant-file-docs"
    msgs: ClassVar = {
        "E9002": (
            "Missing a top-level module docstring. Read docs/Documentation.md.",
            "require-file-doc",
            "Used when a Python module does not begin with a docstring "
            "explaining its role.",
        ),
        "C9003": (
            "There should be at least one empty line after the module docstring. Read docs/Documentation.md.",
            "require-empty-line-after-file-doc",
            "Used when code immediately follows the module docstring, "
            "which should stay visually separated from the code.",
        ),
    }

    def visit_module(self, node) -> None:
        filename = getattr(node, "file", None)

        if not filename or not filename.endswith(".py"):
            return

        # Astroid retains stdin and editor-buffer bytes independently of disk.
        with node.stream() as stream:
            source = stream.read().decode(node.file_encoding)
        parsed = ast.parse(source, filename=filename)
        docstring_node = self._get_docstring_node(parsed)

        if docstring_node is None:
            self.add_message(
                "require-file-doc",
                node=node,
            )
            return

        if self._has_empty_line_after_docstring(source, docstring_node):
            return

        self.add_message(
            "require-empty-line-after-file-doc",
            node=node,
            line=docstring_node.end_lineno or docstring_node.lineno,
        )

    def _get_docstring_node(self, module: ast.Module) -> ast.Expr | None:
        if not module.body:
            return None

        first_statement = module.body[0]

        if (
            isinstance(first_statement, ast.Expr)
            and isinstance(first_statement.value, ast.Constant)
            and isinstance(first_statement.value.value, str)
        ):
            return first_statement

        return None

    def _has_empty_line_after_docstring(
        self,
        source: str,
        docstring_node: ast.Expr,
    ) -> bool:
        lines = source.splitlines()
        next_line_index = docstring_node.end_lineno or docstring_node.lineno

        if next_line_index >= len(lines):
            return True

        remaining_lines = lines[next_line_index:]

        if not any(line.strip() for line in remaining_lines):
            return True

        return remaining_lines[0].strip() == ""
