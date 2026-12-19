#pragma once
#include <array>
#include <cstdio>
#include <cstdint>
#include <map>
#include <string>
namespace fuckre {
struct BehaviorSpan {
    std::string action;
    uint32_t first,last;
    std::array<int32_t,3> start,end;
    int32_t first_health,last_health;
};
// One span per local object identity. State changes, missing samples and
// address reuse all terminate a span, so gaps never imply continued activity.
class BehaviorHistory {
    std::map<uint64_t,BehaviorSpan> open_;
    static void print(FILE* f,const BehaviorSpan& s) {
        std::fprintf(f,"[Fuck_RE] behavior frame=%u-%u %s pos=%d,%d,%d->%d,%d,%d health=%d->%d\r\n",
            s.first,s.last,s.action.c_str(),s.start[0],s.start[1],s.start[2],s.end[0],s.end[1],s.end[2],
            s.first_health,s.last_health);
    }
public:
    void observe(FILE* f,uint64_t identity,uint32_t frame,std::string action,std::array<int32_t,3> pos,int32_t health){
        auto found=open_.find(identity);
        if(found!=open_.end()){
            auto& previous=found->second;
            if(previous.last+1==frame && previous.action==action && previous.last_health==health){
                previous.last=frame;previous.end=pos;return;
            }
            print(f,previous);
        }
        open_[identity]={std::move(action),frame,frame,pos,pos,health,health};
    }
    void close_missing(FILE* f,uint32_t frame){
        for(auto it=open_.begin();it!=open_.end();){
            if(it->second.last==frame){++it;continue;}
            print(f,it->second);it=open_.erase(it);
        }
    }
    void finish(FILE* f){for(const auto& s:open_)print(f,s.second);open_.clear();}
};
}
