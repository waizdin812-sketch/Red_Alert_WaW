#pragma once
#include "HistoryRing.h"
#include "NativeRng.h"
#include "NativeFacing.h"
#include "NativeReportChecksum.h"
#include "ReportText.h"
#include "NativeMpDebug.h"
#include "BehaviorHistory.h"
#include <cmath>
#include "NativeConcreteTechno.h"
#include <cstdio>
#include <map>
#include <string>
#include <sstream>
#include <array>
namespace fuckre {
namespace readable {
struct Group {const char* name; uint32_t vector;};
struct TypeInfo {uint32_t vtable,rtti,size;};
#include "Layout.generated.h"
struct Object {
    uint32_t address=0, rtti=0; Bytes data;
    uint32_t word(size_t at) const {
        if(at+4>data.size())throw std::runtime_error("missing semantic field");
        return get32(data,at);
    }
    std::string string(size_t at,size_t length) const {
        std::string out;
        for(size_t i=at;i<std::min(data.size(),at+length)&&data[i];++i)
            out+=data[i]>=32&&data[i]<127?char(data[i]):'?';
        return out;
    }
    bool techno() const {return rtti==1||rtti==2||rtti==6||rtti==15;}
    bool named_definition() const {
        switch(rtti) {
        case 3: case 5: case 7: case 9: case 10: case 14: case 16: case 18:
        case 21: case 23: case 25: case 27: case 28: case 30: case 32:
        case 33: case 35: case 37: case 39: case 40: case 42: case 45:
        case 46: case 49: case 50: case 59: return true;
        default: return false;
        }
    }
    int32_t layer_type_index() const {
        switch(rtti) {
        case 3: case 7: case 16: case 40: return int32_t(word(0xdf8));
        case 5: case 18: case 21: case 30: case 37: return int32_t(word(0x294));
        default: return 0;
        }
    }
    uint32_t type() const {
        size_t offset=rtti==1||rtti==2?0x6c4:rtti==6?0x520:rtti==15?0x6c0:(rtti==4||rtti==36)?0xc8:rtti==41?0x104:
            (rtti==8||rtti==17||rtti==20||rtti==22||rtti==24||rtti==29)?0xac:0;
        return offset?word(offset):0;
    }
};
inline const char* class_name(uint32_t rtti) {
    return rtti<sizeof(class_names)/sizeof(class_names[0])?class_names[rtti]:"Unknown";
}
inline const char* mission(int32_t v) {
    static const char* names[]={"Sleep","Attack","Move","QMove","Retreat","Guard","Sticky","Enter","Capture","Eaten","Harvest","Area_Guard","Return","Stop","Ambush","Hunt","Unload","Sabotage","Construction","Selling","Repair","Rescue","Missile","Harmless","Open","Patrol","ParadropApproach","ParadropOverfly","Wait","AttackMove","SpyplaneApproach","SpyplaneOverfly"};
    return v==-1?"None":v>=0&&v<32?names[v]:"Unknown";
}
}
// Rendering uses only archived bytes. No live pointers are dereferenced at dump time.
class ReadableHistory {
    std::map<uint64_t,std::string> previous_;
    BehaviorHistory behavior_;
    unsigned crc_missing_=0;
public:
    unsigned missing_checksums() const {return crc_missing_;}
    void finish(FILE* file){behavior_.finish(file);}
public:
    void write(FILE* file,const Bytes& raw,uint32_t issues) {
        crc_missing_=0;
        size_t at=0;auto next=[&](){return get32(raw,at);};
        if(next()!=0x32485246)throw std::runtime_error("unsupported readable frame");
        auto frame=next(),crc=next(),rng=next();
        if(rng>raw.size()-at)throw std::runtime_error("short RNG");
        Bytes archived_rng(raw.begin()+at,raw.begin()+at+rng);
        at+=rng;
        std::map<uint32_t,readable::Object> objects;
        std::vector<std::pair<uint32_t,std::vector<uint32_t>>> membership;
        auto count=next();
        for(uint32_t g=0;g<count;++g) {
            auto id=next(),n=next();
            if(id>=sizeof(readable::groups)/sizeof(readable::groups[0]))throw std::runtime_error("unknown group");
            membership.push_back({id,{}});
            for(uint32_t i=0;i<n;++i) {
                auto address=next(),size=next();membership.back().second.push_back(address);
                if(!size||size>=0xfffffffe)continue;
                if(size>raw.size()-at||size<0x24)throw std::runtime_error("short object");
                readable::Object obj;obj.address=address;obj.data.assign(raw.begin()+at,raw.begin()+at+size);at+=size;
                for(const auto& t:readable::types)if(t.vtable==obj.word(0)){obj.rtti=t.rtti;break;}
                objects[address]=std::move(obj);
            }
        }
        std::sort(membership.begin(),membership.end(),[](const auto& a,const auto& b){return a.first<b.first;});
        std::vector<uint32_t> globals;
        if(at<raw.size()) {
            if(next()!=0x33585445 || next()!=1)throw std::runtime_error("unknown readable extension");
            auto size=next();
            if(size!=262*4 && size!=263*4 && size!=265*4)throw std::runtime_error("unknown globals length");
            for(unsigned i=0;i<size/4;++i)globals.push_back(next());
        }
        std::map<uint32_t,std::array<uint32_t,5>> locomotors;
        if(at<raw.size()) {
            if(next()!=0x33434f4c)throw std::runtime_error("unknown motion extension");
            auto n=next();
            for(uint32_t i=0;i<n;++i) {
                auto address=next();std::array<uint32_t,5> values;
                for(auto& value:values)value=next();
                locomotors[address]=values;
            }
        }
        std::map<uint32_t,Bytes> external;
        if(at<raw.size()) {
            if(next()!=0x33545845)throw std::runtime_error("unknown external extension");
            auto n=next();
            for(uint32_t i=0;i<n;++i) {
                auto address=next(),size=next();
                if(size>raw.size()-at)throw std::runtime_error("short external block");
                external[address]=Bytes(raw.begin()+at,raw.begin()+at+size);at+=size;
            }
        }
        std::map<uint32_t,std::array<uint32_t,3>> references;
        if(at<raw.size()) {
            if(next()!=0x33464552)throw std::runtime_error("unknown references extension");
            auto n=next();
            for(uint32_t i=0;i<n;++i) {
                auto address=next();std::array<uint32_t,3> identity;
                for(auto& value:identity)value=next();
                references[address]=identity;
            }
        }
        std::map<uint32_t,std::string> colors;
        std::map<uint32_t,std::array<uint32_t,4>> coords;
        if(at<raw.size()){
            if(next()!=0x31504552)throw std::runtime_error("unknown report details");
            auto players=next();
            for(uint32_t i=0;i<players;++i){
                auto address=next(),size=next();
                if(size>raw.size()-at)throw std::runtime_error("short player color");
                colors[address]=std::string(raw.begin()+at,raw.begin()+at+size);at+=size;
            }
            auto n=next();
            for(uint32_t i=0;i<n;++i){
                auto address=next();auto& xy=coords[address];for(auto& v:xy)v=next();
            }
        }
        if(at<raw.size()){
            if(next()!=0x3154454e || !file)throw std::runtime_error("invalid network details");
            auto net_ok=next(),count=next();
            auto ip=[](uint32_t v){
                return std::to_string(v&255)+"."+std::to_string((v>>8)&255)+"."+
                    std::to_string((v>>16)&255)+"."+std::to_string(v>>24);
            };
            if(!net_ok)std::fprintf(file,"[Fuck_RE] network local_addresses=incomplete\r\n");
            for(uint32_t i=0;i<count;++i)std::fprintf(file,"[Fuck_RE] local_address=%s\r\n",ip(next()).c_str());
            auto fixed=[&](size_t size){
                if(size>raw.size()-at)throw std::runtime_error("short report string");
                auto begin=raw.begin()+at;at+=size;
                return std::string(begin,std::find(begin,begin+size,0));
            };
            for(unsigned i=0;i<8;++i){
                auto start=at;auto name=fixed(64);
                auto max=next(),resends=next(),lost=next(),percent=next(),average=next(),stalls=next(),commands=next();
                next();auto addr=next();next();
                if(at-start!=0x68)throw std::runtime_error("peer layout");
                if(!name.empty())std::fprintf(file,"[Fuck_RE] peer=%s Address=%s MaxAvgRoundTrip=%u MaxRoundTrip=%u Resends=%u FrameSyncStalls=%u CommandCountStalls=%u Lost=%u PercentLost=%u\r\n",
                    name.c_str(),ip(addr).c_str(),average,max,resends,stalls,commands,lost,percent);
            }
            auto version=fixed(48),short_version=fixed(48),author=fixed(48);
            auto build=next(),time_lo=next(),time_hi=next();
            auto vendor=fixed(12);auto signature=next(),features=next();
            std::fprintf(file,"[Fuck_RE] Version=%s ShortVersion=%s build=%u author=%s build_filetime=%08x%08x CPU_vendor=%s CPUID=%08x MMX=%u CPU=%s\r\n",
                version.c_str(),short_version.c_str(),build,author.c_str(),time_hi,time_lo,vendor.c_str(),signature,(features>>23)&1,report_cpu_name(vendor,signature));
        }
        if(at<raw.size()){
            if(next()!=mp_slot_magic || !file)throw std::runtime_error("invalid MPDEBUG slot");
            const auto index=next(),header=next();
            if(!header)std::fprintf(file,"[Fuck_RE] mpdebug slot=%u status=empty\r\n",index);
            else {
                if(header!=mp_header_size || raw.size()-at<header)throw std::runtime_error("short MPDEBUG header");
                const auto start=at;
                auto sum=next(),random=next(),number=next();
                std::fprintf(file,"[Fuck_RE] mpdebug slot=%u frame=%u crc=%08x random=%d\r\n",index,number,sum,int32_t(random));
                at=start+header;
                for(unsigned i=0;i<10;++i){
                    auto count=next(),stride=i<4?0x68u:0x28u;
                    if(count>(raw.size()-at)/stride)throw std::runtime_error("short MPDEBUG group");
                    std::fprintf(file,"[Fuck_RE] mpdebug_members slot=%u group=%s count=%u\r\n",index,mp_group_name(i),count);
                    at+=size_t(count)*stride;
                }
            }
        }
        if(at!=raw.size())throw std::runtime_error("trailing readable data");
        if(!file)throw std::runtime_error("missing output stream");
        auto type_name=[&](uint32_t addr){
            if(!addr)return std::string("None");
            auto it=objects.find(addr);if(it==objects.end())return std::string("unavailable");
            if(it->second.named_definition())return it->second.string(0x24,24);
            auto t=objects.find(it->second.type());
            return t==objects.end()?std::string(readable::class_name(it->second.rtti)):t->second.string(0x24,24);
        };
        std::fprintf(file,"[Fuck_RE] STATE_FRAME frame=%u current_crc=%08x objects=%zu issues=%u\r\n",frame,crc,objects.size(),issues);
        for(const auto& entry:references) {
            const auto& id=entry.second;
            std::fprintf(file,"[Fuck_RE] reference address=0x%08x valid=%u uid=%s rtti=%s\r\n",
                entry.first,id[0],(id[0]&1?std::to_string(id[1]):"unavailable").c_str(),
                (id[0]&2?std::to_string(id[2]):"unavailable").c_str());
        }
        for(const auto& block:external) {
            std::fprintf(file,"[Fuck_RE] external_array address=0x%08x bytes=%zu words=",block.first,block.second.size());
            for(size_t offset=0;offset+4<=block.second.size();)std::fprintf(file,"%08x,",get32(block.second,offset));
            std::fprintf(file,"\r\n");
        }
        try {
            std::fprintf(file,"[Fuck_RE] RandomNumber=%d source=archived_rng_preview\r\n",
                int32_t(preview_native_rng(archived_rng)));
        } catch(const std::runtime_error&) {
            std::fprintf(file,"[Fuck_RE] RandomNumber=unavailable\r\n");
        }
        if(!globals.empty()) {
            std::fprintf(file,"[Fuck_RE] globals AverageFPS=%u MaxAhead=%u Latency=%u GameSpeed=%u FrameSendRate=%u\r\n",
                globals[1]?globals[0]/globals[1]:0,globals[2],globals[3],globals[4],globals[5]);
            for(unsigned i=0;i<256;++i)std::fprintf(file,"[Fuck_RE] CRC[%u]=%08x\r\n",i,globals[i+6]);
            if(globals.size()>262)std::fprintf(file,"[Fuck_RE] SessionType=%u\r\n",globals[262]);
        }
        auto id=[&](uint32_t address,uint32_t& uid){
            auto it=references.find(address);
            if(it==references.end() || !(it->second[0]&1))return false;
            uid=it->second[1];return true;
        };
        auto identity=[&](uint32_t address,uint32_t& uid,uint32_t& rtti){
            if(!id(address,uid))return false;
            const auto& entry=references.at(address);
            rtti=entry[2];return (entry[0]&2)!=0;
        };
        auto read=[&](uint32_t address,uint32_t& value){
            auto it=external.upper_bound(address);
            if(it==external.begin())return false;
            --it;
            size_t offset=address-it->first;
            if(offset>it->second.size() || it->second.size()-offset<4)return false;
            value=get32(it->second,offset);return true;
        };
        // 0x7C5F00 loads the engine's integer-conversion control word
        // without restoring it. Infantry detail lines call it before the CRC
        // sections; the first Foot checksum also calls it before lengths 2/3.
        uint32_t report_cw=globals.size()==265?globals[263]:0;
        if(globals.size()==265){
            for(const auto& group:membership)if(group.first==5){
                for(auto address:group.second){
                    auto infantry=objects.find(address);
                    if(infantry==objects.end() || infantry->second.rtti!=15)continue;
                    auto house=objects.find(infantry->second.word(0x21c));
                    if(house!=objects.end() && house->second.rtti==13){report_cw=globals[264];break;}
                }
            }
        }
        for(const auto& group:membership) {
            std::fprintf(file,"[Fuck_RE] members group=\"%s\" count=%zu addresses=",readable::groups[group.first].name,group.second.size());
            for(auto addr:group.second)std::fprintf(file,"%08x,",addr);
            std::fprintf(file,"\r\n");
            // Native report resets once per category, not for each object.
            if(group.first<42 || group.first==54) {
                NativeChecksum checksum;bool valid=true;unsigned index=0;
                for(auto address:group.second) {
                    auto found=objects.find(address);
                    valid=valid && found!=objects.end();
                    if(valid) {
                        const auto& obj=found->second;
                        if(group.first==10 && obj.rtti==4 && obj.word(0x10)==0xfffffffeu){
                            ++index;continue; // native report skips non-sync animations
                        }
                        if(obj.techno()) {
                            valid=globals.size()==265 && globals[264]!=0xffffffffu &&
                                native_concrete_techno(obj.rtti,obj.data,globals[262],frame,report_cw,globals[264],id,identity,read,checksum);
                        } else if(const auto* recipe=report_crc::recipe(obj.rtti)) {
                            valid=globals.size()>=263 && report_crc::calculate(*recipe,obj.data,globals[262],frame,id,identity,read,checksum);
                        } else valid=native_type_checksum(obj.rtti,obj.data,external,checksum);
                    }
                    if(globals.size()==265 && (group.first==3 || group.first==5 || group.first==9))report_cw=globals[264];
                    if(!valid)++crc_missing_;
                    if(valid)std::fprintf(file,"[Fuck_RE] native_crc group=\"%s\" index=%u value=%08x cumulative=1\r\n",
                        readable::groups[group.first].name,index,checksum.value());
                    else std::fprintf(file,"[Fuck_RE] native_crc group=\"%s\" index=%u status=unavailable cumulative=1\r\n",
                        readable::groups[group.first].name,index);
                    ++index;
                }
            }
        }
        uint32_t map_crc=0;bool map_valid=true;
        for(const auto& group:membership){
            if(group.first<48 || group.first>53)continue;
            bool logic=group.first==48;
            uint32_t layer_crc=logic?0:map_crc;bool valid=logic || map_valid;
            for(size_t i=0;i<group.second.size();++i){
                auto it=objects.find(group.second[i]);
                if(it==objects.end() || !it->second.rtti || it->second.data.size()<0xa4){valid=false;continue;}
                const auto& o=it->second;
                if(o.rtti==4 && o.word(0x10)==0xfffffffeu)continue;
                uint32_t coord=layer_coordinate(o.word(0x9c),o.word(0xa0));
                layer_crc=layer_accumulate(layer_crc,coord,o.rtti);
                auto type=objects.find(o.type());
                uint32_t owner=o.techno()?o.word(0x21c):0u;
                auto house=objects.find(owner);
                std::string owner_name=owner?"unavailable":"NONE";
                if(house!=objects.end() && house->second.rtti==13){
                    auto country=objects.find(house->second.word(0x34));
                    if(country!=objects.end())owner_name=country->second.string(0x24,24)+"("+std::to_string(house->second.word(0x30))+")";
                }
                std::fprintf(file,"[Fuck_RE] layer=%s index=%zu coord=%08x rtti=%u type=%s uid=%u owner=0x%08x class=%s type_index=%d owner_country=%s\r\n",
                    readable::groups[group.first].name,i,coord,o.rtti,type_name(o.address).c_str(),o.word(0x10),owner,
                    readable::class_name(o.rtti),type==objects.end()?0:type->second.layer_type_index(),owner_name.c_str());
            }
            if(!logic){map_crc=layer_crc;map_valid=valid;}
            if(logic || group.first==53){
                if(valid)std::fprintf(file,"[Fuck_RE] layer_crc group=%s value=%08x\r\n",logic?"Logic":"Map",layer_crc);
                else std::fprintf(file,"[Fuck_RE] layer_crc group=%s status=unavailable\r\n",logic?"Logic":"Map");
            }
        }
        std::map<uint64_t,std::string> current;
        for(const auto& pair:objects) {
            const auto& o=pair.second;auto uid=o.word(0x10);uint64_t identity=(uint64_t(o.address)<<32)|uid;
            std::ostringstream s;s<<"type="<<type_name(o.address)<<" object=0x"<<std::hex<<o.address<<std::dec<<" uid="<<uid<<" rtti="<<o.rtti;
            if(o.rtti==13){
                auto country=objects.find(o.word(0x34));
                const auto color=colors.find(o.address);
                s<<" player="<<archived_name(o.data,0x1602a,21)
                 <<" IsHuman="<<unsigned(o.data.at(0x1ec))<<" ID="<<int32_t(o.word(0x30))
                 <<" Color="<<(color!=colors.end()&&!color->second.empty()?color->second:"unavailable")
                 <<" HouseType="<<(country==objects.end()?"unavailable":country->second.string(0x64,49))
                 <<" Edge="<<int32_t(o.word(0x577c))<<" Startallies="<<int32_t(o.word(0x1605c))
                 <<" Startspot="<<int32_t(o.word(0x16058))<<" Visionary="<<unsigned(o.data.at(0x240))
                 <<" MapIsClear="<<unsigned(o.data.at(0x241));
            }
            if(o.techno()) {
                auto owner=o.word(0x21c),target=o.word(0x2b4);
                s<<" owner=0x"<<std::hex<<owner<<std::dec;
                auto h=objects.find(owner);
                if(h!=objects.end()&&h->second.rtti==13) {
                    s<<" owner_name="<<archived_name(h->second.data,0x1602a,21)<<" owner_kind="<<(h->second.data.at(0x1ec)?"human":"AI");
                    s<<" owner_index="<<int32_t(h->second.word(0x30));
                    auto country=objects.find(h->second.word(0x34));
                    if(country!=objects.end())s<<" owner_country="<<country->second.string(0x24,24);
                }
                s<<" mission="<<readable::mission(int32_t(o.word(0xac)))<<" queued_mission="<<readable::mission(int32_t(o.word(0xb4)));
                s<<" pos="<<int32_t(o.word(0x9c))<<","<<int32_t(o.word(0xa0))<<","<<int32_t(o.word(0xa4));
                s<<" health="<<int32_t(o.word(0x6c))<<" target=0x"<<std::hex<<target<<std::dec<<" target_type="<<type_name(target);
                s<<" facing_target_raw="<<o.word(0x388)<<" facing_initial_raw="<<o.word(0x38c);
                auto facing=native_facing(o.data,0x388,frame);
                auto turret=native_facing(o.data,0x3a0,frame);
                s<<" facing="<<facing_name(facing)<<" facing_current_raw="<<facing<<" facing256="<<facing256(facing);
                s<<" turret_current_raw="<<turret<<" turret256="<<facing256(turret);
                auto motion=locomotors.find(o.address);
                if(motion!=locomotors.end()) {
                    const auto& v=motion->second;
                    s<<" locomotor=0x"<<std::hex<<v[0]<<std::dec;
                    const char* labels[]={" TrkNum="," TrkInd="," SpdAcc="};
                    for(unsigned k=0;k<3;++k) {
                        s<<labels[k];
                        if(v[1]&(1u<<k))s<<int32_t(v[k+2]);else s<<"unavailable";
                    }
                }
                auto print_xy=[&](const char* label,uint32_t addr){
                    s<<' '<<label<<'=';
                    auto it=coords.find(addr);
                    if(!addr)s<<"None(0,0)";
                    else if(it==coords.end()||!it->second[3])s<<"unavailable";
                    else s<<readable::class_name(it->second[0])<<"("<<int32_t(it->second[1])<<","<<int32_t(it->second[2])<<")";
                };
                print_xy("TarCom",target);
                if(o.rtti==6)print_xy("COORD",o.address);
                else print_xy("NavCom",o.word(0x5a4));
                auto type=objects.find(o.type());
                if(type!=objects.end() && type->second.data.size()>=0xdfc)s<<" type_index="<<int32_t(type->second.word(0xdf8));
                if(o.rtti!=6)s<<" destination=0x"<<std::hex<<o.word(0x5a4)<<std::dec;
                int32_t mission=int32_t(o.word(0xac)),queued=int32_t(o.word(0xb4));
                s<<" sync_mission="<<(mission==-1?queued:mission);
                if(o.rtti==15 && globals.size()==265){
                    double fraction=0;std::memcpy(&fraction,o.data.data()+0x578,8);
                    // Multiplication by 256 is an exact exponent shift. The guard
                    // keeps the x87 invalid-conversion sentinel out of C++ casts.
                    double speed=fraction*256;
                    switch((globals[264]>>10)&3) {
                    case 0:{double lo=std::floor(speed),delta=speed-lo;
                        speed=lo+((delta>0.5 || (delta==0.5 && std::fmod(lo,2)!=0))?1:0);break;}
                    case 1:speed=std::floor(speed);break;
                    case 2:speed=std::ceil(speed);break;
                    default:speed=std::trunc(speed);
                    }
                    s<<" Speed="<<(speed>=-9223372036854775808.0 && speed<9223372036854775808.0?int32_t(int64_t(speed)):0);
                }
                std::ostringstream action;
                action<<"type="<<type_name(o.address)<<" uid="<<uid<<" object=0x"<<std::hex<<o.address
                    <<" owner=0x"<<owner<<std::dec;
                if(h!=objects.end() && h->second.rtti==13)action<<" owner_name="<<archived_name(h->second.data,0x1602a,21);
                action<<" mission="<<readable::mission(mission)<<" queued="<<readable::mission(queued)
                    <<" facing="<<facing_name(facing)<<" target=0x"<<std::hex<<target<<std::dec;
                auto victim=objects.find(target);
                if(victim!=objects.end())action<<" target_type="<<type_name(target)<<" target_uid="<<victim->second.word(0x10);
                if(o.rtti!=6)action<<" destination=0x"<<std::hex<<o.word(0x5a4)<<std::dec;
                behavior_.observe(file,identity,frame,action.str(),{int32_t(o.word(0x9c)),int32_t(o.word(0xa0)),
                    int32_t(o.word(0xa4))},int32_t(o.word(0x6c)));
                if(target)std::fprintf(file,"[Fuck_RE] relation=locked_by frame=%u source=0x%08x source_uid=%u source_type=%s target=0x%08x target_type=%s\r\n",frame,o.address,uid,type_name(o.address).c_str(),target,type_name(target).c_str());
            }
            auto text=s.str();current[identity]=text;auto prev=previous_.find(identity);
            const char* change=prev==previous_.end()?"first_observed":prev->second==text?"unchanged":"state";
            // Full raw bodies, ordered membership and cumulative CRCs remain
            // available for every frame. Repeat the human-readable detail for
            // players and units; print other identical inventory rows only once.
            if(o.techno() || o.rtti==13 || prev==previous_.end() || prev->second!=text)
                std::fprintf(file,"[Fuck_RE] snapshot frame=%u change=%s %s\r\n",frame,change,text.c_str());
        }
        for(const auto& old:previous_)if(!current.count(old.first))
            std::fprintf(file,"[Fuck_RE] no_longer_observed frame=%u object=0x%08x uid=%u\r\n",frame,uint32_t(old.first>>32),uint32_t(old.first));
        behavior_.close_missing(file,frame);
        previous_=std::move(current);
    }
};
}
