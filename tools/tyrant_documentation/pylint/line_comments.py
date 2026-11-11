"""Reject standalone strings used as comments, preserving actual docstrings."""

from typing import ClassVar

from astroid import nodes
from pylint.checkers import BaseChecker


class LineCommentsChecker(BaseChecker):
    """Require # syntax for ordinary comments rather than unused strings."""

    name = "tyrant-line-comments"
    msgs: ClassVar = {
        "C9014": (
            "Use # line comments for ordinary comments, prefixing every content line. Reserve docstrings for documentation. Read docs/Documentation.md.",
            "require-line-comments",
            "Used when a standalone string is used as an ordinary comment "
            "instead of a module, class, or function docstring.",
        ),
    }

    def visit_expr(self, node: nodes.Expr) -> None:
        if not isinstance(node.value, nodes.Const) or not isinstance(
            node.value.value, str
        ):
            return
        # Astroid stores actual docstrings in their owner's doc_node rather
        # than its statement body, so every remaining string expression is
        # outside a docstring position. Assigned and returned strings are data.
        self.add_message("require-line-comments", node=node)
