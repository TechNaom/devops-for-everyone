"""A tiny, deliberately trivial module.

The point of this file isn't the logic - it's that a real CI job runs
against it before any change can reach the protected main branch. The
module is intentionally small enough to read in ten seconds, so nothing
about the *code* distracts from the actual lesson: the status check that
gates merges into main has to be real, not decorative.
"""


def greet(name: str) -> str:
    """Return a friendly greeting, or raise if name is blank.

    Args:
        name: the name to greet. Must be a non-empty, non-whitespace string.

    Returns:
        A greeting string.

    Raises:
        ValueError: if name is empty or only whitespace.
    """
    if not name or not name.strip():
        raise ValueError("name must not be empty")
    return f"Hello, {name}! This repo is trunk-based and protected."
