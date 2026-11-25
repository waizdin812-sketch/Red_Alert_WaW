#pragma once
#include "HistoryRing.h"

namespace fuckre {
class ArchiveWriter {
    FILE* file_;
    const PackedBlock* last_base_=nullptr;
public:
    explicit ArchiveWriter(FILE* file):file_(file) {}
    void write(const Frame& f,bool trigger) {
        if(f.base.get()!=last_base_) {
            std::fputs("[Fuck_RE] BASE3",file_);
            f.base->write(file_);
            last_base_=f.base.get();
        }
        std::fprintf(file_,"[Fuck_RE] %s number=%u raw=%zu issues=%u capture_us=%u read_us=%u",
            trigger?"TRIGGER3":"FRAME3",f.number,f.raw_size,f.issues,f.capture_us,f.read_us);
        f.delta.write(file_);
    }
};
}
