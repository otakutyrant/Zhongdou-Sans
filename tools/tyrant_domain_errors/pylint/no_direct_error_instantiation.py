from __future__ import annotations

from typing import ClassVar

from pylint.checkers import BaseChecker


class NoDirectErrorInstantiationChecker(BaseChecker):
    name = "tyrant-no-direct-error-instantiation"

    msgs: ClassVar = {
        "E9001": (
            "Do not instantiate Exception directly. Define and use a domain-specific exception class instead. Read docs/Domain errors.md.",
            "no-direct-error-instantiation",
            "Used when code directly instantiates Exception instead of a "
            "better domain-specific exception type.",
        ),
    }

    def visit_call(self, node) -> None:
        callee = getattr(node, "func", None)

        if callee is None or not self._is_direct_exception_reference(callee):
            return

        inferred = None

        try:
            inferred = next(callee.infer(), None)
        except Exception:  # noqa: BLE001
            inferred = None

        qualified_name = getattr(inferred, "qname", lambda: None)()

        if inferred is not None and qualified_name != "builtins.Exception":
            return

        self.add_message(
            "no-direct-error-instantiation",
            node=callee,
        )

    def _is_direct_exception_reference(self, node) -> bool:
        if node.__class__.__name__ == "Name":
            return node.name == "Exception"

        if (
            node.__class__.__name__ == "Attribute"
            and getattr(node, "attrname", None) == "Exception"
        ):
            expr = getattr(node, "expr", None)
            return (
                expr is not None
                and expr.__class__.__name__ == "Name"
                and expr.name in {"builtins", "__builtins__"}
            )

        return False
