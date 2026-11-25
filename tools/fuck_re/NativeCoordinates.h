#pragma once
#include <cstdint>
#include <limits>
namespace fuckre {
struct ReportXY {uint32_t rtti=0,x=0,y=0;bool valid=false;};
// Reproduce the X and Y components actually printed by TarCom/NavCom.
// Z from CellClass consults the map height and is not used by either field.
template<class Read,class Type>
ReportXY report_xy(uint32_t address,Read read,Type type,unsigned depth=0) {
    ReportXY out;
    if(!address || depth>=16 || address>0xffffffffu-0x524)return out;
    uint32_t vt=0,getter=0;
    if(!read(address,vt) || !type(vt,out.rtti) || !read(vt+0x48,getter))return out;
    if(getter==0x486840 && out.rtti==11) {
        uint32_t cell;
        if(!read(address+0x24,cell))return out;
        out.x=uint32_t(int16_t(cell))*256+128;out.y=uint32_t(int16_t(cell>>16))*256+128;
    }else {
        if(!read(address+0x9c,out.x)||!read(address+0xa0,out.y))return out;
        if(getter==0x447ac0 && out.rtti==6){
            uint32_t building_type,foundation,width,height;
            if(!read(address+0x520,building_type) || !building_type || building_type>0xffffffffu-0xef4 ||
               !read(building_type+0xef0,foundation) || foundation>=(0xffffffffu-0x819310)/4 ||
               !read(0x8192b8+4*foundation,width) || !read(0x819310+4*foundation,height))return out;
            out.x+=128*(width-1);out.y+=128*(height-1);
        }else if(getter==0x422be0 && out.rtti==4) {
            uint32_t parent;
            if(!read(address+0xcc,parent))return out;
            if(parent){
                auto anchor=report_xy(parent,read,type,depth+1);
                if(!anchor.valid)return out;
                out.x+=anchor.x;out.y+=anchor.y;
            }
        }else if(getter!=0x5f65a0)return out;
    }
    out.valid=true;return out;
}
}
