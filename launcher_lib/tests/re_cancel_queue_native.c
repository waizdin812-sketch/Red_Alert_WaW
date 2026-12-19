/* Controlled x86 execution of EXE359's cancel enqueue block, not the game/UI.
 * The original PE stays read-only. Only copied code and fixture memory execute. */
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned char *image;
static unsigned image_size;
static unsigned char *arena;
static void *mapped(unsigned address) { return arena+address-0x400000; }
static unsigned *value(unsigned address) { return (unsigned *)mapped(address); }
static unsigned char *file_bytes(unsigned va, unsigned count) {
    IMAGE_DOS_HEADER *dos=(IMAGE_DOS_HEADER *)image;
    IMAGE_NT_HEADERS32 *nt=(IMAGE_NT_HEADERS32 *)(image+dos->e_lfanew);
    IMAGE_SECTION_HEADER *sections=IMAGE_FIRST_SECTION(nt);
    unsigned rva=va-nt->OptionalHeader.ImageBase;
    for(unsigned i=0;i<nt->FileHeader.NumberOfSections;i++) {
        IMAGE_SECTION_HEADER *s=sections+i;
        if(rva>=s->VirtualAddress && rva+count<=s->VirtualAddress+s->SizeOfRawData &&
           s->PointerToRawData+rva-s->VirtualAddress+count<=image_size)
            return image+s->PointerToRawData+rva-s->VirtualAddress;
    }
    fputs("Unmapped fixture source bytes\n",stderr);exit(2);
}
static unsigned __stdcall fixture_time(void) { return 1234; }
__declspec(naked) static void invoke_general(unsigned entry,void *packet) {
    __asm {
        push ebp
        mov ebp,esp
        pushfd
        pushad
        sub esp,70h
        mov edi,esp
        mov esi,[ebp+12]
        mov ecx,1bh
        rep movsd
        movsw
        movsb
        mov byte ptr [edi],0
        call dword ptr [ebp+8]
        popad
        popfd
        pop ebp
        ret
    }
}
__declspec(naked) static void invoke(unsigned entry,void *packet) {
    __asm {
        push ebp
        mov ebp,esp
        pushfd
        pushad
        sub esp,0c0h
        mov edi,esp
        xor eax,eax
        mov ecx,30h
        rep stosd
        mov eax,[ebp+12]
        mov edx,[ebp+8]
        call edx
        add esp,0c0h
        popad
        popfd
        pop ebp
        ret
    }
}
__declspec(naked) static void invoke_transfer(unsigned entry,unsigned slot,unsigned delay,void *buffer) {
    __asm {
        push ebp
        mov ebp,esp
        pushfd
        pushad
        sub esp,60h
        mov edi,esp
        xor eax,eax
        mov ecx,18h
        rep stosd
        mov eax,[ebp+12]
        mov ecx,[ebp+16]
        mov ebx,[ebp+20]
        mov edx,[ebp+8]
        push ebp
        xor ebp,ebp
        /* Compensate for this saved EBP: original stack locals remain writable. */
        call edx
        pop ebp
        add esp,60h
        popad
        popfd
        pop ebp
        ret
    }
}
static void exercise_transfer(const char *phase) {
    unsigned counts[]={1,128},heads[]={0,127},tails[]={0,16383},full[]={0,1};
    unsigned char packet[111],buffer[128];
    for(unsigned c=0;c<2;c++)for(unsigned h=0;h<2;h++)
    for(unsigned t=0;t<2;t++)for(unsigned f=0;f<2;f++) {
        for(unsigned i=0;i<111;i++)packet[i]=(unsigned char)(i+1);
        packet[0]=0x10;packet[1]=3;packet[2]=2;
        unsigned old_frame=10;memcpy(packet+3,&old_frame,4);
        unsigned count=counts[c],head=heads[h],tail=tails[t],target_count=full[f]?16384:0;
        *value(0xa802c8)=count;*value(0xa802cc)=head;
        *value(0x8b41f8)=target_count;*value(0x8b4200)=tail;
        *value(0xa8ed84)=100;
        *value(0xa83d4c)=(unsigned)mapped(0xa00000);
        *(signed char *)mapped(0xa00030)=3;
        memcpy(mapped(0xa802d4+head*111),packet,111);
        memset(mapped(0x8b4204+tail*111),0xcc,111);memset(buffer,0xcc,sizeof(buffer));
        invoke_transfer((unsigned)mapped(0x649dfb),head*37,7,buffer);
        packet[1]=2;packet[2]=3;unsigned newframe=107;memcpy(packet+3,&newframe,4);
        int ok=memcmp(mapped(0xa802d4+head*111),packet,111)==0 &&
            *value(0xa802c8)==count-!full[f] && *value(0xa802cc)==((head+!full[f])&127) &&
            *value(0x8b41f8)==target_count+!full[f] && *value(0x8b4200)==((tail+!full[f])&16383) &&
            (full[f] || (memcmp(mapped(0x8b4204+tail*111),packet,111)==0 && memcmp(buffer,packet,111)==0));
        printf("{\"phase\":\"%s\",\"transfer\":true,\"before\":%u,\"head\":%u,\"destination_tail\":%u,\"destination_full\":%s,\"passed\":%s}\n",
            phase,count,head,tail,full[f]?"true":"false",ok?"true":"false");
        if(!ok)exit(4);
    }
    fflush(stdout);
}
static void exercise(const char *phase) {
    unsigned entries[]={0x6ab204,0x6ab236,0x6ab773,0x6ab773,0x6521c0},counts[]={0,127,128},tails[]={0,127};
    unsigned char packet[111];
    for(unsigned e=0;e<5;e++)for(unsigned c=0;c<3;c++)for(unsigned t=0;t<2;t++) {
        for(unsigned i=0;i<111;i++)packet[i]=(unsigned char)(i+1);
        packet[0]=(unsigned char)(e==0?0x2e:e==1?0x10:e==2?0x0e:e==3?0x26:4);packet[1]=0;packet[2]=2;
        memcpy(packet+3,value(0xa8ed84),4);
        unsigned count=counts[c],tail=tails[t],accepted=count<128;
        memset(mapped(0xa802d4),0xcc,128*111);
        *value(0xa802c8)=count;*value(0xa802d0)=tail;
        *value(0xa802cc)=(tail-count)&127;
        if(e==4)invoke_general((unsigned)mapped(entries[e]),packet);
        else invoke((unsigned)mapped(entries[e]),packet);
        unsigned actual=*value(0xa802c8),newtail=*value(0xa802d0);
        int equal=memcmp(mapped(0xa802d4+tail*111),packet,111)==0;
        int ok=actual==count+accepted && newtail==((tail+accepted)&127) && (accepted?equal:!equal);
        printf("{\"phase\":\"%s\",\"entry\":%u,\"before\":%u,\"tail\":%u,\"after\":%u,\"tail_after\":%u,\"accepted\":%s,\"passed\":%s}\n",
            phase,entries[e],count,tail,actual,newtail,accepted?"true":"false",ok?"true":"false");
        if(!ok)exit(3);
        ++*value(0xa8ed84);
    }
    fflush(stdout);
}
int main(int argc,char **argv) {
    if(argc!=2)return 2;
    FILE *f=fopen(argv[1],"rb");if(!f)return 2;
    fseek(f,0,SEEK_END);image_size=(unsigned)ftell(f);rewind(f);
    image=(unsigned char *)malloc(image_size);if(!image)return 2;
    if(fread(image,1,image_size,f)!=image_size)return 2;fclose(f);
    arena=VirtualAlloc(NULL,0x6a0000,MEM_COMMIT|MEM_RESERVE,PAGE_EXECUTE_READWRITE);
    if(!arena)return 2;
    memcpy(mapped(0x6ab204),file_bytes(0x6ab204,0x93),0x93);
    /* Preserve the tested conditional jump; stop its original target at a fixture RET. */
    memcpy(mapped(0x6ab297),file_bytes(0x6ab297,6),6);
    *(unsigned char *)mapped(0x6ab95a)=0xc3;
    memcpy(mapped(0x6ab773),file_bytes(0x6ab773,0x5f),0x5f);
    *(unsigned char *)mapped(0x6ab7d2)=0xc3;
    memcpy(mapped(0x6521c0),file_bytes(0x6521c0,0x6f),0x6f);
    memcpy(mapped(0x649dfb),file_bytes(0x649dfb,0x16e),0x16e);
    *(unsigned char *)mapped(0x649f69)=0xc3;
    *(unsigned char *)mapped(0x649dbc)=0xc3;
    /* Relocate only the listed absolute data operands in the copied blocks.
     * Relative branches retain their byte-for-byte offsets. */
    unsigned targets[]={0xa802c8,0xa802cc,0xa802d0,0xa802d4,0xa802d5,0xa802d6,0xa802d7,
        0xa802db,0xa802df,0xa83a54,0x7e1530,0xa8ed84,0xa83d4c,0x8b41f8,0x8b4200,0x8b4204,0xa70204};
    unsigned starts[]={0x6ab204,0x6ab773,0x6521c0,0x649dfb},lengths[]={0x99,0x5f,0x6f,0x16e};
    for(unsigned b=0;b<4;b++)for(unsigned i=0;i<lengths[b]-3;i++)for(unsigned n=0;n<sizeof(targets)/sizeof(targets[0]);n++)
        if(*(unsigned *)((unsigned char *)mapped(starts[b])+i)==targets[n])
            *(unsigned *)((unsigned char *)mapped(starts[b])+i)=(unsigned)mapped(targets[n]);
    *value(0x7e1530)=(unsigned)fixture_time;
    FlushInstructionCache(GetCurrentProcess(),arena,0x6a0000);
    exercise("baseline");exercise_transfer("baseline");printf("READY %u\n",(unsigned)arena);fflush(stdout);
    char command[32];if(!fgets(command,sizeof(command),stdin))return 2;
    exercise("instrumented");exercise_transfer("instrumented");puts("DONE");fflush(stdout);
    if(!fgets(command,sizeof(command),stdin))return 2;
    return 0;
}
