#include "NativeTypeChecksum.h"
#include <iostream>
int main() {
    unsigned type;std::string hex;fuckre::NativeChecksum sum;
    std::map<uint32_t,fuckre::Bytes> external;
    auto& sequence=external[0x110000];sequence.resize(1512);
    for(size_t i=0;i<sequence.size();++i)sequence[i]=uint8_t(i*7);
    while(std::cin>>type>>hex) {
        if(type==0){sum.reset();continue;}
        fuckre::Bytes bytes;
        for(size_t i=0;i<hex.size();i+=2)bytes.push_back(static_cast<unsigned char>(std::stoul(hex.substr(i,2),nullptr,16)));
        bool valid=fuckre::native_type_checksum(type,bytes,external,sum);
        std::cout<<valid<<' '<<sum.value()<<' '<<sum.pending()<<' '<<sum.buffer_word()<<'\n';
    }
}
