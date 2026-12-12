from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.db import get_group, insert_group
from app.exceptions import BadInput, GroupNotFound
from app.models import group_payload

router = APIRouter()

MAX_GROUP_ID = 2**63 - 1  # Largest integer sqlite can hold.


def require_group(group_id: str) -> dict:
    # Parsed here so that every impossible id is a 404, however long it is.
    if group_id.isascii() and group_id.isdecimal() and len(group_id) <= len(str(MAX_GROUP_ID)):
        number = int(group_id)
        group = get_group(number) if number <= MAX_GROUP_ID else None
        if group is not None:
            return group
    raise GroupNotFound("group not found")


ExistingGroup = Annotated[dict, Depends(require_group)]


def is_text(value):
    """A string that can be stored and sent back: JSON allows lone surrogates, UTF-8 does not."""
    if not isinstance(value, str):
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _is_name(value):
    return is_text(value) and bool(value.strip())


def _check_group(payload):
    name = payload.get("name")
    if not _is_name(name):
        raise BadInput("name")
    people = payload.get("participants")
    if not isinstance(people, list) or not people:
        raise BadInput("participants")
    if not all(_is_name(person) for person in people):
        raise BadInput("participant")
    if len(set(people)) != len(people):
        raise BadInput("duplicate participant")
    return name, people


@router.post("/groups")
def post_group(payload: dict):
    name, participants = _check_group(payload)
    group_id = insert_group(name, participants)
    return JSONResponse(status_code=201, content=group_payload(group_id, name, participants))


@router.get("/groups/{group_id}")
def read_group(group: ExistingGroup):
    return JSONResponse(content=group)
