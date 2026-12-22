from dataclasses import dataclass

from sky_leap.domain.models.owner import (
    Education as Qualification,
)
from sky_leap.domain.models.owner import (
    Email,
    ExperienceEntry,
    SkillCategory,
)
from sky_leap.domain.models.owner import (
    Links as Social,
)


@dataclass(frozen=True)
class Hero:
    first_name: str
    last_name: str
    headline: str
    role: str
    company: str

    def __post_init__(self):
        for field in ("first_name", "last_name", "headline", "role", "company"):
            if not getattr(self, field).strip():
                raise ValueError(f"Missing hero field: {field}")


@dataclass(frozen=True)
class About:
    bio: str
    focus_areas: tuple[str, ...]
    languages: tuple[str, ...]


@dataclass(frozen=True)
class Contact:
    email: str
    location: str
    open_to: str
    timezone: str

    def __post_init__(self):
        object.__setattr__(self, "email", Email(self.email).value)


@dataclass(frozen=True)
class Education:
    qualifications: tuple[Qualification, ...]


@dataclass(frozen=True)
class Experience:
    period: str
    summary: str
    experience_history: tuple[ExperienceEntry, ...]


@dataclass(frozen=True)
class Skills:
    categories: tuple[SkillCategory, ...]


@dataclass(frozen=True)
class PortfolioProfile:
    hero: Hero
    about: About | None = None
    contact: Contact | None = None
    education: Education | None = None
    experience: Experience | None = None
    skills: Skills | None = None
    social: Social | None = None
