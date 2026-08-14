#include "Syringe.h"

#include <cstdio>
#include <cstring>

namespace
{
	constexpr DWORD YR_EXE_TIMESTAMP_1001 = 0x3BDF544E;
	constexpr DWORD PLAYER_POINTER_ADDRESS = 0x00A83D4C;
	constexpr DWORD CURRENT_FRAME_ADDRESS = 0x00A8ED84;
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

// LogicClass::Update 是所有战场模式共用的逻辑帧入口。
// 每次帧计数回到 0 时只处理一次；非零帧开始的读档不会修改存档资金。
// Returning zero tells Syringe to execute its trampoline and then continue.
SYRINGE_HOOK(SmallAres_SetInitialMoney)
{
	UNREFERENCED_PARAMETER(pRegisters);

	static bool armed = true;
	const int currentFrame = *reinterpret_cast<const int*>(CURRENT_FRAME_ADDRESS);
	if(currentFrame != 0) {
		armed = true;
		return 0;
	}

	const DWORD player = *reinterpret_cast<const DWORD*>(PLAYER_POINTER_ADDRESS);
	if(!armed || !player) {
		return 0;
	}

	int* const money = reinterpret_cast<int*>(player + MONEY_OFFSET);
	if(!IsWritable(money, sizeof(*money))) {
		return 0;
	}

	armed = false;
	const int oldMoney = *money;
	*money = MONEY_VALUE;

	std::FILE* log = nullptr;
	fopen_s(&log, "small_ares_hook.log", "a");
	if(log) {
		std::fprintf(log,
			"[SmallAres] SetInitialMoney frame=%d player=0x%08X money=%d -> %d\n",
			currentFrame, static_cast<unsigned int>(player), oldMoney, *money);
		std::fflush(log);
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

// DECLARE_HOOK(0x6F9E50, SmallAres_TechnoUpdate, 5);

// Original YR 1.001 bytes at 0x55AFB3:
// 8B 15 40 CD AB 00 (mov edx, dword ptr [0xABCD40]).
DECLARE_HOOK(0x55AFB3, SmallAres_SetInitialMoney, 6);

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