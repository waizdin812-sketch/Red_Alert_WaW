#include "Syringe.h"

#include <cstdio>
#include <cstring>

namespace
{
	constexpr DWORD YR_EXE_TIMESTAMP_1001 = 0x3BDF544E;
	constexpr DWORD PLAYER_POINTER_ADDRESS = 0x00A83D4C;
	constexpr DWORD MONEY_OFFSET = 0x30C;
	constexpr int MONEY_VALUE = 10;

	bool IsWritable(const void* address, size_t size)
	{
		MEMORY_BASIC_INFORMATION info = {};
		if(!VirtualQuery(address, &info, sizeof(info)) || info.State != MEM_COMMIT) {
			return false;
		}

		const DWORD protection = info.Protect & 0xFF;
		const bool writable = protection == PAGE_READWRITE
			|| protection == PAGE_WRITECOPY
			|| protection == PAGE_EXECUTE_READWRITE
			|| protection == PAGE_EXECUTE_WRITECOPY;
		if(!writable || (info.Protect & (PAGE_GUARD | PAGE_NOACCESS))) {
			return false;
		}

		const BYTE* const begin = static_cast<const BYTE*>(address);
		const BYTE* const regionEnd = static_cast<const BYTE*>(info.BaseAddress) + info.RegionSize;
		return begin <= regionEnd && size <= static_cast<size_t>(regionEnd - begin);
	}

	void SetMessage(SyringeHandshakeInfo* pInfo, const char* message)
	{
		if(!pInfo->Message || pInfo->cchMessage <= 0) {
			return;
		}

		const size_t capacity = static_cast<size_t>(pInfo->cchMessage);
		const size_t length = std::strlen(message);
		const size_t copyLength = (length < capacity - 1) ? length : capacity - 1;
		std::memcpy(pInfo->Message, message, copyLength);
		pInfo->Message[copyLength] = '\0';
	}
}

// This is the post-game-initialisation call used by the matching Ares source.
// Returning zero tells Syringe to execute its trampoline and then continue.
SYRINGE_HOOK(SmallAres_SetMoney)
{
	UNREFERENCED_PARAMETER(pRegisters);

	// 开局验证弹窗：确认 hook 注入并触发成功
	MessageBoxW(NULL, L"CC你好", L"CC Ares", MB_OK | MB_SETFOREGROUND);

	const DWORD player = *reinterpret_cast<const DWORD*>(PLAYER_POINTER_ADDRESS);

	// 验证日志：写到游戏当前运行目录，方便确认 hook 是否触发、时机是否对
	std::FILE* const log = std::fopen("small_ares_hook.log", "a");
	if(log) {
		std::fprintf(log, "[SmallAres] hook fired, player=0x%08X\n",
			static_cast<unsigned int>(player));
	}

	if(player) {
		int* const money = reinterpret_cast<int*>(player + MONEY_OFFSET);
		if(IsWritable(money, sizeof(*money))) {
			const int oldMoney = *money;
			*money = MONEY_VALUE;
			if(log) {
				std::fprintf(log, "[SmallAres] money @0x%p: old=%d -> new=%d\n",
					static_cast<void*>(money), oldMoney, MONEY_VALUE);
			}
		} else if(log) {
			std::fprintf(log, "[SmallAres] money address not writable\n");
		}
	} else if(log) {
		std::fprintf(log, "[SmallAres] player pointer is NULL, skip\n");
	}

	if(log) {
		std::fclose(log);
	}

	return 0;
}

DECLARE_HOOK(0x52CAE9, SmallAres_SetMoney, 5);

SYRINGE_HANDSHAKE(pInfo)
{
	if(!pInfo) {
		return E_POINTER;
	}

	// Keep the plug-in loadable for the modified 1.001 executable reported by
	// the current syringe.log, while still rejecting unrelated game versions.
	if(pInfo->exeTimestamp != YR_EXE_TIMESTAMP_1001) {
		SetMessage(pInfo, "CC Ares requires Yuri's Revenge 1.001 (gamemd.exe).");
		return S_FALSE;
	}

	SetMessage(pInfo, "Found Yuri's Revenge 1.001 (modified/expanded). Applying CC Ares.");

	return S_OK;
}