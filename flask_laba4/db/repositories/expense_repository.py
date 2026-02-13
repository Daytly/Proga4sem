from flask_laba4.db.models import Expense
from flask_laba4.db.repositories.base_repository import BaseRepository


class ExpenseRepository(BaseRepository[Expense]):
    model = Expense
