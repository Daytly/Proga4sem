import asyncio
import sys

from flask import Flask, flash, redirect, url_for, render_template, request

from flask_laba4.core.app_config import config
from flask_laba4.db.database import AsyncSessionContext, init_db
from flask_laba4.db.services.expense_service import ExpenseService
from flask_laba4.utils import validate_expense_form

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
app = Flask(__name__)
app.config["SECRET_KEY"] = "dev"


@app.route("/", methods=["GET", "POST"])
async def index():
    if request.method == "POST":
        device = request.form.get("device", "").strip()
        price_str = request.form.get("price", "").strip()

        errors = validate_expense_form(device, price_str)
        if errors:
            for e in errors:
                flash(e, "error")
        else:
            price = float(price_str.replace(",", "."))
            async with AsyncSessionContext() as session:
                expense_srv = ExpenseService(session)
                expense = await expense_srv.create({"device": device, "price": price})
            flash("Запись добавлена.", "success")
            return redirect(url_for("index"))

    async with AsyncSessionContext() as session:
        expense_srv = ExpenseService(session)
        expenses = await expense_srv.list()
    total = sum(e.price for e in expenses)

    return render_template("index.html", expenses=expenses, total=total)


@app.route("/edit/<int:expense_id>", methods=["GET", "POST"])
async def edit(expense_id):
    async with AsyncSessionContext() as session:
        expense_srv = ExpenseService(session)
        try:
            expense = await expense_srv.get(expense_id)
        except ValueError:
            flash("Запись не найдена.", "error")
            return redirect(url_for("index"))

    if request.method == "POST":
        device = request.form.get("device", "").strip()
        price_str = request.form.get("price", "").strip()

        errors = validate_expense_form(device, price_str)
        if errors:
            for e in errors:
                flash(e, "error")
        else:
            async with AsyncSessionContext() as session:
                expense_srv = ExpenseService(session)
                await expense_srv.update(expense.id, {
                    "device": device,
                    "price": float(price_str.replace(",", "."))
                })
            flash("Запись изменена.", "success")
            return redirect(url_for("index"))

    return render_template("edit.html", expense=expense)


@app.route("/delete/<int:expense_id>", methods=["POST"])
async def delete(expense_id):
    async with AsyncSessionContext() as session:
        expense_srv = ExpenseService(session)
        try:
            await expense_srv.delete(expense_id)
        except ValueError:
            flash("Запись не найдена.", "error")
            return redirect(url_for("index"))
    flash("Запись удалена.", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    import asyncio

    asyncio.run(init_db(config.settings.DATABASE_URL))
    app.run(debug=config.settings.DEBUG, threaded=True)
