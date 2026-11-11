"""Register the portable tyrant-documentation checks.

@layer doc_tag_order.py, file_docs.py, line_comments.py, prefer_single_line_docstring.py, public_api_docstrings.py - Implements independent syntax checks and formatting primitives.
@layer fix_doc_tag_order.py - Owns filesystem-backed documentation rewrites.
@layer fix_documentation.py - Exposes the complete documentation fixer command.
"""

from pylint.lint import PyLinter
from .file_docs import FileDocChecker
from .public_api_docstrings import PublicApiDocstringChecker
from .prefer_single_line_docstring import PreferSingleLineDocstringChecker
from .doc_tag_order import DocTagOrderChecker
from .line_comments import LineCommentsChecker


def register(linter: PyLinter) -> None:
    linter.register_checker(FileDocChecker(linter))
    linter.register_checker(PublicApiDocstringChecker(linter))
    linter.register_checker(PreferSingleLineDocstringChecker(linter))
    linter.register_checker(DocTagOrderChecker(linter))
    linter.register_checker(LineCommentsChecker(linter))
