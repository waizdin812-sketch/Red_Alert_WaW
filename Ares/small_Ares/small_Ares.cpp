#include "Syringe.h"

#include <cstdio>
#include <cstring>

namespace
{
	constexpr DWORD YR_EXE_TIMESTAMP_1001 = 0x3BDF544E;
	constexpr DWORD PLAYER_POINTER_ADDRESS = 0x00A83D4C;
	constexpr DWORD MONEY_OFFSET = 0x30C;
	constexpr int MONEY_VALUE = 10;

	// —— 功能 9：强制显形 ——
	// TechnoClass::CloakState（隐身状态，枚举/4 字节）。
	// 偏移依据：单位对象中 Owner(玩家指针) 位于 +0x21C（已在 jizhiduqu3.py 中验证），
	// CloakState 紧随 Owner 之后，故为 +0x220。清零即可强制取消隐身。
	constexpr DWORD CLOAK_STATE_OFFSET = 0x220;

	// —— 功能 10：修改速度 ——
	// FootClass::SpeedMultiplier（速度倍率，double）。
	// 偏移依据：YRpp FootClass.h 中 unused_574(+0x574)、SpeedPercentage(+0x578)、
	// SpeedMultiplier(+0x580) 的命名即为其对象内偏移。
	constexpr DWORD SPEED_MULTIPLIER_OFFSET = 0x580;
	constexpr double SPEED_MULTIPLIER_VALUE = 2.0;  // 2 倍速，验证用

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

// 每帧单位更新：实现功能 9（强制显形）和功能 10（修改速度）。
// hook 点是 TechnoClass::Update 入口，ECX = 当前单位 this 指针。
SYRINGE_HOOK(SmallAres_TechnoUpdate)
{
	// ECX = TechnoClass* this（当前正在更新的单位指针）
	const DWORD unit = pRegisters->ECX;
	if(unit) {
		// 功能 9：强制显形 —— 清零隐身状态
		*reinterpret_cast<DWORD*>(unit + CLOAK_STATE_OFFSET) = 0;

		// 功能 10：修改速度 —— 设置速度倍率为固定值
		*reinterpret_cast<double*>(unit + SPEED_MULTIPLIER_OFFSET) = SPEED_MULTIPLIER_VALUE;
	}

	return 0;  // 返回 0 让 Syringe 执行原函数
}

DECLARE_HOOK(0x6F9E50, SmallAres_TechnoUpdate, 5);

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