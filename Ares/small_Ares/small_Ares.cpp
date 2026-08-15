#include "Syringe.h"

#include <objidl.h>

#include <InfantryClass.h>
#include <InfantryTypeClass.h>
#include <TechnoClass.h>

#include <cstdio>
#include <cstring>
#include <windows.h>

namespace
{
	constexpr DWORD YR_EXE_TIMESTAMP_1001 = 0x3BDF544E;
	constexpr DWORD PLAYER_POINTER_ADDRESS = 0x00A83D4C;
	constexpr DWORD CURRENT_FRAME_ADDRESS = 0x00A8ED84;
	constexpr DWORD MONEY_OFFSET = 0x30C;
	constexpr int MONEY_VALUE = 888888;
	constexpr size_t TECHNO_OWNER_OFFSET = 0x21C;
	constexpr size_t TECHNO_TYPE_OFFSETS[] = { 0x6C4, 0x6C8 };
	constexpr size_t TECHNO_TYPE_ID_OFFSET = 0x24;
	constexpr size_t TECHNO_TYPE_ID_CAPACITY = 0x18;
	constexpr size_t TECHNO_TYPE_NAME_OFFSET = 0x64;
	constexpr size_t TECHNO_TYPE_NAME_CAPACITY = 0x31;
	constexpr DWORD FACTORY_COMPLETED_PRODUCTION_ADDRESS = 0x004CA1A0;
	constexpr DWORD UNIT_FROM_FACTORY_CONTINUE_ADDRESS = 0x004FB650;
	constexpr DWORD INFANTRY_TYPE_ARRAY_ADDRESS = 0x00A8E348;
	constexpr int BFRT_PASSENGER_COUNT = 4;

