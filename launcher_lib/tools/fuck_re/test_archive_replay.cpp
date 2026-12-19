// Feed an actual legacy export through the production sampling and dump code.
// The expanded output can be compared byte-for-byte with the original report.
#include "ArchiveWriter.h"
#include <fstream>
#include <iostream>
using namespace fuckre;
int main(int argc,char** argv) {
    if(argc!=2)return 2;
    try {
        std::ifstream src(argv[1],std::ios::binary);
        if(!src)throw std::runtime_error("cannot open sample");
        HistoryRing ring;
        Bytes previous;
        bool inside=false,started=false;
        std::string line;
        while(std::getline(src,line)) {
            auto begins=[&](const char* s){return line.compare(0,std::strlen(s),s)==0;};
            if(begins("[Fuck_RE] HISTORY_BEGIN schema=2 ")) {
                ring.clear();previous.clear();inside=true;started=false;
                line.replace(line.find("schema=2"),8,"schema=3");
            } else if(inside && (begins("[Fuck_RE] FRAME ") || begins("[Fuck_RE] TRIGGER_SNAPSHOT "))) {
                started=true;
                bool trigger=begins("[Fuck_RE] TRIGGER_SNAPSHOT ");
                uint32_t n,key,raw,len,issues,us=0,read=0;
                auto header=line.substr(line.find("number="));
                if(std::sscanf(header.c_str(),"number=%u key=%u raw=%u packed=%u issues=%u capture_us=%u read_us=%u",
                    &n,&key,&raw,&len,&issues,&us,&read)<5)throw std::runtime_error("bad header");
                Bytes packed;
                while(packed.size()<len && std::getline(src,line)) {
                    if(!begins("[Fuck_RE] DATA "))throw std::runtime_error("missing frame payload");
                    if(line.back()=='\r')line.pop_back();
                    for(size_t i=15;i<line.size();i+=2) {
                        auto digit=[](char c){return c<='9'?c-'0':c-'a'+10;};
                        packed.push_back(uint8_t(digit(line.at(i))*16+digit(line.at(i+1))));
                    }
                }
                if(packed.size()!=len)throw std::runtime_error("invalid sample payload size");
                if(key)previous.clear();
                apply_delta(packed,previous,raw);
                if(trigger) {
                    auto snapshot=ring.snapshot(n,previous,issues);
                    ArchiveWriter writer(stdout);
                    for(auto& f:ring.frames())writer.write(f,false);
                    writer.write(snapshot,true);
                } else {
                    ring.push(n,previous,issues);
                    ring.set_capture_time(n,us,read);
                }
                continue;
            } else if(begins("[Fuck_RE] HISTORY_END "))inside=false;
            else if(inside && started)continue;
            std::cout<<line<<'\n';
        }
        if(inside)throw std::runtime_error("unfinished source");
    } catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
