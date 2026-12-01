from uuid import UUID
from pydantic import BaseModel
from sky_leap.domain.models.owner import Owner


class EducationResponse(BaseModel):
    college: str
    course: str
    stream: str


class ExperienceResponse(BaseModel):
    period: str
    summary: str


class SkillCategoryResponse(BaseModel):
    category: str
    skills: list[str]


class ProfileResponse(BaseModel):
    headline: str
    bio: str
    role: str
    company: str
    open_to: str
    education: EducationResponse
    experience: ExperienceResponse
    languages: list[str]
    skills: list[SkillCategoryResponse]


class OwnerResponse(BaseModel):
    """This class (model) represent the response for the user's (owner) profile """

    # owner_id: UUID
    first_name: str
    last_name: str
    # email: str
    profile: ProfileResponse

    @classmethod
    def from_domain(cls, owner: Owner) -> "OwnerResponse":
        """Map the domain Owner to the API shape (unwraps the Email value object)."""
        p = owner.profile
        return cls(
            # owner_id=owner.owner_id,
            first_name=owner.first_name,
            last_name=owner.last_name,
            # email=owner.email.value,
            profile=ProfileResponse(
                headline=p.headline,
                bio=p.bio,
                role=p.role,
                company=p.company,
                open_to=p.open_to,
                education=EducationResponse(
                    college=p.education.college,
                    course=p.education.course,
                    stream=p.education.stream,
                ),
                experience=ExperienceResponse(
                    period=p.experience.period,
                    summary=p.experience.summary,
                ),
                languages=list(p.languages),
                skills=[
                    SkillCategoryResponse(category=s.category, skills=list(s.skills))
                    for s in p.skills
                ],
            ),
        )
