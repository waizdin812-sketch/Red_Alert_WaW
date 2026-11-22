from pathlib import Path
files=['tools/install_infantry_shield_resources.py','tests/test_infantry_shield_resources.py','launcher_lib/core/patch/infantry_shield.md','launcher_lib/core/patch/PATCHES.md']
for f in files:
 p=Path(f);s=p.read_text(encoding='utf-8-sig')
 for a,b in [('InfantryShield.Enabled','InfantryShield'),('InfantryShield.TriggerPercent','InfantryShieldPercent'),('InfantryShield.Capacity','InfantryShieldCapacity'),('InfantryShield.Animation','InfantryShieldAnimation')]:s=s.replace(a,b)
 s=s.replace('InfantryShield=1','InfantryShield=yes').replace('InfantryShield=0','InfantryShield=no')
 s=s.replace('read_int(t,"InfantryShield",0)','read_shield_bool(t,0)')
 if f.endswith('PATCHES.md'):
  s=s.replace('TriggerPercent 是触发时的生命百分比，默认 40；Capacity 是护盾点数，默认 100。Enabled=0 可对单个步兵关闭。','InfantryShield 支持 yes、1、true、on 表示启用，no、0、false、off 表示关闭，不区分大小写。true 是正确拼写，ture 不作为有效值。InfantryShieldPercent 是触发时的生命百分比，默认 40；InfantryShieldCapacity 是护盾点数，默认 100。可用 InfantryShieldAnimation 指定动画，默认 WAWSHLD。')
 p.write_text(s,encoding='utf-8')
