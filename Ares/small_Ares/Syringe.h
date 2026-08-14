#pragma once

#include <windows.h>

// Syringe passes a pointer to its saved register frame to every hook handler.
// The hook does not inspect it, but the parameter is required by the ABI.
struct REGISTERS;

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