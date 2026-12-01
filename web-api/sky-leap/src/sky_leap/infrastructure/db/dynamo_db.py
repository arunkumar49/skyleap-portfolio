from uuid import UUID
from boto3.resources.base import ServiceResource
from sky_leap.domain.interfaces.infrastructure.owner_repository_interface import OwnerRepositoryInterface
from sky_leap.domain.models.owner import Owner

class DynamoDb(OwnerRepositoryInterface):
    
    def __init__(self, resource: ServiceResource) -> None:
        self.db = resource
    
    async def get_by_id(self, owner_id: UUID) -> Owner | None:
        return None
    
    async def get_by_email(self, email: str) -> Owner | None:
        return await super().get_by_email(email)