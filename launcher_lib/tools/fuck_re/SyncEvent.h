#pragma once
#include "HistoryRing.h"
#include <cstdio>
namespace fuckre {
// Packed EventClass fields printed by both native report entry points.
struct SyncEvent {
    uint32_t type,frame,crc,command_count,delay;
    int32_t id;
    static SyncEvent parse(const Bytes& raw) {
        if(raw.size()!=14)throw std::runtime_error("invalid sync event size");
        size_t at=3;auto frame=get32(raw,at),crc=get32(raw,at);
        return {raw[0],frame,crc,uint32_t(raw[11])|(uint32_t(raw[12])<<8),raw[13],
            raw[2]<128?int32_t(raw[2]):int32_t(raw[2])-256};
    }
    void write(FILE* f) const {
        std::fprintf(f,"[Fuck_RE] OffendingEvent Type=%u Frame=%u ID=%d CRC=%08x CommandCount=%u Delay=%u\r\n",
            type,frame,id,crc,command_count,delay);
    }
};
}
