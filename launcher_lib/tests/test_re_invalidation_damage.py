from collections import defaultdict
from tools.re_invalidation_context import damage_origins

def case(thread=1):
    rows=[dict(kind='damage-enter',seq=1,thread=1,frame=5,event_seq=None,parent_damage_seq=None,area_seq=None),
          dict(kind='invalidation-notify-before',seq=2,thread=thread,frame=5),
          dict(kind='damage-leave',seq=3,thread=1,frame=5,event_seq=None,damage_seq=1,area_seq=None,result=4),
          dict(kind='invalidation-notify-before',seq=4,thread=1,frame=5)]
    frames=defaultdict(lambda:defaultdict(list))
    for r in rows:frames[5][r['kind']].append(r)
    return ({'client_id':'a'},frames,[],[])

def test_same_frame_after_return_has_no_damage_parent():
    r=damage_origins(case())
    assert r['origins'][0]['damage_context']['chain'][0]['seq']==1
    assert r['origins'][1]['damage_context'] is None

def test_other_thread_and_crc_cutoff_are_respected():
    assert damage_origins(case(2))['origins'][0]['damage_context'] is None
    r=damage_origins(case(),3)
    assert r['origins'][0]['damage_context']['chain'][0]['return_seq'] is None

def test_loss_prevents_reliable_nesting_claim():
    c=case();c[0]['dropped']=1
    assert damage_origins(c)['origins'][0]['status']=='unreliable-call-nesting'
