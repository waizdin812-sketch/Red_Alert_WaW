#pragma once
#include "HistoryRing.h"
namespace fuckre {
// The value printed by the native report's call to 0x65C780, evaluated on
// archived state. Unlike the engine function this never advances either index
// or replaces a word in the live 250-word random table.
inline uint32_t preview_native_rng(const Bytes& rng) {
    if(rng.size()!=1012)throw std::runtime_error("invalid native RNG size");
    if(rng[0])return 0;
    size_t at=4;auto first=get32(rng,at),second=get32(rng,at);
    if(first>=250||second>=250)throw std::runtime_error("invalid native RNG index");
    at=12+first*4;auto a=get32(rng,at);
    at=12+second*4;return a^get32(rng,at);
}
}
