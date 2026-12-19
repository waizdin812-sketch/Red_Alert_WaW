#include "NativeBaseChecksum.h"
#include "NativeRadioChecksum.h"
#include "NativeTechnoChecksum.h"
#include "NativeConcreteTechno.h"
#include <fstream>
#include <iostream>
int main(int argc,char** argv) {
    if(argc!=2)return 2;
    uint32_t table[16384];
    if(!std::ifstream(argv[1],std::ios::binary).read(reinterpret_cast<char*>(table),sizeof(table)))return 2;
    unsigned mission,session,frame;std::string hex;fuckre::NativeChecksum sum;
    while(std::cin>>mission>>session>>frame>>hex) {
        fuckre::Bytes raw;
        for(size_t i=0;i<hex.size();i+=2)raw.push_back(static_cast<unsigned char>(std::stoul(hex.substr(i,2),nullptr,16)));
        auto resolve=[](uint32_t address,uint32_t& uid) {
            if(address==0x103000){uid=0xf1234567;return true;}
            if(address==0x104000){uid=0x98765432;return true;}
            return false;
        };
        auto identity=[&](uint32_t address,uint32_t& uid,uint32_t& rtti) {
            rtti=address==0x103000?15:6;return resolve(address,uid);
        };
        auto read=[&](uint32_t address,uint32_t& value) {
            if(address>=0x8650bc && address<0x8750bc && !(address&3)){
                value=table[(address-0x8650bc)/4];return true;
            }
            const uint32_t entries[]={0x103000,0,0x104000,0x103000};
            if(address>=0x107000&&address<0x107010&&!(address&3)){value=0x12345678+address;return true;}
            if(address>=0x108000&&address<0x108010&&!(address&3)){value=(address&4)?0x104000:0x103000;return true;}
            if(address<0x106000||address>=0x106010||(address&3))return false;
            value=entries[(address-0x106000)/4];return true;
        };
        bool ok=mission>=4?fuckre::native_concrete_techno(mission==4?6:mission==5?2:mission==6?15:1,raw,session,frame,0xe7f,0xe7f,resolve,identity,read,sum):
            mission==3?fuckre::native_techno_checksum(raw,session,frame,resolve,identity,read,sum):
            mission==2?fuckre::native_radio_checksum(raw,session,frame,resolve,identity,read,sum):
            fuckre::native_base_checksum(raw,session,frame,mission!=0,resolve,sum);
        std::cout<<ok<<' '<<sum.value()<<' '<<sum.pending()<<' '<<sum.buffer_word()<<'\n';
    }
}
