from dataclasses import dataclass
from datetime import date
from urllib.parse import urlsplit
from uuid import UUID

from sky_leap.domain.exceptions import InvalidEmailError, InvalidProfileError


def _clean(value: str) -> str:
    """Collapse runs of whitespace and trim the ends."""
    return " ".join(value.split())


def _require_text(value: str, field: str, max_length: int) -> str:
    cleaned = _clean(value)
    if not cleaned or len(cleaned) > max_length:
        raise InvalidProfileError(field, value)
    return cleaned


# --- Value objects --------------------------------------------------------------
# Immutable, equal by value, and valid once constructed. Lists are stored as
# tuples so a value object cannot be mutated after validation.
# frozen=True blocks normal assignment, so normalising uses object.__setattr__.


@dataclass(frozen=True)
class Email:
    """Shape check only (one '@', a dot in the domain). Real proof is a verification mail."""

    value: str

    def __post_init__(self):
        cleaned = self.value.strip().lower()
        local, at, domain = cleaned.partition("@")
        if not at or not local or "@" in domain or "." not in domain or " " in cleaned:
            raise InvalidEmailError(self.value)
        object.__setattr__(self, "value", cleaned)


@dataclass(frozen=True)
class Education:
    college: str
    course: str
    stream: str

    def __post_init__(self):
        for field in ("college", "course", "stream"):
            object.__setattr__(self, field, _require_text(getattr(self, field), field, 120))


@dataclass(frozen=True)
class Experience:
    period: str
    summary: str

    def __post_init__(self):
        object.__setattr__(self, "period", _require_text(self.period, "period", 50))
        object.__setattr__(self, "summary", _require_text(self.summary, "summary", 300))


def _require_month(value: str, field: str) -> None:
    try:
        if len(value) != 7 or value[4] != "-":
            raise ValueError
        parsed = date.fromisoformat(value + "-01")
        if parsed.isoformat()[:7] != value:
            raise ValueError
    except (TypeError, ValueError):
        raise InvalidProfileError(field, value) from None


@dataclass(frozen=True)
class ExperienceEntry:
    start_date: str
    end_date: str | None
    job_title: str
    company: str
    description: str

    def __post_init__(self):
        _require_month(self.start_date, "start_date")
        if self.end_date is not None:
            _require_month(self.end_date, "end_date")
            if self.end_date < self.start_date:
                raise InvalidProfileError("end_date", self.end_date)
        for field, limit in (("job_title", 100), ("company", 100), ("description", 2000)):
            object.__setattr__(self, field, _require_text(getattr(self, field), field, limit))


def _optional_text(value: str, field: str, max_length: int) -> str:
    """Like _require_text, but an empty value means "not set"."""
    return _require_text(value, field, max_length) if _clean(value) else ""


def _https_url(value: str | None, field: str) -> str | None:
    """None means "not set". Only https URLs: the page renders them as <a href>."""
    if value is None:
        return None
    cleaned = value.strip()
    parsed = urlsplit(cleaned)
    if parsed.scheme != "https" or not parsed.netloc or len(cleaned) > 300:
        raise InvalidProfileError(field, value)
    return cleaned


@dataclass(frozen=True)
class Links:
    linkedin: str | None = None
    github: str | None = None

    def __post_init__(self):
        for field in ("linkedin", "github"):
            object.__setattr__(self, field, _https_url(getattr(self, field), field))


@dataclass(frozen=True)
class SkillCategory:
    category: str
    skills: tuple[str, ...]

    def __post_init__(self):
        object.__setattr__(self, "category", _require_text(self.category, "category", 60))
        cleaned = [_require_text(s, "skill", 60) for s in self.skills]
        if not cleaned:
            raise InvalidProfileError("skills", self.category)
        # Case-insensitive de-duplication, keeping the first spelling and the order.
        unique: dict[str, str] = {}
        for skill in cleaned:
            unique.setdefault(skill.lower(), skill)
        object.__setattr__(self, "skills", tuple(unique.values()))


@dataclass(frozen=True)
class WritingPost:
    id: str
    title: str
    category: str
    date: str
    summary: str
    url: str

    def __post_init__(self):
        for field in ("id", "title", "category", "date", "summary"):
            object.__setattr__(self, field, _require_text(getattr(self, field), field, 2000))
        if not self.url:
            raise InvalidProfileError("url", self.url)
        object.__setattr__(self, "url", _https_url(self.url, "url"))


@dataclass(frozen=True)
class Profile:
    """Everything a visitor reads about the owner.

    Flat on purpose: the storage nesting (personal_details.*) is a persistence
    detail that the repository maps away.
    """

    headline: str
    bio: str
    role: str
    company: str
    open_to: str
    education: Education
    experience: Experience
    languages: tuple[str, ...]
    skills: tuple[SkillCategory, ...]
    experience_history: tuple[ExperienceEntry, ...] = ()
    location: str = ""
    timezone: str = ""
    focus_areas: tuple[str, ...] = ()
    links: Links = Links()
    public_email: str | None = None
    portrait_url: str | None = None
    resume_url: str | None = None
    about_secondary: str | None = None
    writing: tuple[WritingPost, ...] = ()

    def __post_init__(self):
        object.__setattr__(self, "headline", _require_text(self.headline, "headline", 500))
        object.__setattr__(self, "bio", _require_text(self.bio, "bio", 2000))
        object.__setattr__(self, "role", _require_text(self.role, "role", 100))
        object.__setattr__(self, "company", _require_text(self.company, "company", 100))
        object.__setattr__(self, "open_to", _require_text(self.open_to, "open_to", 300))
        object.__setattr__(
            self, "languages", tuple(_require_text(lang, "language", 40) for lang in self.languages)
        )
        object.__setattr__(self, "skills", tuple(self.skills))
        if self.public_email is not None:
            object.__setattr__(self, "public_email", Email(self.public_email).value)
        for field in ("portrait_url", "resume_url"):
            object.__setattr__(self, field, _https_url(getattr(self, field), field))
        if self.about_secondary is not None:
            secondary = _require_text(self.about_secondary, "about_secondary", 2000)
            object.__setattr__(self, "about_secondary", secondary)
        object.__setattr__(self, "writing", tuple(self.writing))
        object.__setattr__(self, "experience_history", tuple(self.experience_history))
        object.__setattr__(self, "location", _optional_text(self.location, "location", 120))
        object.__setattr__(self, "timezone", _optional_text(self.timezone, "timezone", 60))
        object.__setattr__(
            self,
            "focus_areas",
            tuple(_require_text(area, "focus_area", 60) for area in self.focus_areas),
        )


# --- Entity ---------------------------------------------------------------------


@dataclass(frozen=True, eq=False)
class Owner:
    """Entity and aggregate root: identified by owner_id, not by its attributes."""

    owner_id: UUID
    first_name: str
    last_name: str
    email: Email
    profile: Profile

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Owner) and other.owner_id == self.owner_id

    def __hash__(self) -> int:
        return hash(self.owner_id)
