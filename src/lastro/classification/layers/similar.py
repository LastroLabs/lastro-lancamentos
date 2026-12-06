"""Layer 5: descriptions similar to a learned one, source `parecidas`, medium confidence (plan 4.2).

Neutral until CLA-02 fills it: resolves nothing, so the classification is the same as before
the layers existed (NUC-06, c2).
"""

from collections.abc import Sequence

from lastro.classification.contracts import Suggestion
from lastro.classification.layers.base import LayerContext, PendingLine


async def suggest(
    context: LayerContext, pending: Sequence[PendingLine]
) -> dict[int, Suggestion]:
    """Resolve nothing yet; CLA-02 implements this layer."""
    return {}
