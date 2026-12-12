"""Deliberate client errors. Anything else is a real crash and stays a 500."""


class ApiError(Exception):
    status_code = 400


class BadInput(ApiError):
    pass


class GroupNotFound(ApiError):
    status_code = 404
