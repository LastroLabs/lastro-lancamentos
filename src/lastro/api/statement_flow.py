"""Integration hook for classification after statement reception (ENV-01/INT-01)."""

from fastapi import BackgroundTasks, Request


def schedule_classification(
    request: Request,
    background_tasks: BackgroundTasks,
    firm_id: str,
    client_id: str,
    statement_id: str,
) -> None:
    """Schedule classification of a received statement; INT-01 will fill this hook."""
