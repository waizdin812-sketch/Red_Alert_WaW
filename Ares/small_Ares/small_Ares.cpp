#include "Syringe.h"

#include <objidl.h>

#include <InfantryClass.h>
#include <InfantryTypeClass.h>
#include <FactoryClass.h>
#include <TechnoClass.h>
#include <CCINIClass.h>

#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <cstdlib>
#include <windows.h>

// Match YRpp/StaticInits.cpp without linking the complete Ares static-init unit.
CCINIClass*& CCINIClass::INI_Rules = *reinterpret_cast<CCINIClass**>(0x00887048);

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
	constexpr DWORD UNIT_FROM_FACTORY_CONTINUATION_ADDRESS = 0x004FB650;
	constexpr DWORD INFANTRY_TYPE_ARRAY_ADDRESS = 0x00A8E348;
	constexpr DWORD INI_GET_SECTION_ADDRESS = 0x00526810;
	constexpr DWORD INI_READ_STRING_ADDRESS = 0x00528A10;
	constexpr DWORD INI_READ_INTEGER_ADDRESS = 0x005276D0;
	constexpr DWORD CCINI_VTABLE_ADDRESS = 0x007E1AF4;
	constexpr int BFRT_PASSENGER_COUNT = 4;
	constexpr DWORD GAME_SEED_ADDRESS = 0x00A8ED94;
	constexpr DWORD GAME_SEED_OVERRIDE_ADDRESS = 0x00A8ED98;
	constexpr DWORD SCENARIO_INSTANCE_ADDRESS = 0x00A8B230;
	constexpr DWORD GLOBAL_RANDOMIZER_ADDRESS = 0x00886B88;
	constexpr size_t SCENARIO_RANDOM_OFFSET = 0x218;
	constexpr size_t RANDOMIZER_SIZE = 0x3F4;
	struct DeterministicRngConfig
	{
		bool loaded;
		bool enabled;
		DWORD seed;
	};

	DeterministicRngConfig g_deterministicRng = {};

	struct RandomizerView
	{
		BYTE disabled;
		BYTE padding[3];
		int next1;
		int next2;
		DWORD table[250];
	};

	static_assert(sizeof(RandomizerView) == RANDOMIZER_SIZE,
		"Randomizer layout must match the game executable");

	struct IniAutoLoadEntry
	{
		char transporter[0x20];
		char passenger[0x20];
		int count;
	};

	IniAutoLoadEntry g_iniAutoLoadEntries[32] = {};
	int g_iniAutoLoadEntryCount = 0;
	bool g_iniAutoLoadLoaded = false;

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

	void LogAutoLoad(const char* format, ...)
	{
		std::FILE* log = nullptr;
		fopen_s(&log, "small_ares_hook.log", "a");
		if(!log) {
			return;
		}

		std::fputs("[SmallAres] AutoLoad ", log);
		va_list arguments;
		va_start(arguments, format);
		std::vfprintf(log, format, arguments);
		va_end(arguments);
		std::fputc('\n', log);
		std::fflush(log);
		std::fclose(log);
	}

	INIClass::INISection* GetIniSection(CCINIClass* ini, const char* section)
	{
		using Function = INIClass::INISection* (__thiscall*)(CCINIClass*, const char*);
		return reinterpret_cast<Function>(INI_GET_SECTION_ADDRESS)(ini, section);
	}

	void LogBfrtIniSection()
	{
		constexpr int entryLimit = 256;
		constexpr size_t textLimit = 1024;
		CCINIClass* const ini = CCINIClass::INI_Rules;
		if(!ini || !IsReadable(ini, sizeof(*ini))) {
			LogAutoLoad("RulesIniSection section=BFRT unavailable ini=0x%08X",
				reinterpret_cast<DWORD>(ini));
			return;
		}

		INIClass::INISection* const section = GetIniSection(ini, "BFRT");
		if(!section || !IsReadable(section, sizeof(*section))) {
			LogAutoLoad("RulesIniSection section=BFRT not-found sectionPtr=0x%08X",
				reinterpret_cast<DWORD>(section));
			return;
		}

		LogAutoLoad("RulesIniSection begin section=BFRT ini=0x%08X", reinterpret_cast<DWORD>(ini));
		LogAutoLoad("RulesIniSection text=[BFRT]");
		int count = 0;
		GenericNode* entryNode = section->Entries.First.Next;
		const GenericNode* const entryEnd = &section->Entries.Last;
		while(entryNode && entryNode != entryEnd && count < entryLimit) {
			if(!IsReadable(entryNode, sizeof(INIClass::INIEntry))) {
				LogAutoLoad("RulesIniSection stopped unreadable-entry-node=0x%08X",
					reinterpret_cast<DWORD>(entryNode));
				return;
			}

			INIClass::INIEntry* const entry = reinterpret_cast<INIClass::INIEntry*>(entryNode);
			if(!entry->Key || !entry->Value
				|| !IsReadable(entry->Key, 1) || !IsReadable(entry->Value, 1)
				|| !IsNullTerminated(entry->Key, textLimit)
				|| !IsNullTerminated(entry->Value, textLimit)) {
				LogAutoLoad("RulesIniSection stopped invalid-entry-text node=0x%08X",
					reinterpret_cast<DWORD>(entryNode));
				return;
			}

			LogAutoLoad("RulesIniSection text=%s=%s", entry->Key, entry->Value);
			++count;
			entryNode = entryNode->Next;
		}
		LogAutoLoad("RulesIniSection end section=BFRT entries=%d truncated=%d",
			count, entryNode && entryNode != entryEnd ? 1 : 0);
	}

	int ReadIniString(CCINIClass* ini, const char* section, const char* key,
		const char* defaultValue, char* buffer, size_t bufferSize)
	{
		using Function = int (__thiscall*)(CCINIClass*, const char*, const char*,
			const char*, char*, size_t);
		return reinterpret_cast<Function>(INI_READ_STRING_ADDRESS)(
			ini, section, key, defaultValue, buffer, bufferSize);
	}

	int ReadIniInteger(CCINIClass* ini, const char* section, const char* key, int defaultValue)
	{
		using Function = int (__thiscall*)(CCINIClass*, const char*, const char*, int);
		return reinterpret_cast<Function>(INI_READ_INTEGER_ADDRESS)(ini, section, key, defaultValue);
	}

	char* TrimIniToken(char* text)
	{
		while(*text == ' ' || *text == '\t') {
			++text;
		}

		char* end = text + std::strlen(text);
		while(end > text && (end[-1] == ' ' || end[-1] == '\t')) {
			--end;
		}
		*end = '\0';
		return text;
	}

	bool ParseIniBool(const char* value)
	{
		return _stricmp(value, "yes") == 0
			|| _stricmp(value, "true") == 0
			|| _stricmp(value, "on") == 0
			|| std::strcmp(value, "1") == 0;
	}

	DWORD ParseIniDword(const char* value, DWORD fallback)
	{
		if(!value || !*value) {
			return fallback;
		}

		char* end = nullptr;
		const unsigned long parsed = std::strtoul(value, &end, 0);
		if(end == value || *end != '\0') {
			return fallback;
		}
		return static_cast<DWORD>(parsed);
	}

	bool GetSpawnIniPath(char (&path)[MAX_PATH])
	{
		const DWORD length = GetModuleFileNameA(nullptr, path, MAX_PATH);
		if(length == 0 || length >= MAX_PATH) {
			path[0] = '\0';
			return false;
		}

		char* const slash = std::strrchr(path, '\\');
		if(!slash) {
			path[0] = '\0';
			return false;
		}

		static const char fileName[] = "spawn.ini";
		const size_t directoryLength = static_cast<size_t>(slash + 1 - path);
		if(directoryLength + sizeof(fileName) > MAX_PATH) {
			path[0] = '\0';
			return false;
		}
		std::memcpy(path + directoryLength, fileName, sizeof(fileName));
		return true;
	}

	void LoadDeterministicRngConfig()
	{
		if(g_deterministicRng.loaded) {
			return;
		}
		g_deterministicRng.loaded = true;
		g_deterministicRng.enabled = false;
		g_deterministicRng.seed = *reinterpret_cast<DWORD*>(GAME_SEED_ADDRESS);
		char spawnIniPath[MAX_PATH] = {};
		if(!GetSpawnIniPath(spawnIniPath)) {
			return;
		}

		char enabled[32] = {};
		GetPrivateProfileStringA("Settings", "DeterministicRNG", "No",
			enabled, sizeof(enabled), spawnIniPath);
		if(!ParseIniBool(TrimIniToken(enabled))) {
			return;
		}

		char seedText[64] = {};
		GetPrivateProfileStringA("Settings", "DeterministicRNGSeed", "",
			seedText, sizeof(seedText), spawnIniPath);
		if(!seedText[0]) {
			GetPrivateProfileStringA("Settings", "Seed", "",
				seedText, sizeof(seedText), spawnIniPath);
		}
		g_deterministicRng.seed = ParseIniDword(TrimIniToken(seedText), g_deterministicRng.seed);
		// The game treats zero as "no override", so reserve it for the engine's
		// sentinel and map an explicitly configured zero to a stable non-zero seed.
		if(g_deterministicRng.seed == 0) {
			g_deterministicRng.seed = 1;
		}

		g_deterministicRng.enabled = true;

		std::FILE* log = nullptr;
		fopen_s(&log, "small_ares_hook.log", "a");
		if(log) {
			std::fprintf(log,
				"[SmallAres] DeterministicRNG enabled seed=%lu\n",
				static_cast<unsigned long>(g_deterministicRng.seed));
			std::fflush(log);
			std::fclose(log);
		}
	}

	DWORD HashRandomizerState(const RandomizerView* randomizer)
	{
		if(!IsReadable(randomizer, sizeof(*randomizer))) {
			return 0;
		}

		DWORD hash = 2166136261u;
		auto mixByte = [&hash](BYTE value) {
			hash ^= value;
			hash *= 16777619u;
		};
		auto mixDword = [&mixByte](DWORD value) {
			mixByte(static_cast<BYTE>(value));
			mixByte(static_cast<BYTE>(value >> 8));
			mixByte(static_cast<BYTE>(value >> 16));
			mixByte(static_cast<BYTE>(value >> 24));
		};

		// The three alignment bytes are not semantic RNG state and may contain
		// unrelated allocator data, so intentionally exclude them.
		mixByte(randomizer->disabled);
		mixDword(static_cast<DWORD>(randomizer->next1));
		mixDword(static_cast<DWORD>(randomizer->next2));
		for(size_t index = 0; index < 250; ++index) {
			mixDword(randomizer->table[index]);
		}
		return hash;
	}

	void LogDeterministicRngCheckpoint(int currentFrame)
	{
		if(!g_deterministicRng.enabled) {
			return;
		}

		static const int checkpoints[] = { 0, 60, 300, 900 };
		static size_t nextCheckpoint = 0;
		if(nextCheckpoint >= _countof(checkpoints)
			|| currentFrame < checkpoints[nextCheckpoint]) {
			return;
		}

		const DWORD scenarioAddress = *reinterpret_cast<const DWORD*>(SCENARIO_INSTANCE_ADDRESS);
		const auto* const scenarioRandom = scenarioAddress
			? reinterpret_cast<const RandomizerView*>(scenarioAddress + SCENARIO_RANDOM_OFFSET)
			: nullptr;
		const auto* const globalRandom =
			reinterpret_cast<const RandomizerView*>(GLOBAL_RANDOMIZER_ADDRESS);
		const DWORD scenarioHash = HashRandomizerState(scenarioRandom);
		const DWORD globalHash = HashRandomizerState(globalRandom);

		std::FILE* log = nullptr;
		fopen_s(&log, "small_ares_hook.log", "a");
		if(log) {
			std::fprintf(log,
				"[SmallAres] DeterministicRNG checkpoint pid=%lu frame=%d scenario=%08lX global=%08lX\n",
				static_cast<unsigned long>(GetCurrentProcessId()), currentFrame,
				static_cast<unsigned long>(scenarioHash),
				static_cast<unsigned long>(globalHash));
			std::fflush(log);
			std::fclose(log);
		}
		++nextCheckpoint;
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

	void LoadPassengers_ini_config(CCINIClass* ini)
	{
		if(g_iniAutoLoadLoaded || !ini) {
			LogAutoLoad("config skip loaded=%d ini=0x%08X entries=%d",
				g_iniAutoLoadLoaded ? 1 : 0, reinterpret_cast<DWORD>(ini), g_iniAutoLoadEntryCount);
			return;
		}
		LogAutoLoad("config begin ini=0x%08X", reinterpret_cast<DWORD>(ini));
		g_iniAutoLoadLoaded = true;
		g_iniAutoLoadEntryCount = 0;
		for(int index = 0; index < 32; ++index) {
			char section[32] = {};
			char key[32] = {};
			char value[0x80] = {};
			sprintf_s(section, "AutoLoad%d", index);
			LogAutoLoad("ini ReadString begin section=%s key=Transporter ini=0x%08X",
				section, reinterpret_cast<DWORD>(ini));
			const int transporterRead = ReadIniString(ini, section, "Transporter", "", value, sizeof(value));
			LogAutoLoad("ini ReadString end section=%s key=Transporter result=%d value=%s",
				section, transporterRead, value);
			if(!transporterRead || !value[0]) {
				break;
			}
			strncpy_s(g_iniAutoLoadEntries[g_iniAutoLoadEntryCount].transporter, value, _TRUNCATE);
			LogAutoLoad("ini ReadString begin section=%s key=Passenger ini=0x%08X",
				section, reinterpret_cast<DWORD>(ini));
			const int passengerRead = ReadIniString(ini, section, "Passenger", "", value, sizeof(value));
			LogAutoLoad("ini ReadString end section=%s key=Passenger result=%d value=%s",
				section, passengerRead, value);
			if(!passengerRead || !value[0]) {
				continue;
			}
			strncpy_s(g_iniAutoLoadEntries[g_iniAutoLoadEntryCount].passenger, value, _TRUNCATE);
			LogAutoLoad("ini ReadInteger begin section=%s key=Count ini=0x%08X",
				section, reinterpret_cast<DWORD>(ini));
			const int count = ReadIniInteger(ini, section, "Count", 0);
			LogAutoLoad("ini ReadInteger end section=%s key=Count result=%d", section, count);
			if(count > 0) {
				g_iniAutoLoadEntries[g_iniAutoLoadEntryCount].count = count > 32 ? 32 : count;
				++g_iniAutoLoadEntryCount;
			}
		}
		LogAutoLoad("config end entries=%d", g_iniAutoLoadEntryCount);
	}

	InfantryTypeClass* FindInfantryType_ini(const char* id)
	{
		return FindInfantryType_simple_fortress_e1(id);
	}

	bool LoadPassenger_ini(TechnoClass* transport, const TechnoTypeClass* transportType,
		HouseClass* owner, const char* passengerId, int index)
	{
		LogAutoLoad("FindInfantryType begin index=%d id=%s", index, passengerId);
		InfantryTypeClass* const passengerType = FindInfantryType_ini(passengerId);
		LogAutoLoad("FindInfantryType end index=%d type=0x%08X",
			index, reinterpret_cast<DWORD>(passengerType));
		if(!passengerType) {
			LogAutoLoad("passenger skipped index=%d id=%s reason=type-missing", index, passengerId);
			return false;
		}

		LogAutoLoad("CreateObject begin index=%d type=0x%08X owner=0x%08X",
			index, reinterpret_cast<DWORD>(passengerType), reinterpret_cast<DWORD>(owner));
		FootClass* const passenger = reinterpret_cast<FootClass*>(passengerType->CreateObject(owner));
		LogAutoLoad("CreateObject end index=%d passenger=0x%08X", index, reinterpret_cast<DWORD>(passenger));
		if(!passenger) {
			return false;
		}

		LogAutoLoad("SetLocation begin index=%d", index);
		passenger->SetLocation(transport->Location);
		LogAutoLoad("SetLocation end index=%d", index);
		LogAutoLoad("Remove begin index=%d", index);
		passenger->Remove();
		LogAutoLoad("Remove end index=%d", index);
		LogAutoLoad("AddPassenger begin index=%d", index);
		transport->AddPassenger(passenger);
		LogAutoLoad("AddPassenger end index=%d", index);
		passenger->Transporter = transport;
		LogAutoLoad("Transporter assigned index=%d", index);
		if(transportType->OpenTopped) {
			LogAutoLoad("EnteredOpenTopped begin index=%d", index);
			transport->EnteredOpenTopped(passenger);
			LogAutoLoad("EnteredOpenTopped end index=%d", index);
		}
		return true;
	}

	void LoadPassengers_ini(DWORD techno, const TechnoTypeClass* pTransportType, DWORD frame)
	{
		LogAutoLoad("begin frame=%u techno=0x%08X transportType=0x%08X",
			static_cast<unsigned int>(frame), static_cast<unsigned int>(techno),
			reinterpret_cast<DWORD>(pTransportType));
		const TechnoTypeClass* const transportType = pTransportType;
		if(!transportType || !IsReadable(transportType, TECHNO_TYPE_NAME_OFFSET + TECHNO_TYPE_NAME_CAPACITY)) {
			LogAutoLoad("abort invalid transportType=0x%08X", reinterpret_cast<DWORD>(transportType));
			return;
		}
		LogAutoLoad("transport validated id=%s", transportType->ID);
		HouseClass* const owner = *reinterpret_cast<HouseClass**>(techno + TECHNO_OWNER_OFFSET);
		CCINIClass* const rulesIni = CCINIClass::INI_Rules;
		const DWORD rulesVtable = rulesIni && IsReadable(rulesIni, sizeof(DWORD))
			? *reinterpret_cast<const DWORD*>(rulesIni) : 0;
		LogAutoLoad("objects owner=0x%08X rulesIni=0x%08X rulesVtable=0x%08X",
			reinterpret_cast<DWORD>(owner), reinterpret_cast<DWORD>(rulesIni), rulesVtable);
		if(!owner || !rulesIni || !IsReadable(rulesIni, sizeof(DWORD))
			|| *reinterpret_cast<const DWORD*>(rulesIni) != CCINI_VTABLE_ADDRESS) {
			LogAutoLoad("abort invalid owner or rules INI");
			return;
		}

		char autoLoadValue[0x20] = {};
		LogAutoLoad("ini ReadString begin section=%s key=AutoLoad ini=0x%08X",
			transportType->ID, reinterpret_cast<DWORD>(rulesIni));
		const int autoLoadRead = ReadIniString(rulesIni, transportType->ID,
			"AutoLoad", "", autoLoadValue, sizeof(autoLoadValue));
		const bool autoLoad = autoLoadRead && ParseIniBool(TrimIniToken(autoLoadValue));
		LogAutoLoad("ini ReadString end section=%s key=AutoLoad result=%d value=%s enabled=%d",
			transportType->ID, autoLoadRead, autoLoadValue, autoLoad ? 1 : 0);
		if(autoLoad) {
			char passengers[0x200] = {};
			LogAutoLoad("ini ReadString begin section=%s key=AutoLoadInf ini=0x%08X",
				transportType->ID, reinterpret_cast<DWORD>(rulesIni));
			const int passengersRead = ReadIniString(rulesIni, transportType->ID,
				"AutoLoadInf", "", passengers, sizeof(passengers));
			LogAutoLoad("ini ReadString end section=%s key=AutoLoadInf result=%d value=%s",
				transportType->ID, passengersRead, passengers);
			if(!passengersRead || !passengers[0]) {
				LogAutoLoad("end AutoLoad enabled but AutoLoadInf is empty");
				return;
			}

			TechnoClass* const transport = reinterpret_cast<TechnoClass*>(techno);
			int loaded = 0;
			char* context = nullptr;
			for(char* token = strtok_s(passengers, ",", &context);
				token && loaded < 32; token = strtok_s(nullptr, ",", &context)) {
				char* const passengerId = TrimIniToken(token);
				if(passengerId[0] && LoadPassenger_ini(transport, transportType, owner, passengerId, loaded)) {
					++loaded;
				}
			}
			LogAutoLoad("end type-section loaded=%d", loaded);
			return;
		}
		LogAutoLoad("type-section disabled; checking legacy AutoLoadN entries");
		LoadPassengers_ini_config(rulesIni);
		LogAutoLoad("config available entries=%d", g_iniAutoLoadEntryCount);
		TechnoClass* const transport = reinterpret_cast<TechnoClass*>(techno);
		for(int entry = 0; entry < g_iniAutoLoadEntryCount; ++entry) {
			LogAutoLoad("entry inspect index=%d transporter=%s passenger=%s count=%d",
				entry, g_iniAutoLoadEntries[entry].transporter,
				g_iniAutoLoadEntries[entry].passenger, g_iniAutoLoadEntries[entry].count);
			if(_stricmp(transportType->ID, g_iniAutoLoadEntries[entry].transporter) != 0) {
				continue;
			}
			for(int index = 0; index < g_iniAutoLoadEntries[entry].count; ++index) {
				if(!LoadPassenger_ini(transport, transportType, owner,
					g_iniAutoLoadEntries[entry].passenger, index)) {
					break;
				}
			}
			std::FILE* log = nullptr;
			fopen_s(&log, "small_ares_hook.log", "a");
			if(log) {
				std::fprintf(log, "[SmallAres] LoadPassengers_ini frame=%lu transporter=%s passenger=%s count=%d\n", static_cast<unsigned long>(frame), g_iniAutoLoadEntries[entry].transporter, g_iniAutoLoadEntries[entry].passenger, g_iniAutoLoadEntries[entry].count);
				std::fclose(log);
			}
			return;
		}
		LogAutoLoad("end no matching entry");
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

	void LoadPassengers_simple_fortress_e1(DWORD techno, DWORD frame)
	{
		if(!techno || !IsReadable(reinterpret_cast<const void*>(techno), sizeof(DWORD))) {
			return;
		}

		auto* const pTransport = reinterpret_cast<TechnoClass*>(techno);
		auto* const pTransportType = pTransport->GetTechnoType();
		const void* const pType = pTransportType;
		if(!pTransportType || !IsReadable(pType, TECHNO_TYPE_ID_OFFSET + TECHNO_TYPE_ID_CAPACITY)) {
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

SYRINGE_HOOK(SmallAres_InitRandom_Seed)
{
	UNREFERENCED_PARAMETER(pRegisters);
	LoadDeterministicRngConfig();

	if(g_deterministicRng.enabled) {
		// This runs before InitRandom's mode-dependent branches. Both the ordinary
		// path and the alternate path therefore receive the configured seed.
		if(IsWritable(reinterpret_cast<void*>(GAME_SEED_ADDRESS), sizeof(DWORD))) {
			*reinterpret_cast<DWORD*>(GAME_SEED_ADDRESS) = g_deterministicRng.seed;
		}
		if(IsWritable(reinterpret_cast<void*>(GAME_SEED_OVERRIDE_ADDRESS), sizeof(DWORD))) {
			*reinterpret_cast<DWORD*>(GAME_SEED_OVERRIDE_ADDRESS) = g_deterministicRng.seed;
		}
	}
	return 0;
}

DECLARE_HOOK(0x52FC28, SmallAres_InitRandom_Seed, 5);

SYRINGE_HOOK(SmallAres_SetInitialMoney)
{
	UNREFERENCED_PARAMETER(pRegisters);
	static bool armed = true;
	const int currentFrame = *reinterpret_cast<const int*>(CURRENT_FRAME_ADDRESS);
	LogDeterministicRngCheckpoint(currentFrame);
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
	LogBfrtIniSection();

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
	if(ownerValue == player) {
		LoadPassengers_ini(techno, reinterpret_cast<const TechnoTypeClass*>(type), frame);
	}

	// The hook replaces `call FactoryClass::CompletedProduction`. Execute that
	// call exactly once here and continue after the five overwritten bytes.
	// Keeping this call last also leaves its bool result in EAX for original code.
	reinterpret_cast<FactoryClass*>(factory)->CompletedProduction();
	return UNIT_FROM_FACTORY_CONTINUATION_ADDRESS;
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
