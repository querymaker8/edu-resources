from dataclasses import dataclass, field
from urllib.parse import urlparse


def _clean(names):
    """Strip names, dropping blanks and case-insensitive duplicates."""
    seen = {}
    for name in names:
        if not isinstance(name, str):
            raise ValueError("topics and authors must be strings")
        name = " ".join(name.split())
        if name:
            seen.setdefault(name.lower(), name)
    return list(seen.values())


@dataclass
class Resource:
    title: str
    url: str
    resource_type: str
    license: str
    topics: list = field(default_factory=list)
    authors: list = field(default_factory=list)
    has_solutions: bool = False
    description: str = ""
    id: int | None = None

    def __post_init__(self):
        for name in ("title", "url", "resource_type", "license", "description"):
            value = getattr(self, name)
            if not isinstance(value, str):
                raise ValueError(f"{name} must be a string")
            setattr(self, name, value.strip())
        for name in ("title", "resource_type", "license"):
            if not getattr(self, name):
                raise ValueError(f"{name} is required")
        parsed = urlparse(self.url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError(f"not a valid http(s) URL: {self.url!r}")
        if not isinstance(self.has_solutions, bool):
            raise ValueError("has_solutions must be true or false")
        for name in ("topics", "authors"):
            if not isinstance(getattr(self, name), list):
                raise ValueError(f"{name} must be a list")
            setattr(self, name, _clean(getattr(self, name)))
