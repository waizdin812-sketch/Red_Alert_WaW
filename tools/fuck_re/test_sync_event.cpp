#include "SyncEvent.h"
#include <cassert>
int main() {
    const fuckre::Bytes raw={28,1,255,0x17,0xca,0,0,0x3e,0x86,0x41,0xc0,0x7d,5,15};
    auto e=fuckre::SyncEvent::parse(raw);
    assert(e.type==28 && e.id==-1 && e.frame==51735);
    assert(e.crc==0xc041863e && e.command_count==1405 && e.delay==15);
    bool rejected=false;
    try {fuckre::SyncEvent::parse(fuckre::Bytes(13));}catch(const std::runtime_error&){rejected=true;}
    assert(rejected);
    std::puts("PASS: packed native offending event fields and truncation");
}
