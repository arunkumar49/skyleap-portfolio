from uuid import UUID

from pydantic import BaseModel, Field

from sky_leap.domain.models.owner import (
    Education,
    Email,
    Experience,
    ExperienceEntry,
    Links,
    Owner,
    Profile,
    SkillCategory,
    WritingPost,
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


class LinksResponse(BaseModel):
    linkedin: str | None = None
    github: str | None = None


def sorted_experience_history(entries: tuple[ExperienceEntry, ...]) -> list[ExperienceEntry]:
    return sorted(entries, key=lambda entry: (entry.end_date is None, entry.start_date), reverse=True)


class WritingPostResponse(BaseModel):
    id: str
    title: str
    category: str
    date: str
    summary: str
    url: str


class ProfileResponse(BaseModel):
    public_email: str | None = None
    portrait_url: str | None = None
    resume_url: str | None = None
    about_secondary: str | None = None
    writing: list[WritingPostResponse] = Field(default_factory=list)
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
    location: str = ""
    timezone: str = ""
    focus_areas: list[str] = Field(default_factory=list)
    links: LinksResponse = Field(default_factory=LinksResponse)


OPTIONAL_PROFILE_FIELDS = frozenset(
    {
        "experience_history", "location", "timezone", "focus_areas", "links",
        "public_email", "portrait_url", "resume_url", "about_secondary", "writing",
    }
)


def omitted_profile_fields(profile: ProfileResponse) -> frozenset[str]:
    """Optional profile fields left out of the request body.

    An update keeps their stored values instead of resetting them to defaults.
    """
    return OPTIONAL_PROFILE_FIELDS - profile.model_fields_set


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
                public_email=profile.public_email,
                portrait_url=profile.portrait_url,
                resume_url=profile.resume_url,
                about_secondary=profile.about_secondary,
                writing=tuple(WritingPost(**post.model_dump()) for post in profile.writing),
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
                location=profile.location,
                timezone=profile.timezone,
                focus_areas=tuple(profile.focus_areas),
                links=Links(linkedin=profile.links.linkedin, github=profile.links.github),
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
                public_email=p.public_email,
                portrait_url=p.portrait_url,
                resume_url=p.resume_url,
                about_secondary=p.about_secondary,
                writing=[
                    WritingPostResponse.model_validate(post, from_attributes=True)
                    for post in p.writing
                ],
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
                location=p.location,
                timezone=p.timezone,
                focus_areas=list(p.focus_areas),
                links=LinksResponse(linkedin=p.links.linkedin, github=p.links.github),
            ),
        )
