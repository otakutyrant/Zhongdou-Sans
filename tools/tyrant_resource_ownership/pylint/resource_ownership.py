"""Restrict configured resource expressions to their declared owner paths."""

from __future__ import annotations

import json
from pathlib import Path
from typing import ClassVar

from astroid import nodes
from pylint.checkers import BaseChecker


def expression_name(node) -> str | None:
    if isinstance(node, nodes.Name):
        return node.name
    if isinstance(node, nodes.Attribute):
        owner = expression_name(node.expr)
        return f"{owner}.{node.attrname}" if owner else None
    if isinstance(node, nodes.Subscript) and isinstance(
        node.slice, nodes.Const
    ):
        owner = expression_name(node.value)
        key = node.slice.value
        return f"{owner}.{key}" if owner and isinstance(key, str) else None
    return None


def matches_allowed_path(filename: str, pattern: str) -> bool:
    pattern = pattern.removeprefix("./")
    if pattern.endswith("/**"):
        directory = pattern[:-3].rstrip("/")
        return filename == directory or filename.startswith(directory + "/")
    if pattern.startswith("**/*"):
        return filename.endswith(pattern[4:])
    return filename == pattern


class ResourceOwnershipChecker(BaseChecker):
    """Check syntactic resource accesses, without inferring aliases or owners."""

    name = "tyrant-resource-ownership"
    msgs: ClassVar = {
        "E9012": (
            "Resource '%s' may only be accessed from its configured owner paths. '%s' is outside them. Read docs/Resource ownership.md.",
            "enforce-resource-owner-access",
            "Used when a configured resource expression occurs outside its "
            "owner paths and explicit exceptions.",
        ),
        "E9013": (
            "Invalid resource ownership configuration: %s Read docs/Resource ownership.md.",
            "invalid-resource-owner-config",
            "Used when ownership configuration cannot enforce its contract.",
        ),
    }
    options = (
        (
            "tyrant-resource-root",
            {"default": ".", "type": "string", "help": "Project root."},
        ),
        (
            "tyrant-resource-owners",
            {
                "default": "[]",
                "type": "string",
                "help": "JSON array of access and allowedPaths ownership entries.",
            },
        ),
    )

    def visit_module(self, node: nodes.Module) -> None:
        self._source_path = None
        self._resources = {}
        try:
            entries = json.loads(self.linter.config.tyrant_resource_owners)
            if not isinstance(entries, list):
                raise ValueError("owners must be a JSON array")
            for entry in entries:
                if (
                    not isinstance(entry, dict)
                    or not isinstance(entry.get("access"), str)
                    or not entry["access"]
                    or not isinstance(entry.get("allowedPaths"), list)
                    or not entry["allowedPaths"]
                    or not all(
                        isinstance(path, str) and path
                        for path in entry["allowedPaths"]
                    )
                ):
                    raise ValueError("each owner needs access and allowedPaths")
                if entry["access"] in self._resources:
                    raise ValueError("duplicate resource access expression")
                self._resources[entry["access"]] = entry["allowedPaths"]
        except (ValueError, TypeError) as error:
            self.add_message(
                "invalid-resource-owner-config", node=node, args=(str(error),)
            )
            return
        root = Path(self.linter.config.tyrant_resource_root).resolve()
        try:
            self._source_path = (
                Path(node.file).resolve().relative_to(root).as_posix()
            )
        except ValueError:
            return

    def visit_attribute(self, node: nodes.Attribute) -> None:
        self._check_access(node)

    def visit_subscript(self, node: nodes.Subscript) -> None:
        self._check_access(node)

    def _check_access(self, node) -> None:
        if self._source_path is None:
            return
        name = expression_name(node)
        paths = self._resources.get(name)
        if paths is not None and not any(
            matches_allowed_path(self._source_path, path) for path in paths
        ):
            self.add_message(
                "enforce-resource-owner-access",
                node=node,
                args=(name, self._source_path),
            )
