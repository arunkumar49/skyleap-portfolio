from pydantic import BaseModel

from sky_leap.domain.models.portfolio import (
    Education,
    Experience,
    PortfolioProfile,
    Skills,
    Social,
)


class HeroResponse(BaseModel):
    first_name: str
    last_name: str
    headline: str
    role: str
    company: str


class AboutResponse(BaseModel):
    bio: str
    focus_areas: tuple[str, ...]
    languages: tuple[str, ...]


class ContactResponse(BaseModel):
    email: str
    location: str
    open_to: str
    timezone: str


class PortfolioResponse(BaseModel):
    hero: HeroResponse
    about: AboutResponse | None
    contact: ContactResponse | None
    education: Education | None
    experience: Experience | None
    skills: Skills | None
    social: Social | None

    @classmethod
    def from_domain(cls, portfolio: PortfolioProfile) -> "PortfolioResponse":
        return cls.model_validate(portfolio, from_attributes=True)
