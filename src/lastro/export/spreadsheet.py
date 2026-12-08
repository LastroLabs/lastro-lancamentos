"""Layout-driven Domínio export file generator (EXP-01, EXP-02, I-11, DECISIONS §19).

The file type (`csv` by default, layout 214 of the Domínio importer; `xlsx` kept from
EXP-01), separators, encoding, header row, upper case, column order, account-code rule
and pending prefix come exclusively from `layouts/dominio.yaml` (or an explicit
`layout_path`). Money is always converted from integer centavos via `Decimal`, never
`float` (rule 8).
"""

import csv
import io
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import openpyxl
import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_LAYOUT_PATH = REPO_ROOT / "layouts" / "dominio.yaml"
_CENTS_DIVISOR = Decimal(100)
_TWO_DECIMALS = Decimal("0.01")


@dataclass(frozen=True, slots=True)
class SpreadsheetLayout:
    """Parsed layout specification read from `layouts/dominio.yaml`."""

    sheet_name: str
    account_code_rule: str
    pending_prefix: str
    columns: tuple[dict[str, Any], ...]
    file_type: str = "xlsx"
    delimiter: str = ";"
    decimal_separator: str = "."
    encoding: str = "utf-8"
    header: bool = True
    uppercase: bool = False

    @property
    def extension(self) -> str:
        """File extension of the generated file (`xlsx` or `csv`)."""
        return self.file_type


@dataclass(frozen=True, slots=True)
class JournalLine:
    """One double-entry line ready to be serialized according to the layout."""

    posted_on: date
    debit_account: str
    credit_account: str
    amount_cents: int
    description: str
    is_pending: bool


def load_layout(layout_path: Path | None = None) -> SpreadsheetLayout:
    """Read and validate the YAML layout file (default: `layouts/dominio.yaml`)."""
    path = DEFAULT_LAYOUT_PATH if layout_path is None else Path(layout_path)
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or not isinstance(raw.get("columns"), list):
        raise TypeError(f"Invalid export layout file: {path}")
    return SpreadsheetLayout(
        sheet_name=str(raw.get("sheet_name", "Lancamentos")),
        account_code_rule=str(raw.get("account_code_rule", "reduced_or_classification")),
        pending_prefix=str(raw.get("pending_prefix", "PENDENTE - ")),
        columns=tuple(dict(column) for column in raw["columns"]),
        file_type=str(raw.get("file_type", "xlsx")),
        delimiter=str(raw.get("delimiter", ";")),
        decimal_separator=str(raw.get("decimal_separator", ".")),
        encoding=str(raw.get("encoding", "utf-8")),
        header=bool(raw.get("header", True)),
        uppercase=bool(raw.get("uppercase", False)),
    )


def resolve_account_code(
    classification: str, reduced_code: str | None, rule: str
) -> str:
    """Format an account code according to the layout rule (`reduced_or_classification`, D23)."""
    if rule == "reduced_only":
        if not reduced_code:
            raise ValueError(f"Account {classification} has no reduced code")
        return str(reduced_code)
    if rule == "reduced_or_classification" and reduced_code:
        return str(reduced_code)
    return str(classification)


def _cell_value(
    line: JournalLine, column: dict[str, Any], pending_prefix: str, uppercase: bool = False
) -> Any:
    """Compute the cell value for one column specification without ever using `float`."""
    field = column["field"]
    if field == "date":
        date_format = str(column.get("date_format", "%d/%m/%Y"))
        return line.posted_on.strftime(date_format)
    if field == "debit_account":
        return str(line.debit_account)
    if field == "credit_account":
        return str(line.credit_account)
    if field == "amount":
        if type(line.amount_cents) is not int:
            raise TypeError("amount_cents must be an int")
        return (Decimal(abs(line.amount_cents)) / _CENTS_DIVISOR).quantize(_TWO_DECIMALS)
    if field == "history_code":
        return column.get("default", "")
    if field == "history_complement":
        text = (
            f"{pending_prefix}{line.description}" if line.is_pending else line.description
        )
        if uppercase:
            text = text.upper()
        max_length = column.get("max_length")
        if isinstance(max_length, int) and max_length > 0:
            return text[:max_length]
        return text
    if field == "batch_start":
        return column.get("default", 1)
    raise ValueError(f"Unsupported layout column field: {field}")


def render_spreadsheet(
    lines: Sequence[JournalLine], layout: SpreadsheetLayout
) -> bytes:
    """Build an `.xlsx` workbook in memory following `layout.columns` in order."""
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = layout.sheet_name

    for col_index, column in enumerate(layout.columns, start=1):
        sheet.cell(row=1, column=col_index, value=str(column["header"]))

    for row_index, line in enumerate(lines, start=2):
        for col_index, column in enumerate(layout.columns, start=1):
            value = _cell_value(line, column, layout.pending_prefix, layout.uppercase)
            if isinstance(value, Decimal):
                # openpyxl's `safe_string` formats NUMERIC_TYPES with `"%.16g" % value`,
                # which coerces Decimal through C double (e.g. 785.44 -> 785.4400000000001).
                # Writing the exact decimal string with numeric type `n` preserves `<v>785.44</v>`.
                cell = sheet.cell(row=row_index, column=col_index)
                cell.data_type = "n"
                cell._value = f"{value:.2f}"
            else:
                cell = sheet.cell(row=row_index, column=col_index, value=value)
            number_format = column.get("number_format")
            if number_format is not None:
                cell.number_format = str(number_format)

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def render_csv(lines: Sequence[JournalLine], layout: SpreadsheetLayout) -> bytes:
    """Build the delimited text file read by the Domínio importer (EXP-02, layout 214).

    No quoting (the importer has no text delimiter), no header unless the layout asks for
    it, money written from `Decimal` with the layout's decimal separator, encoded with the
    layout's encoding; characters the encoding lacks become `?` instead of failing.
    """
    buffer = io.StringIO()
    writer = csv.writer(
        buffer,
        delimiter=layout.delimiter,
        quoting=csv.QUOTE_NONE,
        # Without quotechar=None, a '"' in a description raises "need to escape".
        quotechar=None,
        escapechar=None,
        lineterminator="\r\n",
    )
    if layout.header:
        writer.writerow([str(column["header"]) for column in layout.columns])
    for line in lines:
        row: list[str] = []
        for column in layout.columns:
            value = _cell_value(line, column, layout.pending_prefix, layout.uppercase)
            if isinstance(value, Decimal):
                text = f"{value:.2f}".replace(".", layout.decimal_separator)
            else:
                text = "" if value is None else str(value)
            # The importer has no text delimiter: the field separator and line breaks
            # cannot appear inside a field.
            text = text.replace(layout.delimiter, " ").replace("\r", " ").replace("\n", " ")
            row.append(text)
        writer.writerow(row)
    return buffer.getvalue().encode(layout.encoding, errors="replace")


def render(lines: Sequence[JournalLine], layout: SpreadsheetLayout) -> bytes:
    """Render the export file in the format the layout declares (`xlsx` or `csv`)."""
    if layout.file_type == "csv":
        return render_csv(lines, layout)
    if layout.file_type == "xlsx":
        return render_spreadsheet(lines, layout)
    raise ValueError(f"Unsupported export file type: {layout.file_type}")
