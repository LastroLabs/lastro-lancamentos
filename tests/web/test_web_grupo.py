"""The web tests must stay in one xdist process (issue #93, DECISIONS §12 V2 and §17).

They share web/node_modules, web/dist and the Vitest report. pytest-xdist 3.8 does not apply
its group with pytest 9.2, so this checks what actually reaches the scheduler: the node id.
"""

import os


def test_testes_do_front_ficam_num_processo_so(request):
    if not os.environ.get("PYTEST_XDIST_WORKER"):
        return  # in series there is only one process
    assert request.node.nodeid.endswith("@web")
