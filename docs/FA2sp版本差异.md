# FA2sp 与 FA2sp_Remastered 对照

比较原版 85146db 与 Remastered 06ddcf4 的上游快照。启动器自己的改动不计入。原版是依赖 FinalAlert 2 1.02 和 Syringe 的 AGPLv3 扩展。Remastered 是从 EA 的编辑器源码派生的 GPLv3 工程。README 的 2.0 是编辑器本体版本。

## 可以直接对照的行为

|项目|FA2sp|Remastered|
|---|---|---|
|撤销历史|UndoRedoLimit 可调，默认 16|源码上限 64|
|路径点文字|颜色、背景、背景色、偏移分别可配|默认绘制路径使用蓝色文字和固定偏移|
|编辑器范围|面向尤里的复仇及其模组|工程同时包含 FinalSun 和 FinalAlert 2|
|功能加载|在原版程序中加载扩展|自源码构建编辑器|

## FA2sp 配置逐项对照

按实际读取键名列出。右栏仅表示 Remastered 的 C++ 代码是否出现同名字符串。相似操作可能使用另一种配置或内建行为。

|FAData.ini 的 ExtConfigs 键|原版读取位置|Remastered 同名字符串|
|---|---|---|
|BrowserRedraw|[L75](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L75)|未找到|
|ModernObjectBrowser|[L76](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L76)|未找到|
|ObjectBrowser.GuessMode|[L77](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L77)|未找到|
|ObjectBrowser.CleanUp|[L78](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L78)|未找到|
|ObjectBrowser.SafeHouses|[L79](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L79)|未找到|
|AllowIncludes|[L81](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L81)|未找到|
|AllowPlusEqual|[L82](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L82)|未找到|
|TutorialTexts.Hide|[L84](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L84)|未找到|
|TutorialTexts.Fix|[L85](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L85)|未找到|
|SortByTriggerName|[L87](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L87)|未找到|
|AdjustDropdownWidth|[L89](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L89)|未找到|
|AdjustDropdownWidth.Factor|[L90](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L90)|未找到|
|AdjustDropdownWidth.Max|[L91](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L91)|未找到|
|CopySelectionBound.Color|[L94](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L94)|未找到|
|CursorSelectionBound.Color|[L96](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L96)|未找到|
|CursorSelectionBound.HeightIndicatorColor|[L98](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L98)|未找到|
|Waypoint.Color|[L100](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L100)|未找到|
|Waypoint.Background|[L101](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L101)|未找到|
|Waypoint.Background.Color|[L102](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L102)|未找到|
|Waypoint.Text.ExtraOffset|[L104](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L104)|未找到|
|ExtWaypoints|[L106](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L106)|未找到|
|UndoRedoLimit|[L108](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L108)|未找到|
|UseRGBHouseColor|[L110](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L110)|未找到|
|SaveMap.AutoSave|[L112](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L112)|未找到|
|SaveMap.AutoSave.Interval|[L114](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L114)|未找到|
|SaveMap.AutoSave.MaxCount|[L115](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L115)|未找到|
|SaveMap.OnlySaveMAP|[L121](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L121)|未找到|
|SaveMap.DefaultPreviewOptionMP|[L122](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L122)|未找到|
|SaveMap.DefaultPreviewOptionSP|[L123](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L123)|未找到|
|VerticalLayout|[L125](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L125)|未找到|
|RecentFileLimit|[L127](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L127)|未找到|
|MultiSelectionColor|[L129](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L129)|未找到|
|MultiSelectionShiftDeselect|[L130](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L130)|未找到|
|RandomTerrainObjects|[L132](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L132)|未找到|
|MaxVoxelFacing|[L134](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L134)|未找到|
|DDrawInVideoMem|[L141](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L141)|未找到|
|DDrawEmulation|[L142](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L142)|未找到|
|NoHouseNameTranslation|[L144](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L144)|未找到|
|EnableMultiSelection|[L146](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L146)|未找到|
|ExtendedValidationNoError|[L157](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L157)|未找到|
|HideNoRubbleBuilding|[L158](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L158)|未找到|
|ExtVariables|[L160](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L160)|未找到|
|FileWatcher|[L162](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L162)|未找到|
|CustomOnlineWebsites|[L164](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp#L164)|未找到|

其中 EnableMultiSelection 在此提交的源码默认开启，文档写为关闭。MaxVoxelFacing 虽读取配置，但随后固定为 8。

## 两边逐条公布的变更

下面保留上游变更的英文条目，涵盖功能、修复及历史更名。单边发布记录不能证明另一边缺少同一功能。

### 原版



#### RELEASE 1.6.3 (2023-11-22)
- New ***ExtConfig*** : `ExtVariables` = **BOOLEAN**, defaults to false
- New ***ExtConfig*** : `FileWatcher` = **BOOLEAN**, defaults to true
- Add shortcuts to some online websites
    - [FA2sp Github Page](https://github.com/secsome/FA2sp), translation key: `Menu.Online.FA2sp`
    - [Phobos Github Page](https://github.com/Phobos-developers/Phobos), translation key: `Menu.Online.Phobos`
    - [PPM Forum MainPage](https://www.ppmforums.com/), translation key: `Menu.Online.PPM`
    - [ModEnc MainPage](https://modenc.renegadeprojects.com/Main_Page), translation key: `Menu.Online.ModEnc`
    - You can also add your own shortcuts (3 at max) by editing `FAData.ini` section `[Online]`
        - This feature might be vulnerable in some cases, so it is disabled by default, you can enable it by setting ***ExtConfig*** : `CustomOnlineWebsites` = **BOOLEAN**, defaults to false
    ```ini
    ; In `FAData.ini`
    [OnlineWebsites]
    Custom1=My Website Name 1,https://website1.com
    Custom2=My Website Name 2,https://website2.com
    Custom3=My Website Name 3,https://website3.com
    ```

#### RELEASE 1.6.2 (2023-07-18)
- Renamed ***ExtConfig*** : `BrowserRedraw.GuessMode` to `ObjectBrowser.GuessMode`
- Renamed ***ExtConfig*** : `BrowserRedraw.CleanUp` to `ObjectBrowser.CleanUp`
- Renamed ***ExtConfig*** : `BrowserRedraw.SafeHouses` to `ObjectBrowser.SafeHouses`
- Now buildings whose hp percentage lower than `[AudioVisual]>ConditionYellow` will be displayed as damaged one
- Now buildings whose hp is 0 will be displayed as their rubble frame
    - Currently the rubble will probably be drawn with an incorrect palette
- New ***ExtConfig*** : `HideNoRubbleBuilding` = **BOOLEAN**, defaults to false, enable it so Buildings with `LeaveRubble=no` will be hide if their HP = 0
- New ***ExtConfig*** : `MultiSelectionShiftDeselect` = **BOOLEAN**, defaults to false, enable it so deselect all hotkey would be CTRL+SHIFT+D, otherwise it would be CTRL+D
- Added hotkey CTRL+SHIFT+F for Navigate to coordinate
- SliderCtrl now displays tooltip indicating current strength of the object
- Now Map Editor will hint if the map file had been externally modified. Can be translated by `FileWatcherMessage`.

#### RELEASE 1.6.1 (2023-05-06)
- New Map Tool: Navigate to coordinate, can be translated by `Menu.MapTools.NavigateCoordinate`, more locolization tags could be found in the document
- Fixed the bug that Taskforce window didn't translate message properly
- ***ExtConfig*** : `EnableMultiSelection` defaults to true since this version. This tag is supposed to be deprecated in 1.7.0.

#### RELEASE 1.6.0 (2023-04-30)
- **ONLY YURI's REVENGE WILL BE SUPPORTED SINCE FA2SP 1.6.0**
- Reimplemented file reading system
- Support Ares Custom Foundation
- Map validator now checks overlapping structures, raise an error instead of warning for now. String can be modified by `MV_OverlapStructures`
    - **You should manually add buildings that need to be ignored in `FADATA.INI` section `[StructureOverlappingCheckIgnores]`, as it is raising an error, and you probably want some lightposts to be ignored.**
    - The Ignorance list might be removed in the future, when I can finally figure out what is that stupid problem
- Map validator now checks missing logic params, raise an error instead of warning for now. String can be modified by `MV_LogicMissingParams`
- Fixed the bug that lighting is not reset correctly when loading/creating a map
- Fixed the bug that smudges and basenodes drifting away when resizing the map
- Multiselection now supports copy & paste
- Multiselection operations(raise or lower cells) now supports undo & redo
- New ***ExtConfig*** : `ExtendedValidationNoError` = **BOOLEAN**, defaults to false

#### RELEASE 1.5.2 (2023-03-03)
- Fixed the bug that money calculation is incorrect
- Now SHP Vehicles more than 8 facings are supported
- New ***ExtConfig*** : `EnableMultiSelection` = **BOOLEAN**, defaults to false

#### RELEASE 1.5.1 (2023-01-12)
- Fixed the bug that Preview was incorrectly saved in version 1.5.0
- Built-in script params can be translated
- Trigger repeat type can be translated

#### RELEASE 1.5.0 (2023-01-03)
- Implement Auto Property Brush
- New ***ExtConfig*** : `DDrawInVideoMem` = **BOOLEAN**, defaults to true
- New ***ExtConfig*** : `DDrawEmulation` = **BOOLEAN**, defaults to false
- New ***ExtConfig*** : `NoHouseNameTranslation` = **BOOLEAN**, defaults to false

#### RELEASE 1.4.2 (2022-10-27)
- Split `CncVxlRenderText`
- New ***ExtConfig*** : `RandomTerrainObjects` = **BOOLEAN**, enable it so `random trees` will show all `TerrainTypes`.
- Fixed a bug when saving `[PreviewPack]` and `[Preview]`

#### RELEASE 1.4.1 (2022-06-18)
- *This is a **cumulative** update*
- Reimplemented CTeamTypes message handler
- Support for lower case of theater names
- Fix a possible memory leak
- Disable `MultiSelection`
- Optimizations on UI
- Put `Preview` and `PreviewPack` at the beginning of the map file if they exist
- Update the changelog file and document file, now really using **Markdown**

#### RELEASE 1.4.0.1 (2022-02-11)
- Fixed the bug that Powerups are not being rendered in several cases
- Fixed the bug that MoneyCounter is not working properly

#### RELEASE 1.4.0 (2022-02-10)
- Now you can create a map with size up to $255$ * $255$
- New ***ExtConfig*** : `RecentFileLimit` = **INTEGER**, defaults to $6$, should be a integer between $4$ and $9$ 
- Optimized mouse attached building drawing
- Reimplemented tube generation
- Support for multi-selection, the detailed usage can be looked up in the document below
- New ***ExtConfig*** : `MultiSelectionColor` = COLORREF, back color of selected tiles
- Theater order in dropdown is now customizable and theaters can be disabled
- New ***ExtConfig*** : `Waypoint.Text.ExtraOffset` = POINT, WP text offsets
- New ***ExtConfig*** : `SaveMap.DefaultPreviewOptionMP` = **INTEGER**, `SaveMap.DefaultPreviewOptionSP` = **INTEGER**, read the doc below
- ***ExtConfig*** : `SaveMap` tag has been removed, it will be forced to enable now

#### RELEASE 1.3.0 (2021-12-31)
- The project now compiles under **v143** with `/std:c++latest`, **Windows XP** may **not** be able to use this dll
- New ***ExtConfig*** : `FastResize` = **BOOLEAN**, enable it so resizing the map will be much more faster when expanding
- Experimental Lighting, only for preview, not correct
- More localization support
- Added more internal param codes
- You can now customize tile manager by **regex**
- Reimplement waypoint drawing, reduce lag
- Minor adjustments

#### RELEASE 1.2.2 (2021-11-20)
- Now you can add more ramps to be auto generated in FA2 by setting `[THEATERInfo]` in `fadata.ini`
- Now you can specify the **display** name of theaters
- Support for ExtraMixes, will be read **before any other** mixes
- Support for OverlayDisplayLimit, the frame after this number won't be displayed in the TilesetBrowserView, up to 60
- ***ExtConfig*** : `Stringtable` tag has been **removed**, it will be **forced to enable** now
- Minor fixes

#### RELEASE 1.2.1 (2021-11-12)
- Remove a hook that might lead to some problem
- Adjust some rc file
- Fixed `BrowserRedraw.SafeHouses` not working correctly
- Now property brush handles mouse move too

#### RELEASE 1.2.0 (2021-11-04)
- New ObjectBrowser items: **Property brushes** (`FALanguage` has been updated)

#### RELEASE 1.1.3 (2021-11-02)
- Fixed the bug that `EVA(md).ini` cannot be loaded
- Now ScriptsRA2 will correctly read inconsistent keys
- New ***ExtConfig*** : `BrowserRedraw.SafeHouses`, enable it so that the houses being displayed in ObjectBrowserView will be rearranged correctly but won't update until you load the map again

#### RELEASE 1.1.2 (2021-10-16)
*) Fixed the bug that FA2sp crashes while trying to read/write file on some PCs

#### RELEASE 1.1.1 (2021-10-12)
- Minor bugfixes
- Now FA2sp will apply Visual Style depending on your system **instead of** keeping them look like **Windows95** style

#### RELEASE 1.1.0 (2021-10-03)
- Trigger sort, which will provide you some handy in trigger classification
- Now you can directly edit `[Ranking]` in SingleplayerSettings
- Now you can edit all stuff of `[Lighting]`
- New ***ExtConfig*** : `VerticalLayout` = **BOOLEAN**, enable it so that FA2sp will make the bottom view go to the right side
- Now you can delete a trigger and its celltags at the same time
- Now you can customize script param typelist

#### RELEASE 1.0.7 (2021-09-28)
- Changed the layout of CRightView::CTileSetBrowserFrame from [0, 1] to [1, 0], it's vertical now
- Now FA2 will not only read default palettes from cache.mix but read them like the normal files
- Fix the remaining autosave bug cannot removing earlier maps
- Fix the bug that Multiplayer map cannot save PreviewPack correctly

#### RELEASE 1.0.6 (2021-09-23)
- Fix the autosave bug caused by Loritas
- Fix the problem that FA2 crashes after kill focus
- Fix the problem that Allie Editor not being applied to the data automatically
- Fix the bug that resize map not take basenodes and smudges into consideration

#### RELEASE 1.0.5 (2021-08-25)
- Enhanced SaveMap logic by Loritas
- New ***ExtConfig*** : `SaveMap.OnlySaveMAP`, enable it so that FA2 will only save map with .map file extension
- Now VXL drawing lib no longer requires DirectX 9 anymore
- Reimplemented Building & Basenode outline rendering, also Celltags, Waypoints and Tubes rendering
- **Significantly** reduce the lag of Building & Celltag & Waypoint & Tube rendering

#### RELEASE 1.0.4 (2021-08-20)
- Now you can copy *AITriggers*
- New ***ExtConfig*** : `SaveMap` = **BOOLEAN**, enable it so that we will replace FA2's vanilla slow saving function
    - New ***ExtConfig*** : `SaveMap.AutoSave` = **BOOLEAN**, enable it so that we will enable FA2 to save map automatically after one save
        - New ***ExtConfig*** : `SaveMap.AutoSave.Interval` = **INTEGER**, set the interval between two auto saving, need to be greater than or equal to than `30`
        - New ***ExtConfig*** : `SaveMap.AutoSave.MaxCount` = **INTEGER**, how many auto saving files can FA2 keep, set to `-1` will disable the auto cleanning up

#### RELEASE 1.0.3 (2021-08-19)
- Now we read file without extracting them to the game folder, this might fix some reading bugs
- The ObjectBrowserView will show player locations again in Multiplayer maps (with Basic -> MultiplayerOnly=yes)
- **Easy mode** is disabled, and it won't be displayed in menu either anymore

#### RELEASE 1.0.2 (2021-08-18)
- Now Allie Editor answer double click command for listboxes
- Fixed the bug that TransportWP was not correctly copied
- ScriptTypes and VXLDrawing will no longer cause memory leak

#### RELEASE 1.0.1 (2021-08-14)
- Now `Unit/Aircraft/Infantry` dialog will show up at the center of the screen
- Fixed the bug that delete script do not delete the key in `[ScriptTypes]`
- Fixed the bug that copy team do not really clone `Droppod` key

#### RELEASE 1.0.0 (2021-08-13)
- Minor adjustments on ObjectBrowserControl
- Replace the exception handler, now you can save a dmp file when FA2 crashes
- Fix the bug that some building cannot be drawn correctly

#### Build20210811 (2021-08-11)
- VXL Units' TurretOffset and Buildings' VXL turrets should be drawn at correct place
- New ignore keys: `IgnoreIdleAnim` and `IgnoreActiveAnimX`
- New drawing config: `VehicleVoxelBarrelsRA2`
- `IgnoreSuperAnimX` will be read correctly now
- Import AllieEditor for CHouses from FA2Copy
- Adjustments on several dialogs
- Now you can run *multiple* FA2sp at the same time

#### Build20210807B (2021-08-07)
- Fixed the bug for PowerUpLocs

#### Build20210807 (2021-08-07)
- The drawing function is fixed for several items
- The Isoview now will be redrawn automatically after layers are set
- New tags in falanguage so you can translate menu items

#### Build20210806 (2021-08-06)
- New param code: $30$ for **float**, this param code can be used for action $71$ & $72$
- New menu checkboxes: **Layers**, you can hide Strutures, Infantries and so on through this system
- The drawing function for Structures, Infantries, Vehicles, Terrains, Smudges and Aircrafts have been **completely rewritten**

#### Build20210802 (2021-08-02)
- Fixed fatal error on STDHelper::SplitString caused bugs on Clone Actions/Events and ***ExtConfig***::`SortByTriggerName`

#### Build20210731 (2021-07-31)
- Fixed wrongly painted infantry subcell place
- Undo/Redo limit is now controlled by ***ExtConfig*** : `UndoRedoLimit` = **INTEGER**, defaults to $16$
- New ***ExtConfig*** : `UseRGBHouseColor`
- Now you can copy single action/event in trigger editor
- Now you can copy taskforce and its member

#### Build20210719 (2021-07-19)
- Undo/Redo extended to $2147483647$ steps, be careful about your memory
- Fixed wrongly painted Remap color for technos using `UNITXXX.PAL`
- Fixed buildings with shp turret can only been painted to NORTH
- Refactored ScriptTypes window, now you can use `MoveUp`, `MoveDown`, `InsertMode` and `Clones`

#### Build20210611 (2021-06-11)
- New ***ExtConfig*** : `ExtWaypoints` = **BOOLEAN**, enable it to support no limitation of waypoints, defaults to false (Phobos required)
- New ***ExtConfig*** : `Waypoint.Background` = **BOOLEAN**, enable it to draw a background rectangle for waypoints, defaults to false
    - New ***ExtConfig*** : `Waypoint.Background.Color` = **COLORREF**, custom the waypoint background color
- New ***ExtConfig*** : `Waypoint.Color` = **COLORREF**, custom the waypoint text color
- New ***ExtConfig*** : `CopySelectionBound.Color` = **COLORREF**, custom the copy selection bound color, defaults to $255,0,0$
- New ***ExtConfig*** : `CursorSelectionBound.Color` = **COLORREF**, same as the above one, defaults to $60,160,60$
- New ***ExtConfig*** : `CursorSelectionBound.HeightIndicatorColor` = **COLORREF**, same as the above one, defaults to $60,60,60$

#### Build20210507 (2021-05-07)
- New ***ExtConfig*** : `SortByTriggerName` = **BOOLEAN**, enable it so FA2 will sort the triggers dropdown and sort them by their name instead of ID
- New ***ExtConfig*** : `AdjustDropdownWidth` = **BOOLEAN**, enable it so FA2 will adjust the param dropdown width automatically
    - New ***ExtConfig*** : `AdjustDropdownWidth.Factor` = **INTEGER**, determines how long is a single char takes, defaults to $8$
    - New ***ExtConfig*** : `AdjustDropdownWidth.Max` = **INTEGER**, determines the max length of the combobox, defaults to $360$
- Remove ***ExtConfig*** : `OverlayFilter`, enable it always.

#### Build20210322 (2021-03-22)
- Now you can force to use Name first instead of UIName in the ObjectBrowserControl under `[ForceName]` just like `[IgnoreRA2]`
- More accelerators and fixes from E1Elite

#### Build20210305 (2021-03-05)
- Now the game directory FA2 reads would use the path in FinalAlert.ini instead of the one in registry
- Coordinates are now shown as X / Y - H
- Undo/Redo extended to $127$ steps (was $15$ steps)
- ObjectBrowserControl refactored
    - Not only Buildings, but Infantrys, Aircrafts and Vehicles now have been classified into sides
    - Not only the original hardcoded overlays but also all overlays having `Wall=yes` will be auto connected
- Now infantry's facing will be correctly shown
- Overlay which has the index bigger than $255$ will be ignored
- Teamtypes and Scripttypes are now able to use Clone just as Triggers
- House colors will be correctly drawn instead of using a hardcoded set of colors (for most, yellow)
- For most dialogs, the content will only be updated while lose focus. (Used to be content changed, and lead to famous stupid lag teamtype) 
- Several dialogs UI Redrawn
- Support Ares' += and #include functions (not recommended to use, still has several bugs)
- Support Ares' stringtableXX.csf
- ScriptTypes now use a different set of params and can be extended
- Mix Extension and INI Filenames can be customed
- `Ctrl+S`, `Ctrl+O`, `Ctrl+N` and `Ctrl+Shift+S` are now supported
- Easy encrypted mix files will be correctly read
- Tile manager, can be helpful while you are having lots of tiles
### Remastered


- Fixed a few code issues to allow the application to run on modern operating systems.
- Updated the application icons with new 256x256 graphics.
- You can now zoom in & out with the middle mouse button or wheel
- You don't need administrator access anymore if the program is installed in the program folder, as all user data and settings are now stored in your AppData folder
- Tunnel tube editing completely reimplemented
  + Tunnel tilesets available
  + You can edit existing tubes by using the tool on the end of an existing tube
  + You can now create curved tubes
  + You can now create unidirectional tubes
- LAT support for Crystal and Swamp terrain in Tiberian Sun temperate maps
- House colors are now read from map or rules.ini
- Units and buildings are now shaded in the house colors correctly
- Voxel units now have shading applied
- Minimap can now be resized
- Undo steps increased to 64
- Map rendering performance improved
- Several fixes for crashes
- Fixed addon turrets display
- SHP turrets and Voxel turrets + barrels have their positioning fixed.
- Maps up to 400x112 (or 112x400) are now allowed.
- Fixed minimap for non-quadratic maps.



## 全部仓库文件差异

按 Git 路径和对象标识比对，含子模块指针。相同路径且内容与模式相同的文件省略。子模块内部文件不展开。

|路径|FA2sp|Remastered|
|---|---|---|
|.github/workflows/nighty.yml|[70b980adc3](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/.github/workflows/nighty.yml)|—|
|.github/workflows/pr-nighty-comment.yml|[da9ff86c63](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/.github/workflows/pr-nighty-comment.yml)|—|
|.gitignore|[f429989770](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/.gitignore)|[d07bc44430](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/.gitignore)|
|.gitmodules|[c5277bfdd1](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/.gitmodules)|—|
|3rdParty/xcc/.gitignore|—|[962f2c9163](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/.gitignore)|
|3rdParty/xcc/COPYING|—|[f288702d2f](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/COPYING)|
|3rdParty/xcc/Library/StdAfx.cpp|—|[799dfed532](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/Library/StdAfx.cpp)|
|3rdParty/xcc/Library/StdAfx.h|—|[ce37391382](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/Library/StdAfx.h)|
|3rdParty/xcc/Library/XCC Library.vcxproj|—|[ad58a55b7c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/Library/XCC%20Library.vcxproj)|
|3rdParty/xcc/XCC.props|—|[1e1a74b151](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/XCC.props)|
|3rdParty/xcc/misc/blowfish.cpp|—|[84307b01aa](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/blowfish.cpp)|
|3rdParty/xcc/misc/blowfish.h|—|[72a3f3fe61](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/blowfish.h)|
|3rdParty/xcc/misc/cc_file.cpp|—|[d9e9e112ce](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/cc_file.cpp)|
|3rdParty/xcc/misc/cc_file.h|—|[264e954d1e](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/cc_file.h)|
|3rdParty/xcc/misc/cc_file_sh.h|—|[a304dcf763](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/cc_file_sh.h)|
|3rdParty/xcc/misc/cc_file_small.h|—|[3428d7fc94](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/cc_file_small.h)|
|3rdParty/xcc/misc/cc_structures.cpp|—|[43fb582a1b](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/cc_structures.cpp)|
|3rdParty/xcc/misc/cc_structures.h|—|[569f881b6c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/cc_structures.h)|
|3rdParty/xcc/misc/crc.h|—|[9a68d528de](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/crc.h)|
|3rdParty/xcc/misc/ddpf_conversion.cpp|—|[6581bdc749](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/ddpf_conversion.cpp)|
|3rdParty/xcc/misc/ddpf_conversion.h|—|[3aab40656d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/ddpf_conversion.h)|
|3rdParty/xcc/misc/file32.cpp|—|[e895bfef3f](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/file32.cpp)|
|3rdParty/xcc/misc/file32.h|—|[7e2cbfc855](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/file32.h)|
|3rdParty/xcc/misc/fname.cpp|—|[04654b5401](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/fname.cpp)|
|3rdParty/xcc/misc/fname.h|—|[ded5594daf](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/fname.h)|
|3rdParty/xcc/misc/hva_file.cpp|—|[fc3b675ac3](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/hva_file.cpp)|
|3rdParty/xcc/misc/hva_file.h|—|[63b789d294](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/hva_file.h)|
|3rdParty/xcc/misc/id_log.cpp|—|[ff55fcddb5](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/id_log.cpp)|
|3rdParty/xcc/misc/id_log.h|—|[c866f8615e](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/id_log.h)|
|3rdParty/xcc/misc/image_file.h|—|[b9e9fb56c0](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/image_file.h)|
|3rdParty/xcc/misc/mix_decode.cpp|—|[5dbfc4ec5c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/mix_decode.cpp)|
|3rdParty/xcc/misc/mix_decode.h|—|[388f8ed9e6](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/mix_decode.h)|
|3rdParty/xcc/misc/mix_file.cpp|—|[187dcdaf6f](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/mix_file.cpp)|
|3rdParty/xcc/misc/mix_file.h|—|[e8b47a85e3](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/mix_file.h)|
|3rdParty/xcc/misc/mix_file_write.cpp|—|[85b750fd49](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/mix_file_write.cpp)|
|3rdParty/xcc/misc/mix_file_write.h|—|[c1b4fae8a1](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/mix_file_write.h)|
|3rdParty/xcc/misc/null_ini_reader.h|—|[846b270480](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/null_ini_reader.h)|
|3rdParty/xcc/misc/pal_file.cpp|—|[801f245d77](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/pal_file.cpp)|
|3rdParty/xcc/misc/pal_file.h|—|[9d5768793d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/pal_file.h)|
|3rdParty/xcc/misc/palet.cpp|—|[e24071b6ef](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/palet.cpp)|
|3rdParty/xcc/misc/palet.h|—|[539fbabd72](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/palet.h)|
|3rdParty/xcc/misc/reg_key.cpp|—|[93401e96ae](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/reg_key.cpp)|
|3rdParty/xcc/misc/reg_key.h|—|[d0877665d6](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/reg_key.h)|
|3rdParty/xcc/misc/shp_decode.cpp|—|[0656015a3c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/shp_decode.cpp)|
|3rdParty/xcc/misc/shp_decode.h|—|[22bc89a9e9](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/shp_decode.h)|
|3rdParty/xcc/misc/shp_ts_file.cpp|—|[db60a92944](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/shp_ts_file.cpp)|
|3rdParty/xcc/misc/shp_ts_file.h|—|[76261cd98d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/shp_ts_file.h)|
|3rdParty/xcc/misc/stdafx.h|—|[de008af3e4](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/stdafx.h)|
|3rdParty/xcc/misc/string_conversion.cpp|—|[e1c1eff73f](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/string_conversion.cpp)|
|3rdParty/xcc/misc/string_conversion.h|—|[82712551b3](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/string_conversion.h)|
|3rdParty/xcc/misc/tmp_file.h|—|[da7334e2a6](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/tmp_file.h)|
|3rdParty/xcc/misc/tmp_ts_file.cpp|—|[4347f86d69](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/tmp_ts_file.cpp)|
|3rdParty/xcc/misc/tmp_ts_file.h|—|[380c9a45b3](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/tmp_ts_file.h)|
|3rdParty/xcc/misc/vartypes.h|—|[9621128771](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/vartypes.h)|
|3rdParty/xcc/misc/video_decoder.cpp|—|[83668386ec](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/video_decoder.cpp)|
|3rdParty/xcc/misc/video_decoder.h|—|[317f595d98](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/video_decoder.h)|
|3rdParty/xcc/misc/video_file.cpp|—|[7f151e0c58](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/video_file.cpp)|
|3rdParty/xcc/misc/video_file.h|—|[a7c28727e5](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/video_file.h)|
|3rdParty/xcc/misc/virtual_audio.cpp|—|[410ae764e1](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/virtual_audio.cpp)|
|3rdParty/xcc/misc/virtual_audio.h|—|[6cc6de8bf4](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/virtual_audio.h)|
|3rdParty/xcc/misc/virtual_binary.cpp|—|[7d3ebcb47a](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/virtual_binary.cpp)|
|3rdParty/xcc/misc/virtual_binary.h|—|[977117530b](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/virtual_binary.h)|
|3rdParty/xcc/misc/virtual_file.cpp|—|[ba70183846](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/virtual_file.cpp)|
|3rdParty/xcc/misc/virtual_file.h|—|[2a4637eda5](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/virtual_file.h)|
|3rdParty/xcc/misc/virtual_image.cpp|—|[456ea2dd85](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/virtual_image.cpp)|
|3rdParty/xcc/misc/virtual_image.h|—|[0a2a2d693b](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/virtual_image.h)|
|3rdParty/xcc/misc/virtual_tfile.cpp|—|[c1965f66cf](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/virtual_tfile.cpp)|
|3rdParty/xcc/misc/virtual_tfile.h|—|[0faede3851](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/virtual_tfile.h)|
|3rdParty/xcc/misc/vxl_file.cpp|—|[a629aa1ae5](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/vxl_file.cpp)|
|3rdParty/xcc/misc/vxl_file.h|—|[576bcd3c25](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/vxl_file.h)|
|3rdParty/xcc/misc/win_handle.cpp|—|[ce6f97d5f4](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/win_handle.cpp)|
|3rdParty/xcc/misc/win_handle.h|—|[9d49d925d6](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/win_handle.h)|
|3rdParty/xcc/misc/xcc/data_ref.h|—|[685d4b5e69](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/xcc/data_ref.h)|
|3rdParty/xcc/misc/xcc/find_ptr.h|—|[0ec2a11928](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/xcc/find_ptr.h)|
|3rdParty/xcc/misc/xcc/string_view.h|—|[6b6484f8a3](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/xcc/string_view.h)|
|3rdParty/xcc/misc/xcc_dirs.cpp|—|[a8cb29a6e0](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/xcc_dirs.cpp)|
|3rdParty/xcc/misc/xcc_dirs.h|—|[8f374d1c10](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/xcc_dirs.h)|
|3rdParty/xcc/misc/xcc_file.h|—|[d063e38556](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/xcc_file.h)|
|3rdParty/xcc/misc/xcc_file_sh.h|—|[f2fbf69f8e](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/xcc_file_sh.h)|
|3rdParty/xcc/misc/xcc_lmd_file.h|—|[b5bde8fba5](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/xcc_lmd_file.h)|
|3rdParty/xcc/misc/xcc_lmd_file_write.cpp|—|[23fda02884](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/xcc_lmd_file_write.cpp)|
|3rdParty/xcc/misc/xcc_lmd_file_write.h|—|[4e02a8ee54](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/xcc_lmd_file_write.h)|
|3rdParty/xcc/misc/xcc_registry.cpp|—|[e14c965692](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/xcc_registry.cpp)|
|3rdParty/xcc/misc/xcc_registry.h|—|[48890e6d1a](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/misc/xcc_registry.h)|
|3rdParty/xcc/patch.70358b46858973426c1ecf204485cb2a88716217.diff|—|[497958a886](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/patch.70358b46858973426c1ecf204485cb2a88716217.diff)|
|3rdParty/xcc/vcpkg.json|—|[92d46dd95b](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/3rdParty/xcc/vcpkg.json)|
|CHANGELOG.md|[cfda1a6452](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/CHANGELOG.md)|—|
|DOCUMENT.md|[b95e074db5](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/DOCUMENT.md)|—|
|Debug/CncVxlRenderText.dll|[3551afbfed](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/Debug/CncVxlRenderText.dll)|—|
|Debug/CncVxlRenderText.lib|[daa5d8232d](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/Debug/CncVxlRenderText.lib)|—|
|FA2pp|[feb05f178d](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2pp)|—|
|FA2sp.sln|[857e5d0908](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp.sln)|—|
|FA2sp.vcxproj|[14161d70dd](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp.vcxproj)|—|
|FA2sp.vcxproj.filters|[bf36630252](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp.vcxproj.filters)|—|
|FA2sp/Algorithms/base64.cpp|[434ab3755f](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/base64.cpp)|—|
|FA2sp/Algorithms/base64.h|[71835a1e86](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/base64.h)|—|
|FA2sp/Algorithms/lcw.cpp|[3488133f57](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/lcw.cpp)|—|
|FA2sp/Algorithms/lcw.h|[a07a276719](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/lcw.h)|—|
|FA2sp/Algorithms/lcw_c.cpp|[8eca46b695](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/lcw_c.cpp)|—|
|FA2sp/Algorithms/lcw_d.cpp|[55fc393c34](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/lcw_d.cpp)|—|
|FA2sp/Algorithms/lzo.cpp|[b6c0a0c5e5](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/lzo.cpp)|—|
|FA2sp/Algorithms/lzo.h|[28e3c4b283](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/lzo.h)|—|
|FA2sp/Algorithms/lzo1x.h|[355614d06a](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/lzo1x.h)|—|
|FA2sp/Algorithms/lzo1x_c.cpp|[1032d3bd16](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/lzo1x_c.cpp)|—|
|FA2sp/Algorithms/lzo1x_d.cpp|[1d7bdfae36](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/lzo1x_d.cpp)|—|
|FA2sp/Algorithms/lzo_conf.h|[bcb8cd85fa](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/lzo_conf.h)|—|
|FA2sp/Algorithms/lzoconf.h|[7945ca86af](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/lzoconf.h)|—|
|FA2sp/Algorithms/sha1.cpp|[4d14754716](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/sha1.cpp)|—|
|FA2sp/Algorithms/sha1.h|[f03b0c548d](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/sha1.h)|—|
|FA2sp/Algorithms/sha1impl.cpp|[db79f07a11](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/sha1impl.cpp)|—|
|FA2sp/Algorithms/sha1impl.h|[5210050345](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/sha1impl.h)|—|
|FA2sp/Algorithms/sha1x86.cpp|[433bf2b608](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/sha1x86.cpp)|—|
|FA2sp/Algorithms/sha1x86.h|[8a1880c9d2](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Algorithms/sha1x86.h)|—|
|FA2sp/CncVxlRenderText.h|[eb61451149](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/CncVxlRenderText.h)|—|
|FA2sp/Ext/CAITriggerEnable/Body.cpp|[4767c4222e](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CAITriggerEnable/Body.cpp)|—|
|FA2sp/Ext/CAITriggerEnable/Body.h|[16e21dd007](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CAITriggerEnable/Body.h)|—|
|FA2sp/Ext/CAITriggerTypes/Body.cpp|[e00dbbcbeb](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CAITriggerTypes/Body.cpp)|—|
|FA2sp/Ext/CAITriggerTypes/Body.h|[cdfc175cde](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CAITriggerTypes/Body.h)|—|
|FA2sp/Ext/CAITriggerTypesEnable/Body.cpp|[650fec9d86](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CAITriggerTypesEnable/Body.cpp)|—|
|FA2sp/Ext/CAITriggerTypesEnable/Body.h|[70d6e1aed3](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CAITriggerTypesEnable/Body.h)|—|
|FA2sp/Ext/CBasic/Body.cpp|[59f7731391](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CBasic/Body.cpp)|—|
|FA2sp/Ext/CBasic/Body.h|[b88a9c0bbe](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CBasic/Body.h)|—|
|FA2sp/Ext/CCellTag/Body.cpp|[7623a15a84](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CCellTag/Body.cpp)|—|
|FA2sp/Ext/CCellTag/Body.h|[c7336f0710](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CCellTag/Body.h)|—|
|FA2sp/Ext/CChangeMapSize/Body.cpp|[e614f64c3c](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CChangeMapSize/Body.cpp)|—|
|FA2sp/Ext/CChangeMapSize/Body.h|[09e24f0666](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CChangeMapSize/Body.h)|—|
|FA2sp/Ext/CChangeMapSize/Hooks.cpp|[6b72927ea9](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CChangeMapSize/Hooks.cpp)|—|
|FA2sp/Ext/CCreateMap1/Body.cpp|[ab334703d7](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CCreateMap1/Body.cpp)|—|
|FA2sp/Ext/CCreateMap1/Body.h|[7433148c70](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CCreateMap1/Body.h)|—|
|FA2sp/Ext/CCreateMap2/Body.cpp|[4cb48f2788](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CCreateMap2/Body.cpp)|—|
|FA2sp/Ext/CCreateMap2/Body.h|[a4f7baf3ee](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CCreateMap2/Body.h)|—|
|FA2sp/Ext/CCreateMap2/Hooks.cpp|[9d047a15c0](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CCreateMap2/Hooks.cpp)|—|
|FA2sp/Ext/CCreateMap3A/Body.cpp|[04343ce434](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CCreateMap3A/Body.cpp)|—|
|FA2sp/Ext/CCreateMap3A/Body.h|[d7a9779d82](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CCreateMap3A/Body.h)|—|
|FA2sp/Ext/CCreateMap3A/Hooks.cpp|[607ee67102](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CCreateMap3A/Hooks.cpp)|—|
|FA2sp/Ext/CCreateMap3B/Body.cpp|[00c81a2940](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CCreateMap3B/Body.cpp)|—|
|FA2sp/Ext/CCreateMap3B/Body.h|[d503a5ef9f](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CCreateMap3B/Body.h)|—|
|FA2sp/Ext/CCreateMap4/Body.cpp|[05cc78e788](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CCreateMap4/Body.cpp)|—|
|FA2sp/Ext/CCreateMap4/Body.h|[f1b8584b81](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CCreateMap4/Body.h)|—|
|FA2sp/Ext/CCredits/Body.cpp|[e29896f3ef](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CCredits/Body.cpp)|—|
|FA2sp/Ext/CCredits/Body.h|[4d594d889e](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CCredits/Body.h)|—|
|FA2sp/Ext/CEasterEgg/Body.cpp|[061290202f](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CEasterEgg/Body.cpp)|—|
|FA2sp/Ext/CEasterEgg/Body.h|[0db138c293](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CEasterEgg/Body.h)|—|
|FA2sp/Ext/CEasterEgg/Hooks.cpp|[e4c20aecec](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CEasterEgg/Hooks.cpp)|—|
|FA2sp/Ext/CFinalSunApp/Body.cpp|[fed4529c20](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CFinalSunApp/Body.cpp)|—|
|FA2sp/Ext/CFinalSunApp/Body.h|[374101053d](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CFinalSunApp/Body.h)|—|
|FA2sp/Ext/CFinalSunApp/Hooks.cpp|[3017b1f6bd](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CFinalSunApp/Hooks.cpp)|—|
|FA2sp/Ext/CFinalSunDlg/Body.ObjectBrowserControl.cpp|[768f9b91e9](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CFinalSunDlg/Body.ObjectBrowserControl.cpp)|—|
|FA2sp/Ext/CFinalSunDlg/Body.cpp|[e83911152c](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CFinalSunDlg/Body.cpp)|—|
|FA2sp/Ext/CFinalSunDlg/Body.h|[32dae1f9bf](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CFinalSunDlg/Body.h)|—|
|FA2sp/Ext/CFinalSunDlg/Hooks.ObjectBrowserControl.cpp|[c2a9a7c730](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CFinalSunDlg/Hooks.ObjectBrowserControl.cpp)|—|
|FA2sp/Ext/CFinalSunDlg/Hooks.cpp|[a66895a8ad](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CFinalSunDlg/Hooks.cpp)|—|
|FA2sp/Ext/CHouses/Body.cpp|[68d4923a02](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CHouses/Body.cpp)|—|
|FA2sp/Ext/CHouses/Body.h|[ac1b7d1953](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CHouses/Body.h)|—|
|FA2sp/Ext/CHouses/Hooks.cpp|[1bf328758d](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CHouses/Hooks.cpp)|—|
|FA2sp/Ext/CINIEditor/Body.cpp|[d0f2693ce9](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CINIEditor/Body.cpp)|—|
|FA2sp/Ext/CINIEditor/Body.h|[cdc1e19cf6](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CINIEditor/Body.h)|—|
|FA2sp/Ext/CINIEditorImport/Body.cpp|[18c3a7730f](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CINIEditorImport/Body.cpp)|—|
|FA2sp/Ext/CINIEditorImport/Body.h|[fef21e48a7](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CINIEditorImport/Body.h)|—|
|FA2sp/Ext/CIsoView/Body.cpp|[eba93d60f6](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CIsoView/Body.cpp)|—|
|FA2sp/Ext/CIsoView/Body.h|[e7194de253](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CIsoView/Body.h)|—|
|FA2sp/Ext/CIsoView/Hooks.cpp|[7edf54939f](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CIsoView/Hooks.cpp)|—|
|FA2sp/Ext/CLighting/Body.cpp|[905aa12a8c](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CLighting/Body.cpp)|—|
|FA2sp/Ext/CLighting/Body.h|[36d89e636b](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CLighting/Body.h)|—|
|FA2sp/Ext/CLighting/Hooks.cpp|[0a6c8d4342](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CLighting/Hooks.cpp)|—|
|FA2sp/Ext/CLoading/Body.LoadObjects.cpp|[9f182833f8](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CLoading/Body.LoadObjects.cpp)|—|
|FA2sp/Ext/CLoading/Body.cpp|[30232c69d0](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CLoading/Body.cpp)|—|
|FA2sp/Ext/CLoading/Body.h|[28f6fcb5bb](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CLoading/Body.h)|—|
|FA2sp/Ext/CLoading/Hooks.InitPalettes.cpp|[55b827e953](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CLoading/Hooks.InitPalettes.cpp)|—|
|FA2sp/Ext/CLoading/Hooks.LoadObjects.cpp|[653ba37d65](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CLoading/Hooks.LoadObjects.cpp)|—|
|FA2sp/Ext/CLoading/Hooks.cpp|[54d092a107](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CLoading/Hooks.cpp)|—|
|FA2sp/Ext/CLoadingGraphics/Body.cpp|[2213fa5a4f](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CLoadingGraphics/Body.cpp)|—|
|FA2sp/Ext/CLoadingGraphics/Body.h|[2d41c500d4](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CLoadingGraphics/Body.h)|—|
|FA2sp/Ext/CLocal/Body.cpp|[5abf3246a5](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CLocal/Body.cpp)|—|
|FA2sp/Ext/CLocal/Body.h|[df6e7f9fb6](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CLocal/Body.h)|—|
|FA2sp/Ext/CMMX/Body.cpp|[d0c6dfccae](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMMX/Body.cpp)|—|
|FA2sp/Ext/CMMX/Body.h|[a39a4bc7cf](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMMX/Body.h)|—|
|FA2sp/Ext/CMapD/Body.cpp|[e2f3c3cab5](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMapD/Body.cpp)|—|
|FA2sp/Ext/CMapD/Body.h|[09ebdc84b1](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMapD/Body.h)|—|
|FA2sp/Ext/CMapD/Hooks.cpp|[0fd68d2342](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMapD/Hooks.cpp)|—|
|FA2sp/Ext/CMapData/Body.Pack.cpp|[c8c5c583e2](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMapData/Body.Pack.cpp)|—|
|FA2sp/Ext/CMapData/Body.cpp|[5975e419af](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMapData/Body.cpp)|—|
|FA2sp/Ext/CMapData/Body.h|[762e9be867](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMapData/Body.h)|—|
|FA2sp/Ext/CMapData/Hooks.AutoPropertyBrush.cpp|[8faab8edba](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMapData/Hooks.AutoPropertyBrush.cpp)|—|
|FA2sp/Ext/CMapData/Hooks.BuildingTypeDatas.cpp|[728492e1f3](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMapData/Hooks.BuildingTypeDatas.cpp)|—|
|FA2sp/Ext/CMapData/Hooks.cpp|[0a48a5aa12](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMapData/Hooks.cpp)|—|
|FA2sp/Ext/CMapScripts/Body.cpp|[e20505fcba](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMapScripts/Body.cpp)|—|
|FA2sp/Ext/CMapScripts/Body.h|[e9492a8ed6](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMapScripts/Body.h)|—|
|FA2sp/Ext/CMapValidator/Body.cpp|[c04770da03](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMapValidator/Body.cpp)|—|
|FA2sp/Ext/CMapValidator/Body.h|[eb57126f9a](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMapValidator/Body.h)|—|
|FA2sp/Ext/CMapValidator/Hooks.cpp|[2026ad5d02](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMapValidator/Hooks.cpp)|—|
|FA2sp/Ext/CMinimap/Body.cpp|[7aa1d4bb59](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMinimap/Body.cpp)|—|
|FA2sp/Ext/CMinimap/Body.h|[ec67d40d18](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMinimap/Body.h)|—|
|FA2sp/Ext/CMinimap/Hooks.cpp|[5e85754152](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CMinimap/Hooks.cpp)|—|
|FA2sp/Ext/CNewHouse/Body.cpp|[cccb517c99](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CNewHouse/Body.cpp)|—|
|FA2sp/Ext/CNewHouse/Body.h|[54c3303471](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CNewHouse/Body.h)|—|
|FA2sp/Ext/COptions/Body.cpp|[f1ab02a3c5](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/COptions/Body.cpp)|—|
|FA2sp/Ext/COptions/Body.h|[91996ca41c](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/COptions/Body.h)|—|
|FA2sp/Ext/CPropertyAircraft/Body.cpp|[009a9f3060](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CPropertyAircraft/Body.cpp)|—|
|FA2sp/Ext/CPropertyAircraft/Body.h|[4d8ed0b007](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CPropertyAircraft/Body.h)|—|
|FA2sp/Ext/CPropertyAircraft/Hooks.cpp|[925fef53f1](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CPropertyAircraft/Hooks.cpp)|—|
|FA2sp/Ext/CPropertyBuilding/Body.cpp|[0d2e3ea051](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CPropertyBuilding/Body.cpp)|—|
|FA2sp/Ext/CPropertyBuilding/Body.h|[ec88351d8f](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CPropertyBuilding/Body.h)|—|
|FA2sp/Ext/CPropertyBuilding/Hooks.cpp|[7d4950d7ed](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CPropertyBuilding/Hooks.cpp)|—|
|FA2sp/Ext/CPropertyInfantry/Body.cpp|[799523eab6](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CPropertyInfantry/Body.cpp)|—|
|FA2sp/Ext/CPropertyInfantry/Body.h|[bb108ad71d](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CPropertyInfantry/Body.h)|—|
|FA2sp/Ext/CPropertyInfantry/Hooks.cpp|[849ed3661b](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CPropertyInfantry/Hooks.cpp)|—|
|FA2sp/Ext/CPropertyUnit/Body.cpp|[bb744073a4](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CPropertyUnit/Body.cpp)|—|
|FA2sp/Ext/CPropertyUnit/Body.h|[80822b65cb](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CPropertyUnit/Body.h)|—|
|FA2sp/Ext/CPropertyUnit/Hooks.cpp|[2c0ac829a1](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CPropertyUnit/Hooks.cpp)|—|
|FA2sp/Ext/CRandomTree/Body.cpp|[e122699970](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CRandomTree/Body.cpp)|—|
|FA2sp/Ext/CRandomTree/Body.h|[f889a76ade](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CRandomTree/Body.h)|—|
|FA2sp/Ext/CRandomTree/Hooks.cpp|[cdc5ff1921](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CRandomTree/Hooks.cpp)|—|
|FA2sp/Ext/CSaveOption/Body.cpp|[6e39ace780](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CSaveOption/Body.cpp)|—|
|FA2sp/Ext/CSaveOption/Body.h|[a6061a23cd](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CSaveOption/Body.h)|—|
|FA2sp/Ext/CScriptTypes/Body.CurrentScript.cpp|[f1aa1a9783](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CScriptTypes/Body.CurrentScript.cpp)|—|
|FA2sp/Ext/CScriptTypes/Body.cpp|[36a930cf6a](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CScriptTypes/Body.cpp)|—|
|FA2sp/Ext/CScriptTypes/Body.h|[52f91b2450](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CScriptTypes/Body.h)|—|
|FA2sp/Ext/CScriptTypes/Functional.h|[d9b4b4bdc6](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CScriptTypes/Functional.h)|—|
|FA2sp/Ext/CScriptTypes/Hooks.cpp|[6be1c78abe](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CScriptTypes/Hooks.cpp)|—|
|FA2sp/Ext/CScriptsSelectionDialog/Body.cpp|[e07874098a](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CScriptsSelectionDialog/Body.cpp)|—|
|FA2sp/Ext/CScriptsSelectionDialog/Body.h|[cd6c69c812](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CScriptsSelectionDialog/Body.h)|—|
|FA2sp/Ext/CSearchWaypoint/Body.cpp|[1631549cba](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CSearchWaypoint/Body.cpp)|—|
|FA2sp/Ext/CSearchWaypoint/Body.h|[405738c207](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CSearchWaypoint/Body.h)|—|
|FA2sp/Ext/CSingleplayerSettings/Body.cpp|[fc6f4572e6](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CSingleplayerSettings/Body.cpp)|—|
|FA2sp/Ext/CSingleplayerSettings/Body.h|[bf4b13bfba](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CSingleplayerSettings/Body.h)|—|
|FA2sp/Ext/CSingleplayerSettings/Hooks.cpp|[cb4428e163](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CSingleplayerSettings/Hooks.cpp)|—|
|FA2sp/Ext/CSpecialFlags/Body.cpp|[645469fdf1](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CSpecialFlags/Body.cpp)|—|
|FA2sp/Ext/CSpecialFlags/Body.h|[377ea24fbb](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CSpecialFlags/Body.h)|—|
|FA2sp/Ext/CTags/Body.cpp|[d9857addc6](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTags/Body.cpp)|—|
|FA2sp/Ext/CTags/Body.h|[933b91439b](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTags/Body.h)|—|
|FA2sp/Ext/CTaskforce/Body.cpp|[3fb545283a](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTaskforce/Body.cpp)|—|
|FA2sp/Ext/CTaskforce/Body.h|[dfa847e30a](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTaskforce/Body.h)|—|
|FA2sp/Ext/CTaskforce/Hooks.cpp|[93d27c4c0b](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTaskforce/Hooks.cpp)|—|
|FA2sp/Ext/CTeamTypes/Body.cpp|[2546bc48cb](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTeamTypes/Body.cpp)|—|
|FA2sp/Ext/CTeamTypes/Body.h|[aa4e634a21](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTeamTypes/Body.h)|—|
|FA2sp/Ext/CTeamTypes/Hooks.cpp|[8bda318e98](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTeamTypes/Hooks.cpp)|—|
|FA2sp/Ext/CTileSetBrowserFrame/Body.cpp|[de022d2238](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTileSetBrowserFrame/Body.cpp)|—|
|FA2sp/Ext/CTileSetBrowserFrame/Body.h|[0cef2c3c4a](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTileSetBrowserFrame/Body.h)|—|
|FA2sp/Ext/CTileSetBrowserFrame/Hooks.cpp|[43b0869908](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTileSetBrowserFrame/Hooks.cpp)|—|
|FA2sp/Ext/CTileSetBrowserFrame/TabPages/TriggerSort.cpp|[c4cfb81b72](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTileSetBrowserFrame/TabPages/TriggerSort.cpp)|—|
|FA2sp/Ext/CTileSetBrowserFrame/TabPages/TriggerSort.h|[9cbc44cff9](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTileSetBrowserFrame/TabPages/TriggerSort.h)|—|
|FA2sp/Ext/CTileSetBrowserView/Body.cpp|[0bd35e77a8](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTileSetBrowserView/Body.cpp)|—|
|FA2sp/Ext/CTileSetBrowserView/Body.h|[c06f998554](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTileSetBrowserView/Body.h)|—|
|FA2sp/Ext/CTileSetBrowserView/Hooks.cpp|[046a9338b9](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTileSetBrowserView/Hooks.cpp)|—|
|FA2sp/Ext/CTriggerAction/Body.cpp|[bc04153ae9](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTriggerAction/Body.cpp)|—|
|FA2sp/Ext/CTriggerAction/Body.h|[3c1ef88f17](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTriggerAction/Body.h)|—|
|FA2sp/Ext/CTriggerAction/Hooks.cpp|[31b37eaba9](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTriggerAction/Hooks.cpp)|—|
|FA2sp/Ext/CTriggerEvent/Body.cpp|[cd6e6a5c87](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTriggerEvent/Body.cpp)|—|
|FA2sp/Ext/CTriggerEvent/Body.h|[16243c8a4f](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTriggerEvent/Body.h)|—|
|FA2sp/Ext/CTriggerFrame/Body.cpp|[7a51bd01e3](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTriggerFrame/Body.cpp)|—|
|FA2sp/Ext/CTriggerFrame/Body.h|[bf779446a7](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTriggerFrame/Body.h)|—|
|FA2sp/Ext/CTriggerFrame/Hooks.cpp|[477c61c074](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTriggerFrame/Hooks.cpp)|—|
|FA2sp/Ext/CTriggerOption/Body.cpp|[c52dac346a](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTriggerOption/Body.cpp)|—|
|FA2sp/Ext/CTriggerOption/Body.h|[28f08c6dad](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTriggerOption/Body.h)|—|
|FA2sp/Ext/CTriggerOption/Hooks.cpp|[e914f9c9de](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CTriggerOption/Hooks.cpp)|—|
|FA2sp/Ext/CUpdateProgress/Body.cpp|[eb2802a860](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CUpdateProgress/Body.cpp)|—|
|FA2sp/Ext/CUpdateProgress/Body.h|[54b6e1ab9a](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/CUpdateProgress/Body.h)|—|
|FA2sp/Ext/FA2Expand.cpp|[a9439885de](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/FA2Expand.cpp)|—|
|FA2sp/Ext/FA2Expand.h|[a59adad836](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Ext/FA2Expand.h)|—|
|FA2sp/ExtraWindow/CAllieEditor/CAllieEditor.cpp|[4e90b6de78](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/ExtraWindow/CAllieEditor/CAllieEditor.cpp)|—|
|FA2sp/ExtraWindow/CAllieEditor/CAllieEditor.h|[341b68f017](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/ExtraWindow/CAllieEditor/CAllieEditor.h)|—|
|FA2sp/ExtraWindow/CAllieEditor/CAllieEditor.rc|[8184d2f32b](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/ExtraWindow/CAllieEditor/CAllieEditor.rc)|—|
|FA2sp/ExtraWindow/CObjectSearch/CObjectSearch.cpp|[083a460fad](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/ExtraWindow/CObjectSearch/CObjectSearch.cpp)|—|
|FA2sp/ExtraWindow/CObjectSearch/CObjectSearch.h|[3528df6338](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/ExtraWindow/CObjectSearch/CObjectSearch.h)|—|
|FA2sp/ExtraWindow/CObjectSearch/CObjectSearch.rc|[7cacbeb274](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/ExtraWindow/CObjectSearch/CObjectSearch.rc)|—|
|FA2sp/ExtraWindow/CObjectSearch/Hooks.cpp|[45e00e7d4e](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/ExtraWindow/CObjectSearch/Hooks.cpp)|—|
|FA2sp/ExtraWindow/CTileManager/CTileManager.cpp|[63839dcd08](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/ExtraWindow/CTileManager/CTileManager.cpp)|—|
|FA2sp/ExtraWindow/CTileManager/CTileManager.h|[bdd9bfffaf](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/ExtraWindow/CTileManager/CTileManager.h)|—|
|FA2sp/ExtraWindow/CTileManager/CTileManager.rc|[8dbb9fb79c](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/ExtraWindow/CTileManager/CTileManager.rc)|—|
|FA2sp/FA2sp.Constants.h|[a57753a522](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.Constants.h)|—|
|FA2sp/FA2sp.cpp|[c09f3c4b4b](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.cpp)|—|
|FA2sp/FA2sp.h|[5cdff59923](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.h)|—|
|FA2sp/FA2sp.manifest|[aaff0665e6](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.manifest)|—|
|FA2sp/FA2sp.rc|[90a1618336](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/FA2sp.rc)|—|
|FA2sp/Helpers/ControlHelpers.cpp|[8f8d592b79](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Helpers/ControlHelpers.cpp)|—|
|FA2sp/Helpers/ControlHelpers.h|[fbb60d0373](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Helpers/ControlHelpers.h)|—|
|FA2sp/Helpers/Helper.h|[e873f70dc8](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Helpers/Helper.h)|—|
|FA2sp/Helpers/InstructionSet.cpp|[46bd4b2094](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Helpers/InstructionSet.cpp)|—|
|FA2sp/Helpers/InstructionSet.h|[6c6c4a92b8](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Helpers/InstructionSet.h)|—|
|FA2sp/Helpers/MultimapHelper.cpp|[55ad052616](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Helpers/MultimapHelper.cpp)|—|
|FA2sp/Helpers/MultimapHelper.h|[c7d4fecf63](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Helpers/MultimapHelper.h)|—|
|FA2sp/Helpers/MutexHelper.cpp|[e90dffbc6f](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Helpers/MutexHelper.cpp)|—|
|FA2sp/Helpers/MutexHelper.h|[e46ab91bb4](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Helpers/MutexHelper.h)|—|
|FA2sp/Helpers/Parser.h|[d0074f22c3](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Helpers/Parser.h)|—|
|FA2sp/Helpers/STDHelpers.cpp|[9c1941ca03](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Helpers/STDHelpers.cpp)|—|
|FA2sp/Helpers/STDHelpers.h|[2dbbc533ad](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Helpers/STDHelpers.h)|—|
|FA2sp/Helpers/Templates.hpp|[3fceff3806](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Helpers/Templates.hpp)|—|
|FA2sp/Helpers/TheaterHelpers.h|[a733b665d5](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Helpers/TheaterHelpers.h)|—|
|FA2sp/Helpers/Translations.cpp|[8ec3fd9fde](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Helpers/Translations.cpp)|—|
|FA2sp/Helpers/Translations.h|[46e7efad14](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Helpers/Translations.h)|—|
|FA2sp/Hooks.Debug.cpp|[fff8011bdd](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Hooks.Debug.cpp)|—|
|FA2sp/Logger.cpp|[3f09963e29](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Logger.cpp)|—|
|FA2sp/Logger.h|[99baab3ee8](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Logger.h)|—|
|FA2sp/MFCWindow/Hooks.cpp|[824f9438ec](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/MFCWindow/Hooks.cpp)|—|
|FA2sp/Miscs/Exception.cpp|[2a98319c79](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Exception.cpp)|—|
|FA2sp/Miscs/Exception.h|[9c996e050b](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Exception.h)|—|
|FA2sp/Miscs/FileWatcher.cpp|[a445f3b1e5](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/FileWatcher.cpp)|—|
|FA2sp/Miscs/FileWatcher.h|[f54a44b720](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/FileWatcher.h)|—|
|FA2sp/Miscs/Hooks.BugFixes.cpp|[af73a091f5](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Hooks.BugFixes.cpp)|—|
|FA2sp/Miscs/Hooks.DialogStyle.cpp|[6e9972f66f](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Hooks.DialogStyle.cpp)|—|
|FA2sp/Miscs/Hooks.DirectDraw.cpp|[a06e291992](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Hooks.DirectDraw.cpp)|—|
|FA2sp/Miscs/Hooks.ExtLocalVariables.cpp|[22ad76dfbc](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Hooks.ExtLocalVariables.cpp)|—|
|FA2sp/Miscs/Hooks.ExtWaypoints.cpp|[5581d84401](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Hooks.ExtWaypoints.cpp)|—|
|FA2sp/Miscs/Hooks.FileNames.cpp|[1d8685f7b9](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Hooks.FileNames.cpp)|—|
|FA2sp/Miscs/Hooks.INI.cpp|[5f2912c6c1](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Hooks.INI.cpp)|—|
|FA2sp/Miscs/Hooks.LoadParams.cpp|[6e860a351c](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Hooks.LoadParams.cpp)|—|
|FA2sp/Miscs/Hooks.Memory.cpp|[eeb15f9123](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Hooks.Memory.cpp)|—|
|FA2sp/Miscs/Hooks.Mix.cpp|[72774d9d6b](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Hooks.Mix.cpp)|—|
|FA2sp/Miscs/Hooks.Palette.cpp|[90df51858e](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Hooks.Palette.cpp)|—|
|FA2sp/Miscs/Hooks.Performance.cpp|[b0765efdc6](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Hooks.Performance.cpp)|—|
|FA2sp/Miscs/Hooks.PreviewFix.cpp|[59e3fa1bee](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Hooks.PreviewFix.cpp)|—|
|FA2sp/Miscs/Hooks.ShpLoad.cpp|[fa8c7584e3](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Hooks.ShpLoad.cpp)|—|
|FA2sp/Miscs/Hooks.Stringtables.cpp|[f4b81c1a36](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Hooks.Stringtables.cpp)|—|
|FA2sp/Miscs/Hooks.TypeLimits.cpp|[3cdae72b4e](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Hooks.TypeLimits.cpp)|—|
|FA2sp/Miscs/MultiSelection.cpp|[e528404c2b](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/MultiSelection.cpp)|—|
|FA2sp/Miscs/MultiSelection.h|[3f72361a4a](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/MultiSelection.h)|—|
|FA2sp/Miscs/Palettes.cpp|[5a124608d7](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Palettes.cpp)|—|
|FA2sp/Miscs/Palettes.h|[f99b675aef](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/Palettes.h)|—|
|FA2sp/Miscs/PlaceHolder.cpp|[7db9d8f452](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/PlaceHolder.cpp)|—|
|FA2sp/Miscs/SaveMap.cpp|[9519b6e75a](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/SaveMap.cpp)|—|
|FA2sp/Miscs/SaveMap.h|[827897926e](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/SaveMap.h)|—|
|FA2sp/Miscs/TheaterInfo.cpp|[0e611cd1f5](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/TheaterInfo.cpp)|—|
|FA2sp/Miscs/TheaterInfo.h|[b65efd1534](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/TheaterInfo.h)|—|
|FA2sp/Miscs/VoxelDrawer.cpp|[c1b7526a52](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/VoxelDrawer.cpp)|—|
|FA2sp/Miscs/VoxelDrawer.h|[3f1fa95987](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Miscs/VoxelDrawer.h)|—|
|FA2sp/RunTime.cpp|[c2d9458e1b](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/RunTime.cpp)|—|
|FA2sp/RunTime.h|[9fcc9777d4](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/RunTime.h)|—|
|FA2sp/Source/CIsoView.cpp|[5bb56a14d0](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Source/CIsoView.cpp)|—|
|FA2sp/Source/CIsoView.h|[ecbeb5aa64](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/Source/CIsoView.h)|—|
|FA2sp/UI/CAITriggerTypes.rc|[bafaabfb89](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CAITriggerTypes.rc)|—|
|FA2sp/UI/CAircraftDialog.rc|[68fbf97d10](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CAircraftDialog.rc)|—|
|FA2sp/UI/CCreateMap2.rc|[9faa7412e9](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CCreateMap2.rc)|—|
|FA2sp/UI/CHouses.rc|[0099cdd11f](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CHouses.rc)|—|
|FA2sp/UI/CInfantryDialog.rc|[dd03b0beab](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CInfantryDialog.rc)|—|
|FA2sp/UI/CLighting.rc|[d3c2bb9e05](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CLighting.rc)|—|
|FA2sp/UI/CLoading.rc|[83d88bd8be](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CLoading.rc)|—|
|FA2sp/UI/CMapValidator.rc|[b135fbe8f4](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CMapValidator.rc)|—|
|FA2sp/UI/CMenu.rc|[62508c9f12](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CMenu.rc)|—|
|FA2sp/UI/CScriptTypes.rc|[738d3a8222](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CScriptTypes.rc)|—|
|FA2sp/UI/CSingleplayerSettings.rc|[6b4d73bd5d](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CSingleplayerSettings.rc)|—|
|FA2sp/UI/CStructureDialog.rc|[e14a077f2c](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CStructureDialog.rc)|—|
|FA2sp/UI/CTaskforce.rc|[732d3d5af1](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CTaskforce.rc)|—|
|FA2sp/UI/CTeamTypes.rc|[e647c9c4da](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CTeamTypes.rc)|—|
|FA2sp/UI/CTileBrowserFrame.DialogBar.rc|[09c2a0c10e](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CTileBrowserFrame.DialogBar.rc)|—|
|FA2sp/UI/CTriggerAction.rc|[24d5d2630d](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CTriggerAction.rc)|—|
|FA2sp/UI/CTriggerEvent.rc|[6be233689a](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CTriggerEvent.rc)|—|
|FA2sp/UI/CTriggerFrame.rc|[65f41cb3db](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CTriggerFrame.rc)|—|
|FA2sp/UI/CTriggerOption.rc|[4853a25888](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CTriggerOption.rc)|—|
|FA2sp/UI/CUnitDialog.rc|[2541a4bb1f](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/CUnitDialog.rc)|—|
|FA2sp/UI/Hooks.cpp|[3934494df3](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/FA2sp/UI/Hooks.cpp)|—|
|LICENSE|[0ad25db4bd](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/LICENSE)|—|
|LICENSE.md|—|[f288702d2f](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/LICENSE.md)|
|MFC42|[d9c904c340](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/MFC42)|—|
|MissionEditor.sln|—|[c9d2970f27](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor.sln)|
|MissionEditor/AITriggerAddDlg.cpp|—|[5f1b6e8774](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/AITriggerAddDlg.cpp)|
|MissionEditor/AITriggerAddDlg.h|—|[110e65fe45](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/AITriggerAddDlg.h)|
|MissionEditor/AITriggerTypes.cpp|—|[27fc459fbf](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/AITriggerTypes.cpp)|
|MissionEditor/AITriggerTypes.h|—|[027a4efa1b](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/AITriggerTypes.h)|
|MissionEditor/AiTriggerTypesEnable.cpp|—|[f534b8baed](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/AiTriggerTypesEnable.cpp)|
|MissionEditor/AiTriggerTypesEnable.h|—|[0cfcfb7e0f](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/AiTriggerTypesEnable.h)|
|MissionEditor/Aircraft.cpp|—|[7da02a85ec](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Aircraft.cpp)|
|MissionEditor/Aircraft.h|—|[48a9160db3](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Aircraft.h)|
|MissionEditor/All.cpp|—|[a95ce2c546](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/All.cpp)|
|MissionEditor/All.h|—|[e5b43e9630](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/All.h)|
|MissionEditor/BackCliffModifier.cpp|—|[f9a149971e](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/BackCliffModifier.cpp)|
|MissionEditor/BackCliffModifier.h|—|[114c95b6a7](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/BackCliffModifier.h)|
|MissionEditor/Basic.cpp|—|[a265b1e202](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Basic.cpp)|
|MissionEditor/Basic.h|—|[7687b583ae](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Basic.h)|
|MissionEditor/Bitmap2MapConverter.cpp|—|[82dea74454](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Bitmap2MapConverter.cpp)|
|MissionEditor/Bitmap2MapConverter.h|—|[4715abf4f2](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Bitmap2MapConverter.h)|
|MissionEditor/Building.cpp|—|[63e72a2931](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Building.cpp)|
|MissionEditor/Building.h|—|[739450d8ad](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Building.h)|
|MissionEditor/CellTag.cpp|—|[c3101680b9](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/CellTag.cpp)|
|MissionEditor/CellTag.h|—|[7b54107170](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/CellTag.h)|
|MissionEditor/ChangeSizeDlg.cpp|—|[bbcd9da240](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ChangeSizeDlg.cpp)|
|MissionEditor/ChangeSizeDlg.h|—|[51f254d16d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ChangeSizeDlg.h)|
|MissionEditor/CliffModifier.cpp|—|[bfa86d8b62](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/CliffModifier.cpp)|
|MissionEditor/CliffModifier.h|—|[0f12e03e1c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/CliffModifier.h)|
|MissionEditor/ComboUInputDlg.cpp|—|[d0bfff4411](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ComboUInputDlg.cpp)|
|MissionEditor/ComboUInputDlg.h|—|[f6e472e8b1](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ComboUInputDlg.h)|
|MissionEditor/Defines.h|—|[8fc24701af](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Defines.h)|
|MissionEditor/DownloadSession.cpp|—|[a487644e07](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/DownloadSession.cpp)|
|MissionEditor/DownloadSession.h|—|[3f6ed90d10](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/DownloadSession.h)|
|MissionEditor/DynamicGraphDlg.cpp|—|[6cad11d62f](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/DynamicGraphDlg.cpp)|
|MissionEditor/DynamicGraphDlg.h|—|[8cf4286da4](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/DynamicGraphDlg.h)|
|MissionEditor/FinalSun.cpp|—|[49e70a55dc](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/FinalSun.cpp)|
|MissionEditor/FinalSun.h|—|[e3dc5c4489](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/FinalSun.h)|
|MissionEditor/FinalSunDlg.cpp|—|[4ad441754b](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/FinalSunDlg.cpp)|
|MissionEditor/FinalSunDlg.h|—|[54bbb4c38a](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/FinalSunDlg.h)|
|MissionEditor/FloatEdit.cpp|—|[e722aaf98f](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/FloatEdit.cpp)|
|MissionEditor/FloatEdit.h|—|[ef315bf49a](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/FloatEdit.h)|
|MissionEditor/FrontCliffModifier.cpp|—|[b195d886ee](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/FrontCliffModifier.cpp)|
|MissionEditor/FrontCliffModifier.h|—|[7bf45dcd36](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/FrontCliffModifier.h)|
|MissionEditor/GlobalsDlg.cpp|—|[8c07264c23](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/GlobalsDlg.cpp)|
|MissionEditor/GlobalsDlg.h|—|[0aaff16bab](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/GlobalsDlg.h)|
|MissionEditor/Houses.cpp|—|[c0955739d8](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Houses.cpp)|
|MissionEditor/Houses.h|—|[98ffd5e81d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Houses.h)|
|MissionEditor/ImportINI.cpp|—|[d42f3e9720](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ImportINI.cpp)|
|MissionEditor/ImportINI.h|—|[1987406339](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ImportINI.h)|
|MissionEditor/Infantry.cpp|—|[7b6f9710d1](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Infantry.cpp)|
|MissionEditor/Infantry.h|—|[14ae9a8a27](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Infantry.h)|
|MissionEditor/Info.cpp|—|[5afe49579c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Info.cpp)|
|MissionEditor/Info.h|—|[5d057ce7e2](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Info.h)|
|MissionEditor/IniFile.cpp|—|[b1b1e66114](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/IniFile.cpp)|
|MissionEditor/IniFile.h|—|[bc0b8b608c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/IniFile.h)|
|MissionEditor/InputBox.cpp|—|[d81100a1be](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/InputBox.cpp)|
|MissionEditor/InputBox.h|—|[e3c5f406a9](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/InputBox.h)|
|MissionEditor/IsoPaintThread.cpp|—|[3527a21749](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/IsoPaintThread.cpp)|
|MissionEditor/IsoPaintThread.h|—|[69abef7b9c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/IsoPaintThread.h)|
|MissionEditor/IsoView.cpp|—|[a7e2bdc119](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/IsoView.cpp)|
|MissionEditor/IsoView.h|—|[0a56abbfde](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/IsoView.h)|
|MissionEditor/Lighting.cpp|—|[42b015d732](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Lighting.cpp)|
|MissionEditor/Lighting.h|—|[a371a1d70b](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Lighting.h)|
|MissionEditor/LineDrawer.cpp|—|[a7d9ce59c0](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/LineDrawer.cpp)|
|MissionEditor/LineDrawer.h|—|[550b24c49e](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/LineDrawer.h)|
|MissionEditor/Loading.cpp|—|[31a194cc6e](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Loading.cpp)|
|MissionEditor/Loading.h|—|[eb0789056e](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Loading.h)|
|MissionEditor/MMXSavingOptionsDlg.cpp|—|[80af27f73d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MMXSavingOptionsDlg.cpp)|
|MissionEditor/MMXSavingOptionsDlg.h|—|[783b5a2554](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MMXSavingOptionsDlg.h)|
|MissionEditor/Macros.h|—|[e1215e9a71](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Macros.h)|
|MissionEditor/MapCode.cpp|—|[aad82c0ffa](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MapCode.cpp)|
|MissionEditor/MapCode.h|—|[ab017d4186](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MapCode.h)|
|MissionEditor/MapD.cpp|—|[238fa46add](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MapD.cpp)|
|MissionEditor/MapD.h|—|[334cb3d7ab](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MapD.h)|
|MissionEditor/MapData.cpp|—|[1f853c458d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MapData.cpp)|
|MissionEditor/MapData.h|—|[4a8b90fbaa](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MapData.h)|
|MissionEditor/MapLoadingDlg.cpp|—|[dad0c4268d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MapLoadingDlg.cpp)|
|MissionEditor/MapLoadingDlg.h|—|[ff99f14a67](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MapLoadingDlg.h)|
|MissionEditor/MapModifier.cpp|—|[57fe456e8c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MapModifier.cpp)|
|MissionEditor/MapModifier.h|—|[06cb7b478d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MapModifier.h)|
|MissionEditor/MapOpenDialog.cpp|—|[07b70aa979](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MapOpenDialog.cpp)|
|MissionEditor/MapOpenDialog.h|—|[f478162baa](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MapOpenDialog.h)|
|MissionEditor/MapTool.h|—|[60bab552d0](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MapTool.h)|
|MissionEditor/MapValidator.cpp|—|[771a7c6b93](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MapValidator.cpp)|
|MissionEditor/MapValidator.h|—|[7097b2702e](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MapValidator.h)|
|MissionEditor/MiniMap.cpp|—|[69f5b01d9c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MiniMap.cpp)|
|MissionEditor/MiniMap.h|—|[58932619a1](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MiniMap.h)|
|MissionEditor/MissionEditor.rc|—|[b9e3f0ca0e](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MissionEditor.rc)|
|MissionEditor/MissionEditor.vcxproj|—|[544ff61b8f](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MissionEditor.vcxproj)|
|MissionEditor/MissionEditor.vcxproj.filters|—|[0f0da59724](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MissionEditor.vcxproj.filters)|
|MissionEditor/MultiSaveOptionsDlg.cpp|—|[dc9d3bb78e](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MultiSaveOptionsDlg.cpp)|
|MissionEditor/MultiSaveOptionsDlg.h|—|[0e0bcd4afc](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MultiSaveOptionsDlg.h)|
|MissionEditor/MyComboBox.cpp|—|[a3efe6e092](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MyComboBox.cpp)|
|MissionEditor/MyComboBox.h|—|[500e3dbdf3](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MyComboBox.h)|
|MissionEditor/MyViewFrame.cpp|—|[7f7cbbd7cf](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MyViewFrame.cpp)|
|MissionEditor/MyViewFrame.h|—|[462a19481f](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/MyViewFrame.h)|
|MissionEditor/NewMap.cpp|—|[7bb821de3d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/NewMap.cpp)|
|MissionEditor/NewMap.h|—|[a65147e8bb](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/NewMap.h)|
|MissionEditor/NewMapCreateDlg.cpp|—|[2da20b7a5c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/NewMapCreateDlg.cpp)|
|MissionEditor/NewMapCreateDlg.h|—|[6c42f3e765](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/NewMapCreateDlg.h)|
|MissionEditor/NewMapCreateNewDlg.cpp|—|[972bcfd8e5](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/NewMapCreateNewDlg.cpp)|
|MissionEditor/NewMapCreateNewDlg.h|—|[0951e0cb12](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/NewMapCreateNewDlg.h)|
|MissionEditor/NewMapImportDlg.cpp|—|[de615a9b64](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/NewMapImportDlg.cpp)|
|MissionEditor/NewMapImportDlg.h|—|[2d0228c01d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/NewMapImportDlg.h)|
|MissionEditor/NewMapSpDlg.cpp|—|[379ac17de8](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/NewMapSpDlg.cpp)|
|MissionEditor/NewMapSpDlg.h|—|[90c42064d5](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/NewMapSpDlg.h)|
|MissionEditor/NewMapTypeDlg.cpp|—|[5e27156683](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/NewMapTypeDlg.cpp)|
|MissionEditor/NewMapTypeDlg.h|—|[7467169c5a](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/NewMapTypeDlg.h)|
|MissionEditor/NewRA2HouseDlg.cpp|—|[394e60ad11](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/NewRA2HouseDlg.cpp)|
|MissionEditor/NewRA2HouseDlg.h|—|[0673a1b974](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/NewRA2HouseDlg.h)|
|MissionEditor/OpenMapDialog.cpp|—|[83787babbf](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/OpenMapDialog.cpp)|
|MissionEditor/OpenMapDialog.h|—|[1ad98aa63e](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/OpenMapDialog.h)|
|MissionEditor/ProgressDlg.cpp|—|[0b83171309](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ProgressDlg.cpp)|
|MissionEditor/ProgressDlg.h|—|[1456db5379](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ProgressDlg.h)|
|MissionEditor/PropertySheets/Common.props|—|[cc6956be15](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/PropertySheets/Common.props)|
|MissionEditor/PropertySheets/Debug.props|—|[fac5737bab](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/PropertySheets/Debug.props)|
|MissionEditor/PropertySheets/Distribution.props|—|[65a9f22a14](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/PropertySheets/Distribution.props)|
|MissionEditor/PropertySheets/FinalAlert2.props|—|[5ea42f5938](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/PropertySheets/FinalAlert2.props)|
|MissionEditor/PropertySheets/FinalAlert2YR.props|—|[33d68f2ba6](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/PropertySheets/FinalAlert2YR.props)|
|MissionEditor/PropertySheets/FinalSun.props|—|[69068dabf5](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/PropertySheets/FinalSun.props)|
|MissionEditor/PropertySheets/Release.props|—|[0e155dc557](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/PropertySheets/Release.props)|
|MissionEditor/PropertySheets/Tests.props|—|[a96b067d74](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/PropertySheets/Tests.props)|
|MissionEditor/PropertySheets/force_utf8.manifest|—|[ceeb4d0655](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/PropertySheets/force_utf8.manifest)|
|MissionEditor/RTPDlg.cpp|—|[84dbf0b171](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/RTPDlg.cpp)|
|MissionEditor/RTPDlg.h|—|[18a6a6c649](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/RTPDlg.h)|
|MissionEditor/RightFrame.cpp|—|[2f3e14c5b3](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/RightFrame.cpp)|
|MissionEditor/RightFrame.h|—|[76e1a0be06](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/RightFrame.h)|
|MissionEditor/SaveMapOptionsDlg.cpp|—|[2db045f293](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/SaveMapOptionsDlg.cpp)|
|MissionEditor/SaveMapOptionsDlg.h|—|[a90f1d6c90](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/SaveMapOptionsDlg.h)|
|MissionEditor/SavingDlg.cpp|—|[2f1684fcc6](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/SavingDlg.cpp)|
|MissionEditor/SavingDlg.h|—|[98204948ab](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/SavingDlg.h)|
|MissionEditor/ScriptTypes.cpp|—|[a341e004aa](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ScriptTypes.cpp)|
|MissionEditor/ScriptTypes.h|—|[632d1e2669](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ScriptTypes.h)|
|MissionEditor/SearchWaypointDlg.cpp|—|[a344356c3d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/SearchWaypointDlg.cpp)|
|MissionEditor/SearchWaypointDlg.h|—|[6cb34b55c7](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/SearchWaypointDlg.h)|
|MissionEditor/ShutDownDlg.cpp|—|[56f98d1ccd](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ShutDownDlg.cpp)|
|MissionEditor/ShutDownDlg.h|—|[24a019d803](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ShutDownDlg.h)|
|MissionEditor/SingleplayerSettings.cpp|—|[408df3945d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/SingleplayerSettings.cpp)|
|MissionEditor/SingleplayerSettings.h|—|[835e23f740](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/SingleplayerSettings.h)|
|MissionEditor/SpecialFlags.cpp|—|[2030be1ed0](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/SpecialFlags.cpp)|
|MissionEditor/SpecialFlags.h|—|[e02146e333](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/SpecialFlags.h)|
|MissionEditor/StdAfx.cpp|—|[e687021336](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/StdAfx.cpp)|
|MissionEditor/StdAfx.h|—|[456a46f09d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/StdAfx.h)|
|MissionEditor/Structs.h|—|[d536611d27](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Structs.h)|
|MissionEditor/TSOptions.cpp|—|[5a5944b530](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TSOptions.cpp)|
|MissionEditor/TSOptions.h|—|[329cfd7107](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TSOptions.h)|
|MissionEditor/Tags.cpp|—|[36a7328a33](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Tags.cpp)|
|MissionEditor/Tags.h|—|[2371db62d8](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Tags.h)|
|MissionEditor/TaskForce.cpp|—|[16a1a48498](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TaskForce.cpp)|
|MissionEditor/TaskForce.h|—|[e84716aa0d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TaskForce.h)|
|MissionEditor/TeamTypes.cpp|—|[3fb24f3590](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TeamTypes.cpp)|
|MissionEditor/TeamTypes.h|—|[f6973724f3](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TeamTypes.h)|
|MissionEditor/TerrainDlg.cpp|—|[23f7a681c5](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TerrainDlg.cpp)|
|MissionEditor/TerrainDlg.h|—|[5b2206dec3](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TerrainDlg.h)|
|MissionEditor/TerrainModifier.cpp|—|[38574b2b8d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TerrainModifier.cpp)|
|MissionEditor/TerrainModifier.h|—|[ef2a9d179b](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TerrainModifier.h)|
|MissionEditor/TextDrawer.cpp|—|[c878715cc0](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TextDrawer.cpp)|
|MissionEditor/TextDrawer.h|—|[99fdc86ef3](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TextDrawer.h)|
|MissionEditor/TileSetBrowserFrame.cpp|—|[fcdf219c7d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TileSetBrowserFrame.cpp)|
|MissionEditor/TileSetBrowserFrame.h|—|[7b36572a3d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TileSetBrowserFrame.h)|
|MissionEditor/TileSetBrowserView.cpp|—|[36948049a0](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TileSetBrowserView.cpp)|
|MissionEditor/TileSetBrowserView.h|—|[a641223093](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TileSetBrowserView.h)|
|MissionEditor/TipDlg.cpp|—|[ba780655e5](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TipDlg.cpp)|
|MissionEditor/TipDlg.h|—|[bccf4a4558](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TipDlg.h)|
|MissionEditor/ToolSettingsBar.cpp|—|[d6a65e3e46](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ToolSettingsBar.cpp)|
|MissionEditor/ToolSettingsBar.h|—|[81daa98f59](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ToolSettingsBar.h)|
|MissionEditor/Trees.cpp|—|[d27c7c50a3](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Trees.cpp)|
|MissionEditor/Trees.h|—|[2c35dad3e3](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Trees.h)|
|MissionEditor/TriggerActionsDlg.cpp|—|[388ca65f17](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TriggerActionsDlg.cpp)|
|MissionEditor/TriggerActionsDlg.h|—|[ad213b8e0f](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TriggerActionsDlg.h)|
|MissionEditor/TriggerEditorDlg.cpp|—|[e50af2e10d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TriggerEditorDlg.cpp)|
|MissionEditor/TriggerEditorDlg.h|—|[ae333e1c2c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TriggerEditorDlg.h)|
|MissionEditor/TriggerEventsDlg.cpp|—|[5565109a76](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TriggerEventsDlg.cpp)|
|MissionEditor/TriggerEventsDlg.h|—|[5345a048bf](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TriggerEventsDlg.h)|
|MissionEditor/TriggerOptionsDlg.cpp|—|[3c40214338](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TriggerOptionsDlg.cpp)|
|MissionEditor/TriggerOptionsDlg.h|—|[b9641fdd69](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TriggerOptionsDlg.h)|
|MissionEditor/Triggers.cpp|—|[bd8137dddd](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Triggers.cpp)|
|MissionEditor/Triggers.h|—|[451e6dda2a](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Triggers.h)|
|MissionEditor/Tube.cpp|—|[dfa5a401ad](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Tube.cpp)|
|MissionEditor/Tube.h|—|[dfdcbc6376](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Tube.h)|
|MissionEditor/TubeTool.cpp|—|[5c9c8ffc48](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TubeTool.cpp)|
|MissionEditor/TubeTool.h|—|[bb11779980](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/TubeTool.h)|
|MissionEditor/Unit.cpp|—|[42b716b7d5](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Unit.cpp)|
|MissionEditor/Unit.h|—|[e19128698c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Unit.h)|
|MissionEditor/UserScriptsDlg.cpp|—|[a932135489](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/UserScriptsDlg.cpp)|
|MissionEditor/UserScriptsDlg.h|—|[f04f550e3f](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/UserScriptsDlg.h)|
|MissionEditor/Vec2.h|—|[2876ff8160](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Vec2.h)|
|MissionEditor/ViewObjects.cpp|—|[46dbdb7c19](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ViewObjects.cpp)|
|MissionEditor/ViewObjects.h|—|[a431e83556](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ViewObjects.h)|
|MissionEditor/WaypointID.cpp|—|[8d59d70b0a](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/WaypointID.cpp)|
|MissionEditor/WaypointID.h|—|[11f023a668](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/WaypointID.h)|
|MissionEditor/Waypoints.cpp|—|[ef9a014f0b](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Waypoints.cpp)|
|MissionEditor/Waypoints.h|—|[ab438a003b](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/Waypoints.h)|
|MissionEditor/constants.cpp|—|[76c60e956d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/constants.cpp)|
|MissionEditor/data/FinalAlert2/FAData.ini|—|[16d63d00ca](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/FAData.ini)|
|MissionEditor/data/FinalAlert2/FALanguage.ini|—|[10bb38e99a](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/FALanguage.ini)|
|MissionEditor/data/FinalAlert2/FinalAlertDefaults.ini|—|[7c4944c4bc](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/FinalAlertDefaults.ini)|
|MissionEditor/data/FinalAlert2/README.TXT|—|[8f0b0f3215](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/README.TXT)|
|MissionEditor/data/FinalAlert2/Scripts/Add Apoc Attack AI Trigger.fscript|—|[f9ecd0f61d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/Add%20Apoc%20Attack%20AI%20Trigger.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/Add Prism + Mirage Attack AI Trigger.fscript|—|[c32a6e0d9c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/Add%20Prism%20+%20Mirage%20Attack%20AI%20Trigger.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/Add Reveal Map Debug Trigger.fscript|—|[80279e9226](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/Add%20Reveal%20Map%20Debug%20Trigger.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/Create Afternoon Lighting.fscript|—|[8a14e0f039](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/Create%20Afternoon%20Lighting.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/Create Evening Lighting.fscript|—|[e11953df31](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/Create%20Evening%20Lighting.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/Create Morning Lighting.fscript|—|[85f3bd1562](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/Create%20Morning%20Lighting.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/Create Night Lighting.fscript|—|[2c8cef5665](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/Create%20Night%20Lighting.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/Enlarge Map by 50x50.fscript|—|[dbb15ead8b](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/Enlarge%20Map%20by%2050x50.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/List Objects.fscript|—|[92074f7f47](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/List%20Objects.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/List general map stats.fscript|—|[aa2e083f63](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/List%20general%20map%20stats.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/MP Move 4 starting points into corners.fscript|—|[1014d398fa](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/MP%20Move%204%20starting%20points%20into%20corners.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/Make all aircraft recruitable.fscript|—|[76a8bf5c01](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/Make%20all%20aircraft%20recruitable.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/Make all infantry recruitable.fscript|—|[d073a1d34d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/Make%20all%20infantry%20recruitable.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/Make all units recruitable.fscript|—|[98aaaef2c0](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/Make%20all%20units%20recruitable.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/Random Aircraft facing.fscript|—|[c433d917d2](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/Random%20Aircraft%20facing.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/Random Infantry Facing.fscript|—|[de692c4cf3](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/Random%20Infantry%20Facing.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/Random Unit Facing.fscript|—|[34c5967a92](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/Random%20Unit%20Facing.fscript)|
|MissionEditor/data/FinalAlert2/Scripts/TEST TreesAroundPoint.fscript|—|[3019dade76](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/Scripts/TEST%20TreesAroundPoint.fscript)|
|MissionEditor/data/FinalAlert2/StdMapRA2.ini|—|[c44584a016](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/StdMapRA2.ini)|
|MissionEditor/data/FinalAlert2/TIPS.DEU|—|[76fcb5e46a](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/TIPS.DEU)|
|MissionEditor/data/FinalAlert2/TIPS.ENG|—|[b195f8e41f](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/TIPS.ENG)|
|MissionEditor/data/FinalAlert2/marble.mix|—|[134cc0c605](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/marble.mix)|
|MissionEditor/data/FinalAlert2/show_appdata.bat|—|[1b7fce4eff](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/show_appdata.bat)|
|MissionEditor/data/FinalAlert2/show_log.bat|—|[e6825075e7](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalAlert2/show_log.bat)|
|MissionEditor/data/FinalSun/FSData.ini|—|[ef65e5323a](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/FSData.ini)|
|MissionEditor/data/FinalSun/FSLanguage.ini|—|[fb606ec5a0](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/FSLanguage.ini)|
|MissionEditor/data/FinalSun/FinalSunDefaults.ini|—|[9b5205547f](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/FinalSunDefaults.ini)|
|MissionEditor/data/FinalSun/README.TXT|—|[1ee828770a](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/README.TXT)|
|MissionEditor/data/FinalSun/Scripts/Add Reveal Map Debug Trigger.fscript|—|[1e789660f7](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/Add%20Reveal%20Map%20Debug%20Trigger.fscript)|
|MissionEditor/data/FinalSun/Scripts/After Glow.fscript|—|[3e127b067a](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/After%20Glow.fscript)|
|MissionEditor/data/FinalSun/Scripts/Create Afternoon Lighting.fscript|—|[ecfaff9c00](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/Create%20Afternoon%20Lighting.fscript)|
|MissionEditor/data/FinalSun/Scripts/Create Evening Lighting.fscript|—|[805ab3258f](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/Create%20Evening%20Lighting.fscript)|
|MissionEditor/data/FinalSun/Scripts/Create Morning Lighting.fscript|—|[c41fca5a36](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/Create%20Morning%20Lighting.fscript)|
|MissionEditor/data/FinalSun/Scripts/Create Night Lighting.fscript|—|[13fce80d02](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/Create%20Night%20Lighting.fscript)|
|MissionEditor/data/FinalSun/Scripts/Day Night Loop (TS) sno.fscript|—|[1338f1d72b](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/Day%20Night%20Loop%20(TS)%20sno.fscript)|
|MissionEditor/data/FinalSun/Scripts/Day-Night Loop.fscript|—|[42a8e7f9bb](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/Day-Night%20Loop.fscript)|
|MissionEditor/data/FinalSun/Scripts/Enlarge Map by 100x100.fscript|—|[558c25be81](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/Enlarge%20Map%20by%20100x100.fscript)|
|MissionEditor/data/FinalSun/Scripts/Enlarge Map by 50x50.fscript|—|[71b8c7b507](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/Enlarge%20Map%20by%2050x50.fscript)|
|MissionEditor/data/FinalSun/Scripts/InVisLmps.fscript|—|[1ff677bc9a](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/InVisLmps.fscript)|
|MissionEditor/data/FinalSun/Scripts/List Objects.fscript|—|[90f1a2c7a1](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/List%20Objects.fscript)|
|MissionEditor/data/FinalSun/Scripts/List general map stats.fscript|—|[108a303e2b](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/List%20general%20map%20stats.fscript)|
|MissionEditor/data/FinalSun/Scripts/MP Move 4 starting points into corners.fscript|—|[63fc5d9ba0](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/MP%20Move%204%20starting%20points%20into%20corners.fscript)|
|MissionEditor/data/FinalSun/Scripts/Make all aircraft recruitable.fscript|—|[fc336a47a1](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/Make%20all%20aircraft%20recruitable.fscript)|
|MissionEditor/data/FinalSun/Scripts/Make all infantry recruitable.fscript|—|[098c72f7cf](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/Make%20all%20infantry%20recruitable.fscript)|
|MissionEditor/data/FinalSun/Scripts/Make all units recruitable.fscript|—|[a331a11daf](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/Make%20all%20units%20recruitable.fscript)|
|MissionEditor/data/FinalSun/Scripts/Random Aircraft facing.fscript|—|[2c04b3f45c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/Random%20Aircraft%20facing.fscript)|
|MissionEditor/data/FinalSun/Scripts/Random Infantry Facing.fscript|—|[0049e01c0d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/Random%20Infantry%20Facing.fscript)|
|MissionEditor/data/FinalSun/Scripts/Random Unit Facing.fscript|—|[d82e2412a3](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/Scripts/Random%20Unit%20Facing.fscript)|
|MissionEditor/data/FinalSun/StdMapTS.ini|—|[81c2dbaff3](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/StdMapTS.ini)|
|MissionEditor/data/FinalSun/TIPS.DEU|—|[f49e3bba76](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/TIPS.DEU)|
|MissionEditor/data/FinalSun/TIPS.ENG|—|[4305bb7924](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/TIPS.ENG)|
|MissionEditor/data/FinalSun/show_appdata.bat|—|[2ad2f4ade2](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/show_appdata.bat)|
|MissionEditor/data/FinalSun/show_log.bat|—|[26b2a839cc](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/FinalSun/show_log.bat)|
|MissionEditor/data/shared/3rdParty/licenses/lzo/copyright.txt|—|[e4df8cbdfd](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/shared/3rdParty/licenses/lzo/copyright.txt)|
|MissionEditor/data/shared/3rdParty/licenses/xcc/copyright.txt|—|[10521646f2](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/shared/3rdParty/licenses/xcc/copyright.txt)|
|MissionEditor/data/shared/3rdParty/licenses/xcc/modifications.txt|—|[d6a5010bf4](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/shared/3rdParty/licenses/xcc/modifications.txt)|
|MissionEditor/data/shared/Changelog.txt|—|[801235e532](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/shared/Changelog.txt)|
|MissionEditor/data/shared/voxel_normal_tables.bin|—|[6588fe433a](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/data/shared/voxel_normal_tables.bin)|
|MissionEditor/functions.cpp|—|[6eb0226dd4](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/functions.cpp)|
|MissionEditor/functions.h|—|[6b738afa40](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/functions.h)|
|MissionEditor/inlines.h|—|[bf91a6f5ef](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/inlines.h)|
|MissionEditor/ovrlinline.h|—|[17062380a2](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/ovrlinline.h)|
|MissionEditor/res/BMP00005.BMP|—|[d8b3cc129a](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/BMP00005.BMP)|
|MissionEditor/res/DBGMAP.BMP|—|[de6915600e](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/DBGMAP.BMP)|
|MissionEditor/res/FinalAlert2.ico|—|[06b4f22ea9](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/FinalAlert2.ico)|
|MissionEditor/res/FinalAlert2YR.ico|—|[1a8b187159](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/FinalAlert2YR.ico)|
|MissionEditor/res/FinalSun.ico|—|[6eea0e0dda](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/FinalSun.ico)|
|MissionEditor/res/FinalSun.rc2|—|[03e4f378e4](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/FinalSun.rc2)|
|MissionEditor/res/IDR_MAIN.ICO|—|[ee9d6b217c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/IDR_MAIN.ICO)|
|MissionEditor/res/LITEBULB.BMP|—|[7e0e75ca47](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/LITEBULB.BMP)|
|MissionEditor/res/MV_PROBL.BMP|—|[3bde6c29dd](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/MV_PROBL.BMP)|
|MissionEditor/res/Toolbar.bmp|—|[f8137dde82](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/Toolbar.bmp)|
|MissionEditor/res/celltag_ra2.bmp|—|[cf5ac3251c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/celltag_ra2.bmp)|
|MissionEditor/res/celltag_ts.bmp|—|[72e49f5253](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/celltag_ts.bmp)|
|MissionEditor/res/clifftoo.bmp|—|[1111c179ba](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/clifftoo.bmp)|
|MissionEditor/res/ra2_arrow.cur|—|[6abf401075](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/ra2_arrow.cur)|
|MissionEditor/res/scrollcursor_ra2.bmp|—|[1d4b5b1f82](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/scrollcursor_ra2.bmp)|
|MissionEditor/res/scrollcursor_ts.bmp|—|[26534fa66b](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/scrollcursor_ts.bmp)|
|MissionEditor/res/terrainb.bmp|—|[48aefacb6e](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/terrainb.bmp)|
|MissionEditor/res/ts_arrow.cur|—|[e9519fa889](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/ts_arrow.cur)|
|MissionEditor/res/uacbopen.wav|—|[229dd1b211](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/uacbopen.wav)|
|MissionEditor/res/ugamclos.wav|—|[fdfb6910e6](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/ugamclos.wav)|
|MissionEditor/res/umenscol.wav|—|[a6f9d4bd7e](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/umenscol.wav)|
|MissionEditor/res/uqeue.wav|—|[c24dc52b99](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/uqeue.wav)|
|MissionEditor/res/wp_ra2.bmp|—|[41f645eecd](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/wp_ra2.bmp)|
|MissionEditor/res/wp_ts.bmp|—|[c4659f29c7](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/res/wp_ts.bmp)|
|MissionEditor/resource.h|—|[b630409ae9](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/resource.h)|
|MissionEditor/structs.cpp|—|[113f18fa66](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/structs.cpp)|
|MissionEditor/tests.cpp|—|[308959b190](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/tests.cpp)|
|MissionEditor/tests.h|—|[cc8d9eab6d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/tests.h)|
|MissionEditor/variables.cpp|—|[b335e5c709](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/variables.cpp)|
|MissionEditor/variables.h|—|[721ad1954b](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditor/variables.h)|
|MissionEditorPackLib/MissionEditorPackLib.cpp|—|[464197a98c](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditorPackLib/MissionEditorPackLib.cpp)|
|MissionEditorPackLib/MissionEditorPackLib.h|—|[0e7a50a87d](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditorPackLib/MissionEditorPackLib.h)|
|MissionEditorPackLib/MissionEditorPackLib.vcxproj|—|[32a9c48d0a](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditorPackLib/MissionEditorPackLib.vcxproj)|
|MissionEditorPackLib/MissionEditorPackLib.vcxproj.filters|—|[2e85b83ca7](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditorPackLib/MissionEditorPackLib.vcxproj.filters)|
|MissionEditorPackLib/MissionEditorPackLib.vcxproj.user|—|[88a550947e](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditorPackLib/MissionEditorPackLib.vcxproj.user)|
|MissionEditorPackLib/Vec3.h|—|[70a59691ff](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditorPackLib/Vec3.h)|
|MissionEditorPackLib/VoxelNormals.cpp|—|[97e42814ff](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditorPackLib/VoxelNormals.cpp)|
|MissionEditorPackLib/VoxelNormals.h|—|[b589cb3d58](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/MissionEditorPackLib/VoxelNormals.h)|
|README.md|[85d1b22930](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/README.md)|[b8ad42ee77](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/README.md)|
|Release/CncVxlRenderText.dll|[3551afbfed](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/Release/CncVxlRenderText.dll)|—|
|Release/CncVxlRenderText.lib|[daa5d8232d](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/Release/CncVxlRenderText.lib)|—|
|UNEXPLORED.md|[64b2ccc397](https://github.com/secsome/FA2sp/blob/85146db0a81eb76caa9ed071bfcd23fd024971eb/UNEXPLORED.md)|—|
|scripts/build_and_distribute.bat|—|[23d792a76b](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/scripts/build_and_distribute.bat)|
|scripts/install_sources_for_distribution.bat|—|[84bf48eaef](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/scripts/install_sources_for_distribution.bat)|
|scripts/zip_3rdParty_sources.bat|—|[cf3016c5bf](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/scripts/zip_3rdParty_sources.bat)|
|scripts/zip_sources.bat|—|[8f73f514db](https://github.com/secsome/FA2sp_Remastered/blob/06ddcf452020d5eb402e1a7b78830f08cb0fff5d/scripts/zip_sources.bat)|
