"""Read-only sensor registration/removal signatures for the 359 image."""
import argparse
from pathlib import Path
import pefile

SITES = {
    0x4DE839: '8beff7dd8bc5896c',       # AddSensorsAt cell path
    0x4D8606: '8b865c050000',           # UpdatePosition current extension
    0x4DB36C: 'a1883d8b00',              # Limbo removal path
    0x4DBEE7: '8b3e8d4c24',              # owning-house removal path
    0x54C036: '663b81',                  # jumpjet linked foot
    0x54D06F: 'b98878',                  # crash linked foot
    0x4DE940: '83ec2855568bf1',          # RemoveSensorsAt entry
    0x4DEA38: 'e89386faff',              # signed counter check
    0x4DEA48: 'e81387faff',              # decrement only after check
}


def verify(path):
    data = Path(path).read_bytes()
    pe = pefile.PE(data=data)
    failures = []
    for va, signature in SITES.items():
        offset = pe.get_offset_from_rva(va - pe.OPTIONAL_HEADER.ImageBase)
        actual = data[offset:offset + len(bytes.fromhex(signature))]
        ok = actual == bytes.fromhex(signature)
        print(hex(va), 'MATCH' if ok else 'MISMATCH', actual.hex())
        if not ok:
            failures.append(hex(va))
    return failures


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('image', type=Path)
    raise SystemExit(bool(verify(parser.parse_args().image)))
