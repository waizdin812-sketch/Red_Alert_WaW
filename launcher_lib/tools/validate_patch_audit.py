"""Run six-patch fixtures in the existing isolated clone, never the root game."""
from pathlib import Path
import json
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
source=(ROOT/"tools/validate_infantry_shield.py").read_text(encoding="utf-8-sig")
source=source.replace(".temp/infantry-shield", ".temp/patch-audit")
source=source.replace("infantry-shield-test.sav", "patch-audit-test.sav")
from NP2_compiler.patch import country_hunter_seeker
clone = Path(json.loads((ROOT / ".temp/patch-audit/staged.json").read_text())["clone"])
raw = (clone / "gamemd.exe").read_bytes()
section = country_hunter_seeker._section(raw)
_, entries = country_hunter_seeker.build_payload(country_hunter_seeker.IMAGE_BASE + section[2])
prefix = "const AUDIT_ENTRIES=" + json.dumps(entries) + ";"
needle = "source.read_text(encoding=" + chr(39) + "utf-8-sig" + chr(39) + ")"
source = source.replace(needle, repr(prefix) + " + " + needle)
exec(compile(source,str(ROOT/"tools/validate_infantry_shield.py"),"exec"))
