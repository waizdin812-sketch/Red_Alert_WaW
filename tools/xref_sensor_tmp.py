from pathlib import Path
p=Path('Ares/small_Ares/gamemd.disasm.txt').read_text(errors='ignore').splitlines()
for key in ['0x843D50','843D50h','0x843E58','843E58h','843E4Ch','00000D6Ah']:
 hits=[(i+1,l) for i,l in enumerate(p) if key.upper() in l.upper()]
 print('\n',key,len(hits)); print('\n'.join(f'{i}:{l}' for i,l in hits[:25]))
