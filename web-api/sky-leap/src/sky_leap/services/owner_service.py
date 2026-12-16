from uuid import UUID
from sky_leap.domain.exceptions import OwnerNotFoundError
from sky_leap.domain.interfaces.infrastructure.owner_repository_interface import OwnerRepositoryInterface
from sky_leap.domain.models.owner import Owner


class OwnerService():
    
    def __init__(self, repo: OwnerRepositoryInterface):
        self.repo = repo
        
    
    async def get_owner_details(self, owner_id: UUID) -> Owner:
        """
        Fetch owner details
        """
        try:
            
            owner = await self.repo.get_by_id(owner_id)
            
            if owner is None:
                raise OwnerNotFoundError(owner_id)
            
        except Exception as e:
            raise e
        
        return owner

    async def insert(self, owner: Owner) -> Owner:
        await self.repo.insert(owner)
        return owner

    async def update_by_id(
        self, owner: Owner, *, omitted_fields: frozenset[str] = frozenset()
    ) -> Owner:
        await self.repo.update_by_id(owner, omitted_fields=omitted_fields)
        return await self.get_owner_details(owner.owner_id)
