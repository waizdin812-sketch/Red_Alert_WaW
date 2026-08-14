#pragma once

#include <windows.h>

// Syringe 传入的寄存器快照。内存布局与 Ares 原版 Syringe.h 完全一致，
// 每个寄存器占 4 字节，ECX 位于偏移 32（this 指针），EAX 位于偏移 36。
struct REGISTERS
{
	DWORD origin;   // +0x00
	DWORD flags;    // +0x04
	DWORD EDI;      // +0x08
	DWORD ESI;      // +0x0C
	DWORD EBP;      // +0x10
	DWORD ESP;      // +0x14
	DWORD EBX;      // +0x18
	DWORD EDX;      // +0x1C
	DWORD ECX;      // +0x20
	DWORD EAX;      // +0x24
};

struct SyringeHandshakeInfo
{
	int cbSize;
	int num_hooks;
	unsigned int checksum;
	DWORD exeFilesize;
	DWORD exeTimestamp;
	unsigned int exeCRC;
	int cchMessage;
	char* Message;
};

struct __declspec(align(16)) hookdecl
{
	unsigned int hookAddr;
	unsigned int hookSize;
	const char* hookName;
};

#pragma section(".syhks00", read, write)

#define SYRINGE_HANDSHAKE(pInfo) \
	extern "C" __declspec(dllexport) HRESULT __cdecl SyringeHandshake(SyringeHandshakeInfo* pInfo)

#define SYRINGE_HOOK(function) \
	extern "C" __declspec(dllexport) DWORD __cdecl function(REGISTERS* pRegisters)

#define DECLARE_HOOK(address, function, size) \
	namespace SyringeData { namespace Hooks { \
	__declspec(allocate(".syhks00")) hookdecl hook_##function = { address, size, #function }; \
	} }