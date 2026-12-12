from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.currency_utils import parse_amount
from app.db import insert_expense, list_expenses
from app.exceptions import BadInput
from app.models import expense_payload
from app.notifications import format_summary
from app.routes_groups import is_text, require_group
from app.settlement_engine import settle

router = APIRouter()


def _check_participants(chosen, members):
    if chosen is None:
        return list(members)
    if not isinstance(chosen, list) or not chosen:
        raise BadInput("participants")
    if not all(person in members for person in chosen):
        raise BadInput("unknown participant")
    if len(set(chosen)) != len(chosen):
        raise BadInput("duplicate participant")
    return chosen


def _check_description(value):
    if value is None:
        return ""
    if not is_text(value):
        raise BadInput("description")
    return value.strip()


def _check_expense(payload, members):
    payer = payload.get("payer")
    if payer not in members:
        raise BadInput("unknown payer")
    amount = parse_amount(payload.get("amount"))
    description = _check_description(payload.get("description"))
    participants = _check_participants(payload.get("participants"), members)
    return payer, amount, description, participants


@router.post("/groups/{group_id}/expenses")
def post_expense(payload: dict, group: dict = Depends(require_group)):
    payer, amount, description, participants = _check_expense(payload, group["participants"])
    expense_id = insert_expense(group["id"], payer, amount, description, participants)
    return JSONResponse(
        status_code=201,
        content=expense_payload(expense_id, payer, amount, description, participants),
    )


@router.get("/groups/{group_id}/settlement")
def read_settlement(group: dict = Depends(require_group)):
    expenses = list_expenses(group["id"])
    return JSONResponse(content={"transfers": settle(expenses, group["participants"])})


@router.get("/groups/{group_id}/summary")
def read_summary(group: dict = Depends(require_group)):
    transfers = settle(list_expenses(group["id"]), group["participants"])
    return JSONResponse(content={"summary": format_summary(group["name"], transfers)})
