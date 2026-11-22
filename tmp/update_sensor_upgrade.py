from pathlib import Path
p=Path('launcher_lib/core/patch/sensor_separation.py');s=p.read_text();s=s.replace("if section and not _verify(data, False): raise ValueError('反潜补丁已损坏或入口冲突')",'''if section and not _verify(data, False):
            from . import sensor_separation_legacy as legacy
            if not (legacy._verify(data) or legacy._verify(data,False)):
                raise ValueError('反潜补丁已损坏或入口冲突')
            for site,(_,original) in HOOKS.items():
                off=_va_offset(data,site);data[off:off+len(original)]=original''');s=s.replace('            rva = section[2]','''            rva = section[2]
            blob,_=build_payload(base+rva)
            if len(blob)>section[3]:raise ValueError('新版探测补丁超过预留空间')
            raw=section[4];data[raw:raw+section[3]]=blob+bytes(section[3]-len(blob))
            header=next(table+i*40 for i,item in enumerate(sections) if item[0]==SECTION_NAME)
            struct.pack_into('<I',data,header+8,len(blob))''');p.write_text(s,encoding='utf-8')
p=Path('tests/test_sensor_separation.py');s=p.read_text();s=s.replace("self.ini = {'Sonar': sonar, 'SonarSight': radius}","self.ini = {'Sensors': True, 'SensorsSight': radius, 'SensorsAntiSub': sonar}");s=s.replace('0x534E0003','0x534E0303').replace('0x534E0008','0x534E0308');p.write_text(s,encoding='utf-8')
