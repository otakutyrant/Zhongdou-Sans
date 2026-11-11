"""Fix docstring spacing, compact form, and configured doc-tag order."""

from .fix_doc_tag_order import main


if __name__ == "__main__":
    raise SystemExit(main(documentation=True))
