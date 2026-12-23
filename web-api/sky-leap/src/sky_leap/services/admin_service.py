from uuid import UUID

from sky_leap.domain.exceptions import (
    InvalidEmailError,
    InvalidProfileError,
    PortfolioNotFoundError,
)
from sky_leap.domain.interfaces.infrastructure.admin_repository_interface import (
    AdminRepositoryInterface,
)
from sky_leap.domain.models.portfolio import PortfolioSection, Section
from sky_leap.schema.admin import validate_section


class AdminService:
    def __init__(self, repo: AdminRepositoryInterface, user_id: UUID):
        self.repo = repo
        self.user_id = user_id

    def get_section(self, section: Section) -> tuple[PortfolioSection, int]:
        data = self.repo.get_section(self.user_id, section)
        if data is None:
            raise PortfolioNotFoundError()
        return data

    def save_section(
        self, section: Section, payload: dict, expected_version: int | None
    ) -> tuple[PortfolioSection, int]:
        try:
            data = validate_section(section, payload)
        except (InvalidEmailError, InvalidProfileError) as exc:
            raise ValueError("Invalid section data") from exc
        version = self.repo.save_section(self.user_id, section, data, expected_version)
        return data, version