	bool IsReadable(const void* address, size_t size)
	{
		MEMORY_BASIC_INFORMATION info = {};
		if(!VirtualQuery(address, &info, sizeof(info)) || info.State != MEM_COMMIT) {
			return false;
		}

		const DWORD protection = info.Protect & 0xFF;
		const bool readable = protection == PAGE_READONLY
			|| protection == PAGE_READWRITE
			|| protection == PAGE_WRITECOPY
			|| protection == PAGE_EXECUTE_READ
			|| protection == PAGE_EXECUTE_READWRITE
			|| protection == PAGE_EXECUTE_WRITECOPY;
		if(!readable || (info.Protect & (PAGE_GUARD | PAGE_NOACCESS))) {
			return false;
		}

		const BYTE* const begin = static_cast<const BYTE*>(address);
		const BYTE* const end = static_cast<const BYTE*>(info.BaseAddress) + info.RegionSize;
		return begin <= end && size <= static_cast<size_t>(end - begin);
	}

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
		const BYTE* const end = static_cast<const BYTE*>(info.BaseAddress) + info.RegionSize;
		return begin <= end && size <= static_cast<size_t>(end - begin);
	}

	bool IsNullTerminated(const char* text, size_t capacity)
	{
		return std::memchr(text, '\0', capacity) != nullptr;
	}

	InfantryTypeClass* FindInfantryType_simple_fortress_e1(const char* id)
	{
		auto* const types = reinterpret_cast<DynamicVectorClass<InfantryTypeClass*>*>(
			INFANTRY_TYPE_ARRAY_ADDRESS);
		if(!IsReadable(types, sizeof(*types)) || types->Count <= 0 || types->Count > types->Capacity
			|| !types->Items
			|| !IsReadable(types->Items, static_cast<size_t>(types->Count) * sizeof(types->Items[0]))) {
			return nullptr;
		}

		for(int index = 0; index < types->Count; ++index) {
			auto* const type = types->Items[index];
			if(type && IsReadable(type, sizeof(DWORD) + TECHNO_TYPE_ID_CAPACITY)
				&& IsNullTerminated(type->ID, TECHNO_TYPE_ID_CAPACITY)
				&& _stricmp(type->ID, id) == 0) {
				return type;
			}
		}

		return nullptr;
	}

	const void* GetTechnoType(DWORD techno)
	{
		for(const size_t offset : TECHNO_TYPE_OFFSETS) {
			const DWORD* const type = reinterpret_cast<const DWORD*>(techno + offset);
			if(!IsReadable(type, sizeof(*type)) || !*type) {
				continue;
			}

			const char* const id = reinterpret_cast<const char*>(*type) + TECHNO_TYPE_ID_OFFSET;
			if(IsReadable(id, TECHNO_TYPE_ID_CAPACITY)
				&& IsNullTerminated(id, TECHNO_TYPE_ID_CAPACITY)) {
				return reinterpret_cast<const void*>(*type);
			}
		}

		return nullptr;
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

	void LogProducedUnit(DWORD frame, DWORD techno, const char* id, const char* name)
	{
		std::FILE* log = nullptr;
		fopen_s(&log, "small_ares_hook.log", "a");
		if(log) {
			std::fprintf(log,
				"[SmallAres] UnitProduced frame=%u id=%s name=%s techno=0x%08X\n",
				static_cast<unsigned int>(frame), id, name,
				static_cast<unsigned int>(techno));
			std::fflush(log);
			std::fclose(log);
		}
	}

	void LogProducedUnitProbe(DWORD frame, DWORD techno, DWORD factory, DWORD player,
		DWORD owner, const void* type, const char* result)
	{
		std::FILE* log = nullptr;
		fopen_s(&log, "small_ares_hook.log", "a");
		if(log) {
			std::fprintf(log,
				"[SmallAres] UnitProducedProbe frame=%u techno=0x%08X factory=0x%08X "
				"player=0x%08X owner=0x%08X type=0x%08X result=%s\n",
				static_cast<unsigned int>(frame), static_cast<unsigned int>(techno),
				static_cast<unsigned int>(factory), static_cast<unsigned int>(player),
				static_cast<unsigned int>(owner),
				static_cast<unsigned int>(reinterpret_cast<DWORD>(type)), result);
			std::fflush(log);
			std::fclose(log);
		}
	}

	DWORD CurrentFrame()
	{
		return IsReadable(reinterpret_cast<const void*>(CURRENT_FRAME_ADDRESS), sizeof(DWORD))
			? *reinterpret_cast<const DWORD*>(CURRENT_FRAME_ADDRESS) : 0;
	}

	bool CompleteFactoryProduction(DWORD factory)
	{
		if(!factory || !IsReadable(reinterpret_cast<const void*>(factory), sizeof(DWORD))) {
			return false;
		}

		using CompletedProduction = bool (__thiscall*)(void*);
		return reinterpret_cast<CompletedProduction>(FACTORY_COMPLETED_PRODUCTION_ADDRESS)(
			reinterpret_cast<void*>(factory));
	}

	void LoadPassengers_simple_fortress_e1(DWORD techno, DWORD frame)
	{
		if(!techno || !IsReadable(reinterpret_cast<const void*>(techno), sizeof(DWORD))) {
			return;
		}

		auto* const pTransport = reinterpret_cast<TechnoClass*>(techno);
		auto* const pTransportType = pTransport->GetTechnoType();
		const void* const pType = GetTechnoType(techno);
		if(!pTransportType || !pType || !IsReadable(pType, TECHNO_TYPE_ID_OFFSET + TECHNO_TYPE_ID_CAPACITY)) {
			return;
		}

		const char* const id = reinterpret_cast<const char*>(pType) + TECHNO_TYPE_ID_OFFSET;
		if(!IsNullTerminated(id, TECHNO_TYPE_ID_CAPACITY) || _stricmp(id, "BFRT") != 0) {
			return;
		}

		auto* const pInfantryType = FindInfantryType_simple_fortress_e1("E1");
		int loaded = 0;
		const char* result = "loaded";
		if(!pInfantryType) {
			result = "missing-E1";
		} else {
			const TechnoTypeClass* const pPassengerType = pInfantryType;
			const int passengerSize = static_cast<int>(pPassengerType->Size);
			for(; loaded < BFRT_PASSENGER_COUNT; ++loaded) {
				if(passengerSize > pTransportType->SizeLimit
					|| pTransport->Passengers.NumPassengers >= pTransportType->Passengers) {
					result = "capacity-exceeded";
					break;
				}

				auto* const pPassenger = static_cast<InfantryClass*>(pInfantryType->CreateObject(pTransport->Owner));
				if(!pPassenger) {
					result = "create-failed";
					break;
				}

				pPassenger->SetLocation(pTransport->Location);
				pPassenger->Remove();
				pTransport->AddPassenger(pPassenger);
				pPassenger->Transporter = pTransport;
				if(pTransportType->OpenTopped) {
					pTransport->EnteredOpenTopped(pPassenger);
				}
			}
		}

		std::FILE* log = nullptr;
		fopen_s(&log, "small_ares_hook.log", "a");
		if(log) {
			std::fprintf(log,
				"[SmallAres] BFRTPassengers frame=%u techno=0x%08X loaded=%d/%d slots=%d/%d passengerSize=%d sizeLimit=%.2f result=%s\n",
				static_cast<unsigned int>(frame), static_cast<unsigned int>(techno),
				loaded, BFRT_PASSENGER_COUNT, pTransport->Passengers.NumPassengers,
				pTransportType->Passengers,
				pInfantryType ? static_cast<int>(static_cast<const TechnoTypeClass*>(pInfantryType)->Size) : -1,
				pTransportType->SizeLimit, result);
			std::fflush(log);
			std::fclose(log);
		}
	}
}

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

