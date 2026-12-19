#include "NativeLocomotor.h"
#include <cassert>
#include <map>
int main() {
    std::map<uint32_t,uint32_t> memory={{0x1054,12},{0x1058,34},{0x1048,56}};
    auto read=[&](uint32_t a,uint32_t& v){auto i=memory.find(a);if(i==memory.end())return false;v=i->second;return true;};
    uint32_t value=0;
    unsigned char code[]={0x8b,0x44,0x24,4,0x8b,0x40,0x54,0xc2,4,0};
    assert(fuckre::locomotor_code_matches(0x4b4c00,code));
    code[0]=0xe9;assert(!fuckre::locomotor_code_matches(0x4b4c00,code));
    assert(fuckre::locomotor_value(0x4b4c00,0x1000,read,value)&&value==12);
    assert(fuckre::locomotor_value(0x6a4240,0x1000,read,value)&&value==34);
    assert(fuckre::locomotor_value(0x4b4c20,0x1000,read,value)&&value==56);
    assert(fuckre::locomotor_value(0x4b6670,0x1000,read,value)&&value==0xffffffff);
    assert(!fuckre::locomotor_value(0x123456,0x1000,read,value));
    assert(!fuckre::locomotor_value(0x4b4c00,0x2000,read,value));
    std::puts("PASS: Drive/Ship motion fields, default, unknown method and unreadable data");
}
