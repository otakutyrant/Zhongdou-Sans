"""Register the portable tyrant-domain-errors checks.

@layer no_direct_error_instantiation.py - Implements diagnostics independently of plugin registration.
"""

from pylint.lint import PyLinter
from .no_direct_error_instantiation import NoDirectErrorInstantiationChecker


def register(linter: PyLinter) -> None:
    linter.register_checker(NoDirectErrorInstantiationChecker(linter))
