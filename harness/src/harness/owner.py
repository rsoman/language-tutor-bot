"""Owner commands: the human gates only the owner may pass (AC12, AC24).

In v1 manual runs Claude posts with the owner's token, so the login alone cannot tell the owner
from Claude. Claude signs every comment with its footer; a signed comment is never the owner's.
Best effort: the guard also stops a role from posting an owner command (guard.OWNER_COMMAND).
"""

import re

from harness.github import Comment

CLAUDE_FOOTER = re.compile(r"Generated (?:by|with) \[Claude Code\]")


def is_owner_comment(comment: Comment, owner: str) -> bool:
    """Posted by the owner's login and not signed by Claude."""
    return bool(owner) and comment.author == owner and not CLAUDE_FOOTER.search(comment.body)
