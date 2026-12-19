import configparser,glob,json
keys=['PlayerCount','AIPlayers','GameID','Port','Host','Side','Color','Seed','DeterministicRNG','DeterministicRNGSeed','GameMode','MPModeIni','Scenario','MapID']
out=[]
for p in glob.glob('tools/spawns/**/*.ini',recursive=True):
 c=configparser.ConfigParser(interpolation=None); c.read(p,encoding='utf-8-sig')
 if 'Settings' not in c: continue
 s=c['Settings']; out.append({'file':p,'settings':{k:s.get(k) for k in keys},'tunnel':dict(c['Tunnel']) if 'Tunnel' in c else {},'other':[(x,c[x].get('Ip'),c[x].get('Port')) for x in c.sections() if x.lower().startswith('other')]})
print(json.dumps(out,ensure_ascii=False,indent=2))
