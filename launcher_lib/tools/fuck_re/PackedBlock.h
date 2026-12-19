#pragma once
#include "vendor/lz4/lz4.h"
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

namespace fuckre {
using Bytes = std::vector<unsigned char>;

inline uint32_t block_hash(const Bytes& bytes) {
    uint32_t h=2166136261u;
    for(auto b:bytes) h=(h^b)*16777619u;
    return h;
}

// Store the exact transport representation while sampling. Each line can be
// appended to a shared DEBUG.txt without introducing binary or NUL bytes.
struct PackedBlock {
    uint32_t raw=0, size=0, hash=2166136261u;
    bool lz4=false;
    std::string text;

    static PackedBlock pack(const Bytes& data) {
        if(data.size()>UINT32_MAX) throw std::length_error("oversize block");
        PackedBlock result;
        result.raw=static_cast<uint32_t>(data.size());
        if(data.empty()) return result;
        Bytes compressed;
        if(data.size()<=LZ4_MAX_INPUT_SIZE) {
            compressed.resize(LZ4_compressBound(static_cast<int>(data.size())));
            int n=LZ4_compress_default(reinterpret_cast<const char*>(data.data()),
                reinterpret_cast<char*>(compressed.data()),int(data.size()),int(compressed.size()));
            if(n>0 && size_t(n)<data.size()) {compressed.resize(n);result.lz4=true;}
        }
        const auto& bytes=result.lz4?compressed:data;
        result.size=static_cast<uint32_t>(bytes.size());
        result.hash=block_hash(bytes);
        static constexpr char alphabet[]="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
        result.text.reserve((bytes.size()+2)/3*4+(bytes.size()/3072+1)*16);
        for(size_t at=0;at<bytes.size();) {
            result.text+="[Fuck_RE] B64 ";
            const size_t end=std::min(bytes.size(),at+3072);
            while(at<end) {
                const size_t n=end-at;
                uint32_t v=uint32_t(bytes[at++])<<16;
                if(n>1)v|=uint32_t(bytes[at++])<<8;
                if(n>2)v|=bytes[at++];
                result.text+=alphabet[v>>18];
                result.text+=alphabet[(v>>12)&63];
                result.text+=n>1?alphabet[(v>>6)&63]:'=';
                result.text+=n>2?alphabet[v&63]:'=';
            }
            result.text+="\r\n";
        }
        return result;
    }

    void write(FILE* file) const {
        std::fprintf(file," block_raw=%u size=%u lz4=%u hash=%08x\r\n",raw,size,unsigned(lz4),hash);
        if(!text.empty())std::fwrite(text.data(),1,text.size(),file);
    }
};

// Validate compressed bytes before decompression. Also used by the offline
// reader, which obtains the bytes one line at a time.
inline Bytes unpack_block(const Bytes& bytes,uint32_t raw,bool compressed,uint32_t hash) {
    if(block_hash(bytes)!=hash)throw std::runtime_error("history block checksum mismatch");
    if(!compressed) {
        if(bytes.size()!=raw)throw std::runtime_error("wrong literal block size");
        return bytes;
    }
    if(!raw || raw>LZ4_MAX_INPUT_SIZE || bytes.empty() || bytes.size()>=raw ||
       raw>uint64_t(bytes.size())*255+16)throw std::runtime_error("invalid LZ4 lengths");
    Bytes out(raw);
    int n=LZ4_decompress_safe(reinterpret_cast<const char*>(bytes.data()),
        reinterpret_cast<char*>(out.data()),int(bytes.size()),int(raw));
    if(n!=int(raw))throw std::runtime_error("invalid LZ4 history block");
    return out;
}
inline void append_base64(const std::string& input,Bytes& bytes) {
    if(input.empty() || input.size()>4096 || input.size()%4)throw std::runtime_error("invalid base64 line length");
    auto digit=[](char c)->uint32_t {
        if(c>='A'&&c<='Z')return c-'A';
        if(c>='a'&&c<='z')return c-'a'+26;
        if(c>='0'&&c<='9')return c-'0'+52;
        if(c=='+')return 62;
        if(c=='/')return 63;
        throw std::runtime_error("invalid base64 digit");
    };
    for(size_t i=0;i<input.size();i+=4) {
        const bool c=input[i+2]!='=',d=input[i+3]!='=';
        if((!c&&d) || ((!c||!d) && i+4!=input.size()))throw std::runtime_error("invalid base64 padding");
        uint32_t v=(digit(input[i])<<18)|(digit(input[i+1])<<12);
        if(c)v|=digit(input[i+2])<<6;
        if(d)v|=digit(input[i+3]);
        bytes.push_back(uint8_t(v>>16));
        if(c)bytes.push_back(uint8_t(v>>8));
        if(d)bytes.push_back(uint8_t(v));
    }
}
}
