import shutil
import subprocess
from pathlib import Path
import pytest


def test_network_fixture_behavior():
    node=shutil.which('node')
    if not node:
        pytest.skip('Node is required for JavaScript fixture simulation')
    result=subprocess.run([node,str(Path(__file__).with_name('re_network_fixture_behavior.cjs'))],
                          capture_output=True,text=True,timeout=20)
    assert result.returncode==0,result.stdout+result.stderr
