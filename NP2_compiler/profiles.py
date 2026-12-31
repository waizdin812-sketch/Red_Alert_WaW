"""Read NPSE version fields and identify compiler options without running the EXE."""
import hashlib
from pathlib import Path

from .compiler import VERSION_FIELDS, PATCHES
from .version_samples import SAMPLES


def inspect_image(path):
    path = Path(path)
    data = path.read_bytes()
    versions = set()
    for offset, template in VERSION_FIELDS:
        prefix = template.split(b'#')[0] + b'#'
        raw = data[offset:offset + len(template)].split(bytes(1), 1)[0]
        digits = raw[len(prefix):]
        if not raw.startswith(prefix) or not digits.isdigit() or len(digits) > 4:
            raise ValueError('无法识别 NPSE 版本，请选择 gamemd.exe。')
        versions.add(digits.decode('ascii'))
    if len(versions) != 1 or not data.startswith(b'MZ'):
        raise ValueError('镜像无效或版本字段不一致。')
    digest = hashlib.sha256(data).hexdigest()
    for sample in SAMPLES:
        if sample[1] == digest:
            return sample
    names = [k for k, patch in PATCHES.items() if patch.is_applied(path, strict=True)]
    return versions.pop(), digest, ' '.join(names), ''
