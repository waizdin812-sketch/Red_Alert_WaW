import pefile
import pytest

from build_unified import build


# Wine's dosdevices/z: points at the host filesystem.
collect_ignore = ['runtime', 'runtime-cache', 'build', 'backup', 'toolchain']


@pytest.fixture(scope='session')
def windows_dll():
    with pefile.PE(str(build())) as image:
        yield image
