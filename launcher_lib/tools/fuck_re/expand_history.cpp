// Offline only. Expand schema 3 using the same original schema-2 renderer.
#include "ReadableHistory.h"
#include <fstream>
#include <iostream>
#include <map>
#include <memory>
#include <sstream>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

using namespace fuckre;
struct Header {
    std::map<std::string,std::string> fields;
    explicit Header(const std::string& line) {
        std::istringstream stream(line);
        for(std::string word;stream>>word;) {
            auto i=word.find('=');
            if(i!=std::string::npos)fields.emplace(word.substr(0,i),word.substr(i+1));
        }
    }
    uint32_t number(const char* field,int radix=10) const {
        const auto& s=fields.at(field);
        size_t end=0;
        auto n=std::stoull(s,&end,radix);
        if(end!=s.size() || n>UINT32_MAX)throw std::runtime_error("bad header integer");
        return uint32_t(n);
    }
};
static Bytes read_block(std::istream& in,const Header& h) {
    const auto size=h.number("size"),raw=h.number("block_raw"),codec=h.number("lz4");
    if(codec>1 || (!codec && raw!=size) || (codec && size>=raw))throw std::runtime_error("wrong block header");
    Bytes bytes;
    std::string line;
    const std::string prefix="[Fuck_RE] B64 ";
    while(bytes.size()<size) {
        if(!std::getline(in,line) || line.compare(0,prefix.size(),prefix))throw std::runtime_error("missing base64 block");
        if(!line.empty() && line.back()=='\r')line.pop_back();
        append_base64(line.substr(prefix.size()),bytes);
    }
    if(bytes.size()!=size)throw std::runtime_error("wrong block length");
    return unpack_block(bytes,raw,codec!=0,h.number("hash",16));
}
static void hex_lines(FILE* out,const Bytes& data) {
    constexpr char hex[]="0123456789abcdef";
    char buffer[8193];
    for(size_t i=0;i<data.size();) {
        size_t n=std::min<size_t>(4096,data.size()-i);
        for(size_t j=0;j<n;++j,++i){buffer[2*j]=hex[data[i]>>4];buffer[2*j+1]=hex[data[i]&15];}
        buffer[2*n]=0;
        std::fprintf(out,"[Fuck_RE] DATA %s\r\n",buffer);
    }
}
static void copy_line(FILE* out,const std::string& line,bool newline=true) {
    std::fwrite(line.data(),1,line.size(),out);
    if(newline)std::fputc('\n',out);
}
static bool starts(const std::string& line,const char* prefix){return line.compare(0,std::strlen(prefix),prefix)==0;}

struct Dump {
    Bytes base,previous;
    ReadableHistory readable;
    size_t count=0,complete=0,missing=0,errors=0;
    uint32_t last=0,expected,first_frame,last_frame,trigger_frame;
    bool verified=false,has_base=false,has_trigger=false;

