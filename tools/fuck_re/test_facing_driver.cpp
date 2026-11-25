#include "NativeFacing.h"
#include <iostream>
int main() {
    uint32_t frame,target,initial,start,unused,duration,speed;
    while(std::cin>>frame>>target>>initial>>start>>unused>>duration>>speed) {
        fuckre::Bytes bytes;
        for(auto value:{target,initial,start,unused,duration,speed})fuckre::put32(bytes,value);
        std::cout<<fuckre::native_facing(bytes,0,frame)<<'\n';
    }
}
