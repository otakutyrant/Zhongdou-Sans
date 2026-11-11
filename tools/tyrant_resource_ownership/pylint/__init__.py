"""Register the portable tyrant-resource-ownership checks.

@layer resource_ownership.py - Implements diagnostics independently of plugin registration.
"""

from pylint.lint import PyLinter

from .resource_ownership import ResourceOwnershipChecker


def register(linter: PyLinter) -> None:
    """Register resource expression ownership enforcement."""
    linter.register_checker(ResourceOwnershipChecker(linter))
