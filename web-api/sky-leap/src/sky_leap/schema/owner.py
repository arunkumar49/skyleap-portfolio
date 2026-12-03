from uuid import UUID

from pydantic import BaseModel, Field

from sky_leap.domain.models.owner import (
    Education,
    Email,
    Experience,
    ExperienceEntry,
    Owner,
    Profile,
    SkillCategory,
)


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


class ExperienceEntryResponse(BaseModel):
    start_date: str
    end_date: str | None = None
    job_title: str
    company: str
    description: str


def sorted_experience_history(entries: tuple[ExperienceEntry, ...]) -> list[ExperienceEntry]:
    return sorted(entries, key=lambda entry: (entry.end_date is None, entry.start_date), reverse=True)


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
    experience_history: list[ExperienceEntryResponse] = Field(default_factory=list)


class OwnerUpdateRequest(BaseModel):
    first_name: str
    last_name: str
    email: str
    profile: ProfileResponse

    def to_domain(self, owner_id: UUID) -> Owner:
        profile = self.profile
        return Owner(
            owner_id=owner_id,
            first_name=self.first_name,
            last_name=self.last_name,
            email=Email(self.email),
            profile=Profile(
                headline=profile.headline,
                bio=profile.bio,
                role=profile.role,
                company=profile.company,
                open_to=profile.open_to,
                education=Education(
                    college=profile.education.college,
                    course=profile.education.course,
                    stream=profile.education.stream,
                ),
                experience=Experience(
                    period=profile.experience.period,
                    summary=profile.experience.summary,
                ),
                languages=tuple(profile.languages),
                experience_history=tuple(
                    ExperienceEntry(**entry.model_dump()) for entry in profile.experience_history
                ),
                skills=tuple(
                    SkillCategory(category=skill.category, skills=tuple(skill.skills))
                    for skill in profile.skills
                ),
            ),
        )


class OwnerInsertRequest(OwnerUpdateRequest):
    owner_id: UUID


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
                experience_history=[
                    ExperienceEntryResponse(
                        start_date=entry.start_date,
                        end_date=entry.end_date,
                        job_title=entry.job_title,
                        company=entry.company,
                        description=entry.description,
                    )
                    for entry in sorted_experience_history(p.experience_history)
                ],
                skills=[
                    SkillCategoryResponse(category=s.category, skills=list(s.skills))
                    for s in p.skills
                ],
            ),
        )
