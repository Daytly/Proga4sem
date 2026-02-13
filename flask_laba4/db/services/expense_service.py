from typing import List

from flask_laba4.db.models import Expense
from flask_laba4.db.repositories.expense_repository import ExpenseRepository
from flask_laba4.db.services.base_service import BaseService


class ExpenseService(BaseService[ExpenseRepository, Expense]):
    repo_cls = ExpenseRepository

    async def list(self) -> List[Expense]:
        count = await self.repo.count() + 1
        return await self.repo.list(limit=count, order_by=["id"])
