"""Distribution contract: one self-contained DLL with both compute modules."""
from pathlib import Path
import pefile

HERE=Path(__file__).resolve().parent

def test_single_dll_contains_both_workers_and_explicit_shutdown():
    path=HERE/'build/duohe.dll'
    assert path.exists(), 'Unified DLL has not been built'
    pe=pefile.PE(str(path))
    exports={s.name.decode() for s in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    assert {'duohe_shutdown','sync_compute','distance_batch','distance_one',
            'SyringeHandshake','DuoheSyncPrefix'} <= exports
    assert pe.FILE_HEADER.Machine==0x14C
    dependencies={e.dll.decode().lower() for e in pe.DIRECTORY_ENTRY_IMPORT}
    assert dependencies <= {'msvcrt.dll','kernel32.dll'}
