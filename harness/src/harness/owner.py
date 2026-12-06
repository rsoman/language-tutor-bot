"""Owner commands: the human gates only the owner may pass (AC12, AC24)."""

from harness.github import Comment


def is_owner_comment(comment: Comment, owner: str) -> bool:
    raise NotImplementedError
