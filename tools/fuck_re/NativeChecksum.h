#pragma once
#include <cstdint>
#include <array>
#include <string>
namespace fuckre {
// Mirrors the first 12 bytes of the engine accumulator. SYNC prints Value,
// not the projected CRC of a padded partial block. Keep pending bytes across
// objects and reset only at the native report's category boundary.
class NativeChecksum {
    uint32_t value_=0,index_=0;
    std::array<unsigned char,4> bytes_{};
    static uint32_t crc(const unsigned char* data,uint32_t initial) {
        static constexpr auto table=[] {
            std::array<uint32_t,256> entries{};
            for(unsigned i=0;i<entries.size();++i) {
                uint32_t entry=i;
                for(unsigned bit=0;bit<8;++bit)
                    entry=(entry>>1)^((entry&1)?0xedb88320u:0u);
                entries[i]=entry;
            }
            return entries;
        }();
        uint32_t v=~initial;
        for(unsigned i=0;i<4;++i)v=table[(v^data[i])&255]^(v>>8);
        return ~v;
    }
    void append(unsigned char value) {
        if(!index_)bytes_.fill(0);
        bytes_[index_++]=value;
        if(index_==4){value_=crc(bytes_.data(),value_);index_=0;}
    }
public:
    void reset(){value_=index_=0;bytes_.fill(0);}
    uint32_t value() const{return value_;}
    uint32_t pending() const{return index_;}
    uint32_t buffer_word() const {
        uint32_t v=0;for(unsigned i=0;i<4;++i)v|=uint32_t(bytes_[i])<<(8*i);return v;
    }
    void add_byte(uint32_t value){append(static_cast<unsigned char>(value));}
    void add_bool(uint32_t value){append((value&255)?1:0);}
    void add_word(uint32_t value) {
        unsigned char data[4];
        for(unsigned i=0;i<4;++i)data[i]=static_cast<unsigned char>(value>>(8*i));
        add_bytes(data,4);
    }
    void add_short(uint32_t value) {
        unsigned char data[]={static_cast<unsigned char>(value),static_cast<unsigned char>(value>>8)};
        add_bytes(data,2);
    }
    void add_string(const std::string& value) {
        add_bytes(reinterpret_cast<const unsigned char*>(value.data()),value.size());
    }
    void add_bytes(const unsigned char* data,size_t size) {
        size_t at=0;
        while(index_ && at<size)append(data[at++]);
        while(size-at>=4){value_=crc(data+at,value_);at+=4;}
        while(at<size)append(data[at++]);
        // 0x4A1DE0 projects a padded final block into EAX without committing
        // it; its padding does remain in the accumulator's partial buffer.
        if(index_) {
            bytes_[index_]=static_cast<unsigned char>(index_);
            for(unsigned i=index_+1;i<4;++i)bytes_[i]=bytes_[0];
        }
    }
};
}
