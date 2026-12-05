
from abc import ABC, abstractmethod
from datetime import datetime


ALLOWED_STATUSES = {
    "open",
    "in_progress",
    "resolved",
    "closed"
}

ALLOWED_PRIORITIES = {
    "low",
    "medium",
    "high",
    "critical"
}


# Base class
class BaseEntity(ABC):

    @abstractmethod
    def validate(self):
        """Validate entity attributes."""
        pass

    def to_dict(self):
        """Convert object attributes into a dictionary."""
        return {
            key: value
            for key, value in self.__dict__.items()
        }


# Reporter entity
class Reporter(BaseEntity):

    def __init__(self, id, name, email, team):
        self.id = id
        self.name = name
        self.email = email
        self.team = team

    def validate(self):

        if not isinstance(self.id, int) or self.id <= 0:
            raise ValueError("ID must be a positive integer")

        if not self.name or not str(self.name).strip():
            raise ValueError("Name cannot be empty")

        if not self.email or "@" not in str(self.email):
            raise ValueError("Invalid email")

        if not self.team or not str(self.team).strip():
            raise ValueError("Team cannot be empty")


# Issue entity
class Issue(BaseEntity):

    def __init__(
        self,
        id,
        title,
        description,
        status,
        priority,
        reporter_id,
        created_at=None
    ):
        self.id = id
        self.title = title
        self.description = description
        self.status = status
        self.priority = priority
        self.reporter_id = reporter_id
        self.created_at = (
            created_at if created_at is not None
            else datetime.now()
        )

    def validate(self):

        if not isinstance(self.id, int) or self.id <= 0:
            raise ValueError("ID must be a positive integer")

        if not self.title or not str(self.title).strip():
            raise ValueError("Title cannot be empty")

        if not self.description or not str(self.description).strip():
            raise ValueError("Description cannot be empty")

        if self.status not in ALLOWED_STATUSES:
            raise ValueError(
                f"Invalid status. Must be one of: "
                f"{', '.join(sorted(ALLOWED_STATUSES))}"
            )

        if self.priority not in ALLOWED_PRIORITIES:
            raise ValueError(
                f"Invalid priority. Must be one of: "
                f"{', '.join(sorted(ALLOWED_PRIORITIES))}"
            )

        if not isinstance(self.reporter_id, int) or self.reporter_id <= 0:
            raise ValueError("reporter_id must be a positive integer")

    def describe(self):
        return f"{self.title} [{self.priority}]"


# Inherited specialized issue
class CriticalIssue(Issue):

    def describe(self):
        return (
            f"[URGENT] {self.title} — "
            f"needs immediate attention"
        )


class LowPriorityIssue(Issue):

    def describe(self):
        return (
            f"{self.title} — "
            f"low priority, handle when free"
        )
