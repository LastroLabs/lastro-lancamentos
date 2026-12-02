"""DB-05 c8, extra: the new models load and map alone, in a clean process.

`test_db05_modelos_gravam_e_leem_sob_use_firm` passed in the full suite only because another test
had already imported the `access` models. Here a new interpreter imports just the models of the
ficha, as `hx feature verify` does, and checks that every foreign key finds its table. No database.
"""

import subprocess
import sys

from conftest import REPO_ROOT

SCRIPT = """
from lastro.classification.models import HistoryRule, SuggestionRow
from lastro.registry.models import RuleAccount
from lastro.review.models import Review
from lastro.uploads.models import BankTransaction, Statement, Upload
from lastro.core.models import Base
from sqlalchemy.orm import configure_mappers

configure_mappers()
for table in Base.metadata.sorted_tables:
    for foreign_key in table.foreign_keys:
        foreign_key.column  # raises NoReferencedTableError when the target is not loaded
print(len(Base.metadata.sorted_tables))
"""


def test_db05_modelos_novos_carregam_sozinhos():
    done = subprocess.run(
        [sys.executable, "-c", SCRIPT],
        cwd=REPO_ROOT,
        env={"PYTHONPATH": str(REPO_ROOT / "src")},
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert done.returncode == 0, done.stderr[-2000:]
    assert int(done.stdout.strip()) >= 7