    explicit Dump(const Header& h):expected(h.number("frames")),first_frame(h.number("first")),
        last_frame(h.number("last")),trigger_frame(h.number("trigger")) {}
    void verify(FILE* out) {
        if(verified)return;
        if(expected!=count || (count && last!=last_frame))throw std::runtime_error("incomplete history frame range");
        readable.finish(out);
        std::fprintf(out,"[Fuck_RE] verification complete_crc_consecutive=%zu missing_cumulative_crc=%zu render_errors=%zu\r\n",complete,missing,errors);
        verified=true;
    }
    void frame(std::istream& in,FILE* out,const Header& h,bool trigger) {
        if(!has_base || has_trigger || (!trigger && verified))throw std::runtime_error("frame without base or out of order");
        auto delta=read_block(in,h);
        auto raw=base;
        auto size=h.number("raw"),number=h.number("number"),issues=h.number("issues");
        if(!delta.empty())apply_delta(delta,raw,size);
        size_t at=4;
        if(raw.size()!=size || get32(raw,at)!=number)throw std::runtime_error("wrong frame image");
        if(trigger) {
            if(number!=trigger_frame)throw std::runtime_error("wrong trigger frame");
            verify(out);
            has_trigger=true;
        } else if((count && number<=last) || (!count && number!=first_frame)) {
            throw std::runtime_error("out of order history frame");
        }
        const bool key=trigger || !count;
        static const Bytes empty;
        auto packed=encode(raw,key?empty:previous);
        std::fprintf(out,"[Fuck_RE] %s number=%u key=%u raw=%u packed=%zu issues=%u",
            trigger?"TRIGGER_SNAPSHOT":"FRAME",number,unsigned(key),size,packed.size(),issues);
        if(!trigger)std::fprintf(out," capture_us=%u read_us=%u",h.number("capture_us"),h.number("read_us"));
        std::fputs("\r\n",out);
        hex_lines(out,packed);
        if(trigger) {
            ReadableHistory latest;
            try {
                latest.write(out,raw,issues);
                std::fprintf(out,"[Fuck_RE] TRIGGER_END missing_cumulative_crc=%zu\r\n",latest.missing_checksums());
            } catch(const std::exception& e){std::fprintf(out,"[Fuck_RE] TRIGGER_ERROR %s\r\n",e.what());}
            return;
        }
        try {
            readable.write(out,raw,issues);
            missing+=readable.missing_checksums();
            if(number!=last+1)complete=0;
            complete=(issues || readable.missing_checksums())?0:complete+1;
        } catch(const std::exception& e) {
            ++errors;complete=0;
            std::fprintf(out,"[Fuck_RE] READABLE_ERROR frame=%u message=%s\r\n",number,e.what());
        }
        ++count;last=number;
        previous=std::move(raw);
    }
};
static void expand(std::istream& in,FILE* out) {
    std::unique_ptr<Dump> dump;
    std::string line;
    while(std::getline(in,line)) {
        if(starts(line,"[Fuck_RE] HISTORY_BEGIN ")) {
            if(dump)throw std::runtime_error("unfinished dump before next header");
            Header h(line);
            if(h.fields.at("schema")=="3"){
                dump=std::make_unique<Dump>(h);
                line.replace(line.find("schema=3"),8,"schema=2");
            }
            copy_line(out,line,!in.eof());
        } else if(!dump)copy_line(out,line,!in.eof());
        else if(starts(line,"[Fuck_RE] BASE3 ")) {
            dump->base=read_block(in,Header(line));dump->has_base=true;
        } else if(starts(line,"[Fuck_RE] FRAME3 ") || starts(line,"[Fuck_RE] TRIGGER3 ")) {
            dump->frame(in,out,Header(line),starts(line,"[Fuck_RE] TRIGGER3 "));
        } else if(starts(line,"[Fuck_RE] TRIGGER_ERROR ")) {
            dump->verify(out);dump->has_trigger=true;copy_line(out,line);
        } else if(starts(line,"[Fuck_RE] HISTORY_END ")) {
            if(!dump->has_trigger || Header(line).number("trigger")!=dump->trigger_frame)throw std::runtime_error("missing trigger record");
            dump->verify(out);copy_line(out,line);dump.reset();
        } else if(starts(line,"[Fuck_RE] B64 "))throw std::runtime_error("unexpected block bytes");
        else if(starts(line,"[Fuck_RE] exe_sha256=") && line.find("codec=lz4-base-xor-v1")!=std::string::npos) {
            line.replace(line.find("codec=lz4-base-xor-v1"),std::strlen("codec=lz4-base-xor-v1"),"codec=xor-runs-v1");
            line.replace(line.find("keyframe=shared"),std::strlen("keyframe=shared"),"keyframe=oldest");
            copy_line(out,line);
        } else copy_line(out,line,!in.eof());
        if(std::ferror(out))throw std::runtime_error("output write failed");
    }
    if(dump || in.bad())throw std::runtime_error("truncated history dump");
}
int main(int argc,char** argv) {
    try {
#ifdef _WIN32
        _setmode(_fileno(stdin),_O_BINARY);_setmode(_fileno(stdout),_O_BINARY);
#endif
        std::ios::sync_with_stdio(false);std::cin.tie(nullptr);
        std::setvbuf(stdout,nullptr,_IOFBF,256*1024);
        if(argc>2)throw std::runtime_error("usage: expand_history [DEBUG.txt]");
        if(argc==2) {
            std::ifstream file(argv[1],std::ios::binary);
            if(!file)throw std::runtime_error("cannot open input");
            expand(file,stdout);
        } else expand(std::cin,stdout);
        if(std::fflush(stdout)!=0)return 1;
        return 0;
    } catch(const std::exception& e) {std::fprintf(stderr,"Cannot expand history: %s\n",e.what());return 1;}
}
