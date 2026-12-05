"""Public interface of the parsing module (LEI-01).

`read_ofx` is a pure function: no database, no network, no log of the content.
"""

from lastro.parsing import ofx
from lastro.parsing.contracts import ParsedStatement


def read_ofx(data: bytes) -> ParsedStatement:
    """Read an OFX 1.x bank statement of any bank, without a per-bank layout (RF-LEI-02).

    The format comes from the content, never from the file name (RF-LEI-01). Rules and
    messages are in `docs/modulos/parsing.md`.

    Args:
        data: bytes of the file, as received.

    Returns:
        The statement, with every transaction in the order of the file.

    Raises:
        UnreadableStatementError: the file is not an OFX statement we can read; the
            `message` says what to do.
    """
    return ofx.read(data)
