"""Register the portable Comments guide checks.

@layer comment_format.py - Checks labeled source comments.
"""

from pylint.lint import PyLinter

from .comment_format import CommentFormatChecker


def register(linter: PyLinter) -> None:
    """Load the comment format checker in the consumer's linter."""
    linter.register_checker(CommentFormatChecker(linter))
