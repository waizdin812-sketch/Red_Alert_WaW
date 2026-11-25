#include "NativeLocomotor.h"
#include <iostream>
#include <array>
int main() {
    uint32_t method,track,index,speed;
    while(std::cin>>method>>track>>index>>speed) {
        std::array<unsigned char,10> code;
        for(auto& b:code){unsigned n;std::cin>>n;b=static_cast<unsigned char>(n);}
        auto read=[&](uint32_t address,uint32_t& value) {
            switch(address) {
            case 0x100054:value=track;return true;
            case 0x100058:value=index;return true;
            case 0x100048:value=speed;return true;
            default:return false;
            }
        };
        uint32_t value=0;
        bool valid=fuckre::locomotor_code_matches(method,code.data()) &&
            fuckre::locomotor_value(method,0x100000,read,value);
        std::cout<<valid<<' '<<value<<'\n';
    }
}
