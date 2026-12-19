"""Offline reconstruction of EXE359's RNG initializer at VA 0x65C6D0.

This never calls or changes a running game's RNG. Constants and arithmetic are
from the SHA256-bound executable; notably 65C734 is SAR, not unsigned SHR.
"""
EXE_SHA256='0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba'
MASK=0xffffffff
MIX_A=(0xBAA96887,0x1E17D32C,0x03BCDC3C,0x0F33D1B2)  # VA 839644
MIX_B=(0x4B0F3B58,0xE874F0C3,0x6955C5A6,0x55A7CA46)  # VA 839694


def signed(value):
    value &= MASK
    return value if value<0x80000000 else value-0x100000000


def initialize(seed):
    if type(seed) is not int or not 0<=seed<=MASK:
        raise ValueError('seed must be a uint32')
    table=[]
    for index in range(250):
        current=index
        previous=seed
        for left,right in zip(MIX_A,MIX_B):
            mixed=current ^ left
            low=mixed & 0xffff
            high=signed(mixed) >> 16
            squared=(~(high*high)+low*low)&MASK
            combined=((signed(squared)>>16)|(squared<<16))&MASK
            next_value=(((combined ^ right)+high*low)&MASK) ^ previous
            previous,current=current,next_value
        table.append(current)
    return dict(disabled=0,i=0,j=103,table=table)


def verify_initialization(seed,recorded):
    uint=lambda x:type(x) is int and 0<=x<=MASK
    table=recorded.get('table') if isinstance(recorded,dict) else None
    if not uint(seed) or not isinstance(recorded,dict) or type(table) is not list or len(table)!=250 or not all(map(uint,table)) or not all(uint(recorded.get(k)) for k in ('disabled','i','j')):
        return dict(model='exe359-65c6d0',seed=seed,matches=False,
                    error='invalid seed or initialized state; reconstruction skipped')
    expected=initialize(seed)
    differences=[i for i in range(250) if recorded.get('table',[])[i:i+1]!=expected['table'][i:i+1]]
    return dict(model='exe359-65c6d0',seed=seed,
                matches=not differences and all(recorded.get(k)==expected[k] for k in ('disabled','i','j')),
                differing_slot_count=len(differences),differing_slots=differences[:12],
                meaning='Offline instruction-derived seed expansion; does not establish the source of the seed input.')
