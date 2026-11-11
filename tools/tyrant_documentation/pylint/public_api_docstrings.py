from __future__ import annotations

from typing import ClassVar

from astroid import nodes
from pylint.checkers import BaseChecker


class PublicApiDocstringChecker(BaseChecker):
    name = "tyrant-public-api-docstrings"
    msgs: ClassVar = {
        "C9009": (
            "Public API declaration %s must have a docstring. Read docs/Documentation.md.",
            "require-doc-for-public-api",
            "Used when a public class, function, or method has no docstring, "
            "so public API is not self-describing.",
        ),
    }

    def visit_classdef(self, node: nodes.ClassDef) -> None:
        if not self._should_check_class(node):
            return

        if node.doc_node is not None:
            return

        self.add_message(
            "require-doc-for-public-api",
            node=node,
            args=(node.name,),
        )

    def visit_functiondef(self, node: nodes.FunctionDef) -> None:
        self._check_function_like(node)

    def visit_asyncfunctiondef(self, node: nodes.AsyncFunctionDef) -> None:
        self._check_function_like(node)

    def _check_function_like(
        self,
        node: nodes.FunctionDef | nodes.AsyncFunctionDef,
    ) -> None:
        if not self._should_check_function(node):
            return

        if node.doc_node is not None:
            return

        self.add_message(
            "require-doc-for-public-api",
            node=node,
            args=(node.name,),
        )

    def _should_check_class(self, node: nodes.ClassDef) -> bool:
        return isinstance(node.parent, nodes.Module) and self._is_public_name(
            node.name
        )

    def _should_check_function(
        self,
        node: nodes.FunctionDef | nodes.AsyncFunctionDef,
    ) -> bool:
        if not self._is_public_name(node.name):
            return False

        parent = node.parent

        if isinstance(parent, nodes.Module):
            return True

        if isinstance(parent, nodes.ClassDef):
            return self._is_public_name(parent.name)

        return False

    def _is_public_name(self, name: str) -> bool:
        return not name.startswith("_")
