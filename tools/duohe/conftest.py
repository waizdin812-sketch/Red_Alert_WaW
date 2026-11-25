import pefile
import pytest

from build_unified import build


@pytest.fixture(scope='session')
def windows_dll():
    with pefile.PE(str(build())) as image:
        yield image
