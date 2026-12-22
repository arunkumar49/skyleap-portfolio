from pydantic import BaseModel

from sky_leap.domain.models.portfolio import (
    About,
    Contact,
    Education,
    Experience,
    Hero,
    PortfolioProfile,
    Skills,
    Social,
)


class PortfolioResponse(BaseModel):
    hero: Hero
    about: About | None
    contact: Contact | None
    education: Education | None
    experience: Experience | None
    skills: Skills | None
    social: Social | None

    @classmethod
    def from_domain(cls, portfolio: PortfolioProfile) -> "PortfolioResponse":
        return cls.model_validate(portfolio, from_attributes=True)