SYRINGE_HOOK(SmallAres_UnitProduced)
{
	const DWORD techno = pRegisters->ESI;
	const DWORD factory = pRegisters->EBX;
	const DWORD frame = CurrentFrame();
	const DWORD player = IsReadable(reinterpret_cast<const void*>(PLAYER_POINTER_ADDRESS), sizeof(DWORD))
		? *reinterpret_cast<const DWORD*>(PLAYER_POINTER_ADDRESS) : 0;
	DWORD ownerValue = 0;
	const void* type = nullptr;
	const char* result = "invalid-techno";

	if(techno && IsReadable(reinterpret_cast<const void*>(techno), sizeof(DWORD))) {
		const DWORD* const owner = reinterpret_cast<const DWORD*>(techno + TECHNO_OWNER_OFFSET);
		if(!IsReadable(owner, sizeof(*owner))) {
			result = "unreadable-owner";
		} else {
			ownerValue = *owner;
			if(!player) {
				result = "missing-player";
			} else if(ownerValue != player) {
				result = "not-local-player";
			} else {
				type = GetTechnoType(techno);
				result = "unrecognized-type";
			if(type && IsReadable(type, TECHNO_TYPE_NAME_OFFSET + TECHNO_TYPE_NAME_CAPACITY)) {
				const char* const id = reinterpret_cast<const char*>(type) + TECHNO_TYPE_ID_OFFSET;
				const char* const name = reinterpret_cast<const char*>(type) + TECHNO_TYPE_NAME_OFFSET;
				if(IsNullTerminated(id, TECHNO_TYPE_ID_CAPACITY)
					&& IsNullTerminated(name, TECHNO_TYPE_NAME_CAPACITY)) {
					LogProducedUnit(frame, techno, id, name);
					result = "logged";
				} else {
					result = "unterminated-type-text";
				}
			} else if(type) {
				result = "unreadable-type";
			}
			}
		}
	}

	LogProducedUnitProbe(frame, techno, factory, player, ownerValue, type, result);
	CompleteFactoryProduction(factory);
	if(ownerValue == player) {
		LoadPassengers_simple_fortress_e1(techno, frame);
	}
	return UNIT_FROM_FACTORY_CONTINUE_ADDRESS;
}

DECLARE_HOOK(0x4FB64B, SmallAres_UnitProduced, 5);
DECLARE_HOOK(0x55AFB3, SmallAres_SetInitialMoney, 6);

SYRINGE_HANDSHAKE(pInfo)
{
	if(!pInfo) {
		return E_POINTER;
	}

	if(pInfo->exeTimestamp != YR_EXE_TIMESTAMP_1001) {
		SetMessage(pInfo, "CC Ares requires Yuri's Revenge 1.001 (gamemd.exe).");
		return S_FALSE;
	}

	SetMessage(pInfo, "Found Yuri's Revenge 1.001 (modified/expanded). Applying CC Ares.");
	return S_OK;
}