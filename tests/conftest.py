from collections.abc import Iterator

import pytest

from coreminer.equipment import installed_types


@pytest.fixture(autouse=True)
def _fresh_plugins() -> Iterator[None]:
    """Alguns testes trocam os entry points; o cache não pode passar de um teste a outro."""
    installed_types.cache_clear()
    yield
    installed_types.cache_clear()
