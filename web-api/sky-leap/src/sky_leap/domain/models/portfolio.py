from dataclasses import dataclass
from enum import StrEnum
from typing import Literal
from urllib.parse import urlsplit

from sky_leap.domain.models.owner import (
    Education as Qualification,
)
from sky_leap.domain.models.owner import (
    Email,
    ExperienceEntry,
    SkillCategory,
    WritingPost,
    _https_url,
    _require_text,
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
    portrait_url: str | None = None
    resume_url: str | None = None

    def __post_init__(self):
        for field in ("first_name", "last_name", "headline", "role", "company"):
            if not getattr(self, field).strip():
                raise ValueError(f"Missing hero field: {field}")
        for field in ("portrait_url", "resume_url"):
            object.__setattr__(self, field, _https_url(getattr(self, field), field))


@dataclass(frozen=True)
class About:
    bio: str
    focus_areas: tuple[str, ...]
    languages: tuple[str, ...]
    secondary: str = ""


@dataclass(frozen=True)
class Contact:
    email: str
    location: str
    open_to: str
    timezone: str
    topics: tuple[str, ...] = ()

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
class ProjectFlow:
    top: tuple[str, ...]
    middle: tuple[str, ...]
    bottom: tuple[str, ...]

    def __post_init__(self):
        for row in (self.top, self.middle, self.bottom):
            if not row or any(not label.strip() for label in row):
                raise ValueError("Missing project diagram label")


@dataclass(frozen=True)
class Project:
    id: str
    title: str
    category: str
    summary: str
    tags: tuple[str, ...]
    visual: Literal["flow", "grid", "layers"]
    flow: ProjectFlow | None = None
    case_study_url: str | None = None

    def __post_init__(self):
        fields = (self.id, self.title, self.category, self.summary, *self.tags)
        if any(not text.strip() for text in fields):
            raise ValueError("Missing project text")
        if self.visual == "flow" and self.flow is None:
            raise ValueError("Missing project diagram")
        if self.case_study_url is not None:
            url = urlsplit(self.case_study_url)
            if url.scheme != "https" or not url.hostname:
                raise ValueError("Invalid case study URL")


@dataclass(frozen=True)
class Projects:
    projects: tuple[Project, ...]


@dataclass(frozen=True)
class ResearchEntry:
    id: str
    title: str
    body: str
    focus: tuple[str, ...]

    def __post_init__(self):
        for field, limit in (("id", 200), ("title", 200), ("body", 4000)):
            object.__setattr__(self, field, _require_text(getattr(self, field), field, limit))


@dataclass(frozen=True)
class Research:
    research: tuple[ResearchEntry, ...]


@dataclass(frozen=True)
class Writing:
    writing: tuple[WritingPost, ...]


class Section(StrEnum):
    HERO = "hero"
    ABOUT = "about"
    CONTACT = "contact"
    EDUCATION = "education"
    EXPERIENCE = "experience"
    SKILLS = "skills"
    SOCIAL = "social"
    PROJECTS = "projects"
    RESEARCH = "research"
    WRITING = "writing"


type PortfolioSection = Hero | About | Contact | Education | Experience | Skills | Social | Projects | Research | Writing


@dataclass(frozen=True)
class PortfolioProfile:
    hero: Hero
    about: About | None = None
    contact: Contact | None = None
    education: Education | None = None
    experience: Experience | None = None
    skills: Skills | None = None
    social: Social | None = None
