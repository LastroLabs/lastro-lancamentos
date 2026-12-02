"""Public interface of the parsing module (LEI-01).

`read_ofx` is a pure function: no database, no network, no log of the content.
"""

from lastro.parsing.contracts import ParsedStatement


def read_ofx(data: bytes) -> ParsedStatement:
    """Read an OFX 1.x bank statement of any bank.

    Args:
        data: bytes of the file, as received.

    Returns:
        The statement, with every transaction in the order of the file.

    Raises:
        UnreadableStatementError: the file is not an OFX statement we can read; the
            `message` says what to do.
    """
    raise NotImplementedError
