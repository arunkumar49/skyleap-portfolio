from datetime import date

from pydantic import TypeAdapter

from sky_leap.domain.models.portfolio import (
    About,
    Contact,
    Education,
    Experience,
    Hero,
    PortfolioSection,
    Projects,
    Research,
    Section,
    Skills,
    Social,
    Writing,
)

SECTION_ADAPTERS = {
    Section.HERO: TypeAdapter(Hero),
    Section.ABOUT: TypeAdapter(About),
    Section.CONTACT: TypeAdapter(Contact),
    Section.EDUCATION: TypeAdapter(Education),
    Section.EXPERIENCE: TypeAdapter(Experience),
    Section.SKILLS: TypeAdapter(Skills),
    Section.SOCIAL: TypeAdapter(Social),
    Section.PROJECTS: TypeAdapter(Projects),
    Section.RESEARCH: TypeAdapter(Research),
    Section.WRITING: TypeAdapter(Writing),
}


def validate_section(section: Section, payload: dict) -> PortfolioSection:
    data = SECTION_ADAPTERS[section].validate_python(payload, extra="forbid")
    if isinstance(data, Projects) and len(
        {project.id for project in data.projects}
    ) != len(data.projects):
        raise ValueError("Duplicate project IDs")
    if isinstance(data, Writing):
        for post in data.writing:
            if date.fromisoformat(post.date).isoformat() != post.date:
                raise ValueError("Invalid publication date")
    return data
