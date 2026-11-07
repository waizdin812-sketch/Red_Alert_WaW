# -*- coding: utf-8 -*-
"""路径配置文件

将项目中所有本地文件路径集中管理，避免各文件中硬编码路径。
使用方式：在主文件中创建 PathConfig 实例，传递给各 Mixin / 子模块。
"""
import os

COUNTRY_FLAG_NAMES = {
    '法兰西与西非': '法兰西共和国', '德意志帝国': '德意志联邦',
    '红海酋长国': '苏维埃北非', '新月抵抗联盟': '阿拉伯联盟',
    '巴尔干邦联国': '苏维埃巴尔干', '北海联合政府': '北欧联合政府',
    '随机隐秘部队': '共产国际',
}

# 当前启动器自身版本。窗口标题、更新检查和日志统一使用这一处配置。
LAUNCHER_VERSION = '1.45'

# Timeline design viewport in logical pixels at 2560x1600 / 150%.
TIMELINE_PAGE_BASE_WIDTH = 1000
TIMELINE_PAGE_BASE_HEIGHT = 700

# Launcher design canvas.  Keep these dimensions centralized because they are
# used for the fixed window aspect ratio and resize-based content scaling.
LAUNCHER_BASE_WIDTH = 1366
LAUNCHER_BASE_HEIGHT = 864

# 多人房间右栏：国家配置区 / 地图预览区。行数包含玩家表格、观察者和 slider。
MULTIPLAYER_ROOM_CONFIG_HEIGHT_RATIO = 0.55
MULTIPLAYER_ROOM_CONFIG_ROW_COUNT = 11
MULTIPLAYER_ROOM_CONFIG_FIXED_SPACING = 10
# Room columns use independent top margins so the configuration column can
# sit closer to the embedded navigation bar without moving the map column.
MULTIPLAYER_ROOM_LEFT_TOP_MARGIN = 10
MULTIPLAYER_ROOM_RIGHT_TOP_MARGIN = 0
MULTIPLAYER_ROOM_COMBO_FONT_ROW_FACTOR = 0.6  # 表格 combo 字号相对行高的比例
# 表格 combo 最大宽度相对行高的倍数：实际宽度 = min(所在列宽, 行高 * 该系数)。
# 行高随窗口高度等比缩放，因此 combo 随窗口“同比例放大”而不会被横向拉长；
# 最大化后列变宽时多出的空间留白，字号仍只随行高缩放、不会变得过大。
MULTIPLAYER_ROOM_COMBO_WIDTH_ROW_FACTOR = 8.0
MULTIPLAYER_ROOM_FILTER_COMBO_FONT_SIZE = 12  # 地图筛选 combo 基准字号（pt）
MULTIPLAYER_ROOM_COMBO_ARROW_RIGHT_OFFSET = 3  # 箭头向右偏移（逻辑像素，随 UI 缩放）

# 房间左侧“选择地图”列表文字的字号（pt，基准画布 1366x864，随窗口高度等比缩放）。
MULTIPLAYER_ROOM_MAP_LIST_FONT_SIZE = 12

# 房间“玩家与AI配置”区右侧游戏选项（快速游戏、超级武器等）文字的字号
# （pt，基准画布 1366x864，随窗口高度等比缩放）。原为硬编码 13，现可配置放大。
MULTIPLAYER_ROOM_OPTION_CHECK_FONT_SIZE = 14

# 地图列表行与行之间的上下间距（逻辑像素，随 UI 缩放，经 QListView::setSpacing 生效）。
# 值越大，相邻两行之间的额外空隙越大。注意：此项只控制 label 之间的额外间距，
# label 自身内部还有上下内边距（见 MULTIPLAYER_ROOM_MAP_LIST_ITEM_PADDING_V），
# 因此设成 0 后行与行之间仍会保留下边距产生的空隙。
MULTIPLAYER_ROOM_MAP_LIST_ROW_SPACING = 0

# 地图列表每个 label（列表项）内部的上下内边距（逻辑像素，随 UI 缩放）。
# 实际相邻两行文字之间的空隙 ≈ 2 × 该值 + ROW_SPACING；设为 0 时行距最紧凑
# （行高只剩文字本身的高度）。默认 8 与基础样式（QListWidget::item padding 8px）
# 在基准画布下的表现一致。
MULTIPLAYER_ROOM_MAP_LIST_ITEM_PADDING_V = 0

# 房间左侧“选择地图”区块与下方“聊天”区块的垂直高度比例（0 < ratio < 1）。
# 0.5 = 上下各占一半（默认）；0.6 = 地图占 60%、聊天占 40%。
MULTIPLAYER_ROOM_LEFT_SPLIT_MAP_RATIO = 0.65

# 房间左右分栏的宽度比例：左侧“选择地图”列占房间宽度的比例（0 < ratio < 1）。
# 0.25 = 地图列 25%、右侧“玩家与设置”列 75%（默认，与原 1:3 一致）；
# 0.3 = 地图列 30%、设置列 70%。
MULTIPLAYER_ROOM_LEFT_SPLIT_WIDTH_RATIO = 0.2

# 房间左列的最小宽度（逻辑像素，不随 UI 缩放）。左列宽度 = max(比例算出的宽度, 该值)，
# 用于在窄窗口下保护左列内容（地图列表/聊天区）不至于被压到不可用；
# 正常尺寸窗口下比例值更大时完全由 MULTIPLAYER_ROOM_LEFT_SPLIT_WIDTH_RATIO 决定。
# 设为 0 可完全放开，让比例在任意窗口宽度下精确生效（内容可能溢出）。
MULTIPLAYER_ROOM_LEFT_SPLIT_MIN_WIDTH = 150

# 国家列 combo 下拉菜单每项的上下内边距（逻辑像素，随 UI 缩放）。
# 值越小，下拉列表中每一项的上下间距越小（默认模板为 4，改为 1 后明显更紧凑）。
MULTIPLAYER_ROOM_COUNTRY_COMBO_ITEM_PADDING = 0

# 状态列对勾：纯文字字符（无边框），字符与字号均可自定义。
# 可换用 '✓'、'☑'、'✅' 等；字号（pt）随窗口高度等比缩放。
MULTIPLAYER_ROOM_STATUS_CHECK_CHAR = '✔'
MULTIPLAYER_ROOM_STATUS_CHECK_FONT_SIZE = 10

# 延迟列数字的字号（pt，基准画布 2560x1600@150%，随窗口高度等比缩放）。
# 列内只显示纯数字（不显示 "ms" 单位），悬浮提示中仍保留单位。
MULTIPLAYER_ROOM_PING_FONT_SIZE = 10

# 观察者行 label 相对玩家表格右边界的内缩间距（逻辑像素，随 UI 缩放）。
# 增大该值，观察者行右边界会比表格右边界更靠左；0 = 与表格右边界对齐。
MULTIPLAYER_ROOM_OBSERVER_RIGHT_PADDING = 200
# 国家配置表格与观察者行之间的垂直间距（逻辑像素，随 UI 缩放）。
MULTIPLAYER_ROOM_OBSERVER_VERTICAL_SPACING = 10
# 房间页面 slider 行右侧边距（逻辑像素，随 UI 缩放）。
MULTIPLAYER_ROOM_SLIDERS_RIGHT_PADDING = 30
MULTIPLAYER_ROOM_MIC_BUTTON_SIZE = 32
MULTIPLAYER_ROOM_MIC_ICON_SIZE = 26

# 玩家表格前 5 个 combo 列的宽度比例：玩家 / 国家 / 颜色 / 小队 / 位置。
# 状态、CPU、延迟三列不在此列中，保持各自固定宽度。
MULTIPLAYER_ROOM_COMBO_LIST_WIDTH_FACTOR = [8, 12, 4, 4, 4]  #  [10, 14, 4, 7, 7]

# “选择地图”与“玩家与AI配置”两个分区标题的字号（pt，基准画布 1366x864）。
# 增大这两个值即可放大对应标题文字；单人/多人房间页面共用。
# 实际渲染尺寸会随窗口高度等比缩放（与其它控件一致），所以改小窗口时
# 标题也会同比缩小。改完需要重启启动器才能生效。
MAP_SECTION_TITLE_FONT_SIZE = 15  # “选择地图”标题字号
CONFIG_SECTION_TITLE_FONT_SIZE = 15  # “玩家与AI配置”标题字号


# 单人游戏页面视觉调试参数（逻辑像素/比例）。修改这些值即可快速调整布局。
SINGLEPLAYER_MAP_WIDTH_RATIO = 0.25 # 单人游戏主页面分区比例（0 < ratio < 1）。右侧高度不含底部操作栏。
SINGLEPLAYER_SETTINGS_HEIGHT_RATIO = 0.55 #国家配置栏的总体分配高度占比
SINGLEPLAYER_LAYOUT_MARGIN_WIDTH_DIVISOR = 120  # 页面宽度换算外边距
SINGLEPLAYER_LAYOUT_MARGIN_HEIGHT_DIVISOR = 90  # 页面高度换算外边距
SINGLEPLAYER_LAYOUT_GAP_DIVISOR = 2  # 控件间距相对外边距的缩小倍数
SINGLEPLAYER_ACTION_HEIGHT_MIN = 12  # 底部操作按钮最小高度
SINGLEPLAYER_ACTION_HEIGHT_WIDTH_DIVISOR = 30  # 操作按钮高度的宽度基准
SINGLEPLAYER_ACTION_HEIGHT_HEIGHT_DIVISOR = 17  # 操作按钮高度的高度基准
SINGLEPLAYER_ACTION_HEIGHT_FACTOR = 0.85  # 底部按钮高度自适应缩放系数
SINGLEPLAYER_ACTION_BUTTON_WIDTH = 110  # 三个底部按钮统一最小宽度
SINGLEPLAYER_ACTION_BUTTON_WIDTH_FACTOR = 0.16  # 按右侧区域宽度自适应的比例
SINGLEPLAYER_ACTION_BUTTON_HEIGHT_MIN = 25  # 三个底部按钮统一最小高度
SINGLEPLAYER_ACTION_BUTTON_SPACING = 12  # 三个底部按钮之间的横向间距
SINGLEPLAYER_ACTION_BUTTON_BORDER_RADIUS = 0  # 三个底部按钮圆角
SINGLEPLAYER_ACTION_BUTTON_RIGHT_MARGIN = 16  # 开始游戏按钮距右边界的内边距
SINGLEPLAYER_SUBPAGE_TITLE_FONT_SIZE = 16  # 子页面标题字号（pt）
SINGLEPLAYER_SUBPAGE_FONT_REDUCTION = 3  # 两个子页面所有字体统一缩小值（逻辑像素）
SINGLEPLAYER_ACTION_BUTTON_RIGHT_MARGIN_FACTOR = 0.6  # 右边距随自适应行高放大的比例
SINGLEPLAYER_ACTION_BUTTON_SPACING_FACTOR = 0.35  # 按钮间距随自适应行高放大的比例

# 运行设置页控件的宽度按页面可用宽度自适应。
SETTINGS_BUTTON_BASE_WIDTH = 110
SETTINGS_BUTTON_WIDTH_FACTOR = 0.2 # button宽度
SETTINGS_COMBO_BASE_WIDTH = 200
SETTINGS_COMBO_WIDTH_FACTOR = 0.25
SETTINGS_CONTENT_HORIZONTAL_RESERVE = 32
SETTINGS_LABEL_COLUMN_WIDTH_FACTOR = 0.42 # 右侧按钮左对齐的位置
SETTINGS_CONTROL_COLUMN_GAP = 8
SETTINGS_LABEL_LEFT_PADDING_FACTOR = 0.10 # 离左侧边界的距离比例

# 单人游戏页面UI设置
SINGLEPLAYER_ROW_RESERVED_HEIGHT = 20  # 配置行高度计算预留像素
SINGLEPLAYER_ROW_RESERVED_GAPS = 14  # 配置行高度计算预留间距数量
SINGLEPLAYER_ROW_COUNT = 11  # 配置区域平均分配的行数
SINGLEPLAYER_FONT_ROW_FACTOR = 0.65  # 字体相对配置行高度的比例
SINGLEPLAYER_FONT_WIDTH_DIVISOR = 56  # 字体相对右侧宽度的上限
SINGLEPLAYER_GROUP_TITLE_OFFSET = 1  # 分组标题相对正文的字号增量
SINGLEPLAYER_COMBO_ARROW_INSET = 4  # Combo 箭头相对高度的内缩像素
SINGLEPLAYER_COMBO_ICON_WIDTH_FACTOR = 1.6  # Combo 图标宽度相对高度的比例
SINGLEPLAYER_COMBO_HORIZONTAL_SPACING = 4 # Combo的水平间距增量
SINGLEPLAYER_COMBO_ITEM_PADDING = 1  # Combo 下拉项内边距
SINGLEPLAYER_COMBO_LIST_WIDTH_FACTOR = [8, 12, 4, 4, 4]  # 国家配置栏各combo列的宽度比例
SINGLEPLAYER_PARTICIPANT_OPTIONS_WIDTH_FACTOR = [2, 1] # 国家配置栏：玩家表格与右侧选项栏的宽度比例。
SINGLEPLAYER_OPTIONS_CONTENT_MARGINS = (30, 30, 8, 8) # 右侧单选框栏内部边距，顺序为：左、上、右、下。
# 底部滑动条栏内部边距，顺序为：左、上、右、下。
SINGLEPLAYER_SLIDERS_CONTENT_MARGINS = (0, 0, 40, 0)
# 三个滑动条右侧数值标签的统一宽度（逻辑像素）。
SINGLEPLAYER_SLIDER_VALUE_LABEL_WIDTH = 72
# 数值框随自适应 slider 行高放大的比例；上面的宽度作为最小宽度。
SINGLEPLAYER_SLIDER_VALUE_LABEL_WIDTH_FACTOR = 3.0

# 战绩系统页面布局与字号。比例使用 stretch 权重，可直接做细微调整。
RECORD_LEFT_COLUMN_STRETCH = 1
RECORD_RIGHT_COLUMN_STRETCH = 3
RECORD_SIGNIN_MODULE_STRETCH = 1
RECORD_STATS_MODULE_STRETCH = 10
RECORD_DETAIL_HEADER_STRETCH = 1
RECORD_DETAIL_CONTENT_STRETCH = 10

# 在控件原始字号基础上的增量（pt），仍会继续参与屏幕和窗口自适应缩放。
RECORD_STATS_FONT_SIZE_INCREASE = 0
RECORD_DETAIL_FONT_SIZE_INCREASE = 0
RECORD_SIGNIN_BUTTON_FONT_SIZE = 13.0
# 三个标签的基准字号（pt），继续参与页面自适应缩放。
RECORD_STATS_TITLE_FONT_SIZE = 13
RECORD_DETAIL_TITLE_FONT_SIZE = 13
RECORD_GAME_LABEL_FONT_SIZE = 13
# 字体缩放和控件几何缩放分离。低分辨率下不让文字随逻辑高度无限缩小；
# 2560x1600 @ 150% 的基准环境仍为 1.0，不会额外放大。
RECORD_FONT_SCREEN_SCALE_MIN = 0.85
RECORD_FONT_LOCAL_SCALE_MIN = 0.90

# 损失率/击杀率滚动区域默认可见行数与每行基准高度（逻辑像素）。
RECORD_COMBAT_VISIBLE_ROWS = 5
RECORD_COMBAT_ROW_HEIGHT = 56
RECORD_COMBAT_TITLE_HEIGHT = 32
RECORD_COMBAT_VERTICAL_MARGINS = 20
RECORD_COMBO_ARROW_RIGHT_OFFSET_RATIO = 0.06
RECORD_STATS_FILTER_ROW_SPACING = 4
RECORD_STATS_FILTER_TO_GRID_SPACING = 8
RECORD_DETAIL_COMBAT_STRETCH = 2
RECORD_DETAIL_SCORE_STRETCH = 3
# 战损 CAMEO 的基准显示边界。原素材通常为 64x48；图片会保持比例完整
# 放入该边界，且不会放大超过原图。调小这两个值可缩小图标。
RECORD_COMBAT_ICON_WIDTH = 64
RECORD_COMBAT_ICON_HEIGHT = 48


SIDEBAR_BUTTON_BASE_HEIGHT = 40 # 侧边按钮基准逻辑高度：2560x1600 分辨率、150% 缩放；其他环境自动换算。

UI_FONT_BASE_POINT_SIZE = 14 # UI 主题样式在应用缩放因子前使用的基础字号，目前只应用于回到首页按钮。

GLOBAL_MUSIC_BAR_FRAME_BASE_HEIGHT = 35  # 全局音乐栏 frame 在缩放前的基础高度。
MUSIC_PLAYER_FRAME_BASE_HEIGHT = 35  # 音乐播放器 frame 在缩放前的基础高度。
MUSIC_MARQUEE_VIEWPORT_BASE_HEIGHT = 30  # 音乐歌曲名滚动区域在缩放前的基础高度。
MUSIC_ICON_BASE_HEIGHT = 23  # 音乐图标标签在缩放前的基础高度。
MUSIC_BUTTON_BASE_SIZE = 32  # 音乐控制按钮在缩放前的基础大小。
MUSIC_FADE_INTERVAL_MS = 50  # 游戏音乐淡入淡出步进周期（毫秒）。
KBN_TIPS_INTERVAL_MS = 180000  # 看板娘小贴士自动切换周期（毫秒）。

# 多人房间延迟探测周期（毫秒）。
MULTIPLAYER_PING_INTERVAL_MS = 5000
MULTIPLAYER_CPU_INTERVAL_MS = 10000
ONLINE_GAME_CHECK_INTERVAL_SECONDS = 86400 # 连上之后经过5 * 24h才会断

BASE_TODAY_FLAG_W, BASE_TODAY_FLAG_H = 240, 150  # 首页今日旗帜在缩放前的基础大小。

# Tab 控件的未缩放基准尺寸（逻辑像素）。游戏说明页与检查更新页
# 使用不同的高度，避免字体、边框和主题 QSS 造成实际显示高度不一致。
GAME_HELP_TAB_BASE_WIDTH = 163
GAME_HELP_TAB_BASE_HEIGHT = 35
UPDATE_GAME_TAB_BASE_WIDTH = 130
UPDATE_GAME_TAB_BASE_HEIGHT = GAME_HELP_TAB_BASE_HEIGHT

# 检查更新
# 更新游戏页


# 多人联机/运行设置 ComboBox 下拉箭头图片的视觉基准（逻辑像素）。
# 原图 30x25 在 1920x1080 缩放后偏小，因此使用 36x30 并保留缩放逻辑。
COMBO_ARROW_BASE_WIDTH = 36
COMBO_ARROW_BASE_HEIGHT = 30
COMBO_ARROW_RIGHT_INSET = 2

GLOBAL_MIX_DATABASE_URL = (
    'https://gitee.com/ccworld/wawsucai/releases/download/'
    'qiddongqidmp4/global%20mix%20database.dat'
)


# ================================================================
# MIX 界面资源
#
# 这些名称位于 PathConfig 之外：单人和多人窗口在拥有 PathConfig 实例前
# 就会共同加载界面资源。所有已接入的 MIX WAV/PCX/SHP/PAL 都集中登记于此。
# ================================================================

# langmd.mix -> audiomd.mix：打开任意下拉框的音效。
MIX_UI_SOUND_DROPDOWN = 'uacbopen'
# langmd.mix -> audiomd.mix：选择地图列表项的音效。
MIX_UI_SOUND_MAP_LIST = 'utab'
# langmd.mix -> audiomd.mix：点击复选框或单选框的音效。
MIX_UI_SOUND_TOGGLE = 'umenucl1'
# langmd.mix -> audiomd.mix：拖动游戏速度滑块的音效。
MIX_UI_SOUND_SLIDER = 'umenucl1'
# langmd.mix -> audiomd.mix：点击普通菜单按钮的音效。
MIX_UI_SOUND_BUTTON = 'umenscol'

# 顺序对应五个音效播放器池：下拉框、地图列表、单选/复选框、滑块、按钮。
# 本地 WAV 在 MIX 解码失败时回退使用，验证完成前不删除。
MIX_UI_SOUND_NAMES = (
    MIX_UI_SOUND_DROPDOWN,
    MIX_UI_SOUND_MAP_LIST,
    MIX_UI_SOUND_TOGGLE,
    MIX_UI_SOUND_SLIDER,
    MIX_UI_SOUND_BUTTON,
)
MIX_UI_SOUND_FALLBACK_FILES = (
    os.path.join('src', 'music', 'sound', 'dropdown.wav'),  # 下拉框音效回退
    os.path.join('src', 'music', 'sound', 'utab.wav'),  # 地图列表音效回退
    os.path.join('src', 'music', 'sound', 'umenucl1.wav'),  # 单选/复选框音效回退
    os.path.join('src', 'music', 'sound', 'umenucl1.wav'),  # 滑块音效回退
    os.path.join('src', 'music', 'sound', 'umenscol.wav'),  # 普通按钮音效回退
)

# ra2md.mix -> localmd.mix：遭遇战下拉框右箭头图。
MIX_UI_COMBO_ARROW_PCX = 'dnarrowr.pcx'
# ra2md.mix -> localmd.mix：复选框选中图。
MIX_UI_CHECKBOX_CHECKED_PCX = 'cce_i.pcx'
# ra2md.mix -> localmd.mix：复选框未选中图。
MIX_UI_CHECKBOX_CLEAR_PCX = 'cue_i.pcx'
# ra2md.mix -> localmd.mix：普通游戏速度滑块手柄图。
MIX_UI_SLIDER_GRIP_PCX = 'trakgrip.pcx'
# ra2md.mix -> localmd.mix：难度滑块手柄图。
MIX_UI_DIFFICULTY_SLIDER_GRIP_PCX = 'trofnew.pcx'

# ra2md.mix -> ntrlmd.mix：自定义遭遇战大厅背景动画。
MIX_CUSTOM_MATCH_LOBBY_BACKGROUND_SHP = 'mnscrnlcustommatchlobby.shp'
# ra2md.mix -> ntrlmd.mix：上述大厅背景 SHP 的 6-bit RGB 色盘。
MIX_CUSTOM_MATCH_LOBBY_BACKGROUND_PAL = 'mnscrnlcustommatchlobby.pal'
# 大厅背景从原图顶部裁掉的像素数；修改此值即可调整裁切起点。
MIX_CUSTOM_MATCH_LOBBY_BACKGROUND_CROP_TOP = 0

# ra2md.mix -> ntrlmd.mix：多人房间背景图及其色盘。
MIX_MULTIPLAYER_ROOM_BACKGROUND_SHP = 'multiplayselection.shp'
MIX_MULTIPLAYER_ROOM_BACKGROUND_PAL = 'multiplayselection.pal'
# 多人房间背景从原图顶部裁掉的像素数；修改此值即可调整裁切起点。
MIX_MULTIPLAYER_ROOM_BACKGROUND_CROP_TOP = 0

# ra2md.mix -> ntrlmd.mix：战绩系统背景图及其色盘。
MIX_RECORD_SYSTEM_BACKGROUND_SHP = 'mnscrnlcoopgamesetup.shp'
MIX_RECORD_SYSTEM_BACKGROUND_PAL = 'mnscrnlcoopgamesetup.pal'
# ra2md.mix -> ntrlmd.mix：指挥中心战绩系统页面背景图及其色盘。
MIX_RECORD_SYSTEM_COMMANDER_BACKGROUND_SHP = 'quickmatch.shp'
MIX_RECORD_SYSTEM_COMMANDER_BACKGROUND_PAL = 'quickmatch.pal'
# ra2md.mix -> ntrlmd.mix：指挥中心成就奖励页面背景图及其色盘。
MIX_ACHIEVEMENT_REWARDS_BACKGROUND_SHP = 'wolsoundoptions.shp'
MIX_ACHIEVEMENT_REWARDS_BACKGROUND_PAL = 'wolsoundoptions.pal'
# ra2md.mix -> ntrlmd.mix：WAW 数据库背景图及其色盘。
MIX_DATABASE_BACKGROUND_SHP = 'mnscrnlcustomizebattle.shp'
MIX_DATABASE_BACKGROUND_PAL = 'mnscrnlcustomizebattle.pal'
# ra2md.mix -> ntrlmd.mix：WAW 总体数据背景图及其色盘。
MIX_GLOBAL_DATA_BACKGROUND_SHP = 'mnscrnlmyinformation.shp'
MIX_GLOBAL_DATA_BACKGROUND_PAL = 'mnscrnlmyinformation.pal'
# 上述 PCX 和大厅背景资源所在的嵌套 MIX。
MIX_UI_LOCALMD_CONTAINER = 'localmd.mix'
MIX_UI_NTRLMD_CONTAINER = 'ntrlmd.mix'


class PathConfig:
    """集中管理所有本地文件路径的配置类"""

    def __init__(self):
        # 启动器自身版本的唯一代码来源；游戏版本仍由根目录 version.txt 管理。
        self.launcher_version = LAUNCHER_VERSION
        # ============================================================
        # MIX 数据文件（游戏核心数据包）
        # ============================================================
        self.mixfile = 'expandmd99.mix'          # 主规则/美术数据
        self.langfile = 'langmd.mix'             # 语言数据（CSF/地图等）
        self.mix95file = 'expandmd95.mix'        # 图标/SHP 数据
        self.language_mix = 'language.mix'        # 原版 language.mix（含 cameo.mix）
        self.ra2_mix = 'ra2.mix'                  # 原版 ra2.mix（含 local.mix，存有原版 VXL）
        self.ra2md_mix = 'ra2md.mix'              # MOD ra2md.mix（含 localmd.mix，存有 MOD VXL）

        # ============================================================
        # MIX 内部文件名（解析 mix 时使用的键名）
        # ============================================================
        self.mix_rulesmd_ini = 'rulesmd.ini'
        self.mix_artmd_ini = 'artmd.ini'
        self.mix_ra2md_csf = 'ra2md.csf'
        self.mix_missionsmd_pkt = 'missionsmd.pkt'
        self.mix_cameo = 'cameo.mix'
        self.mix_cameomd = 'cameomd.mix'          # langmd.mix 中的 cameomd.mix（含 MOD 新增图标）
        self.mix_local = 'local.mix'              # ra2.mix 中的 local.mix（含原版 VXL 等）
        self.mix_localmd = 'localmd.mix'          # ra2md.mix 中的 localmd.mix（含 MOD VXL 等）
        self.mix_cache = 'cache.mix'              # ra2.mix 中的 cache.mix（含 unittem.pal 等调色板）
        self.mix_conquer = 'conquer.mix'          # ra2.mix 中的 conquer.mix（含原版 SHP 等）
        self.mix_conqmd = 'conqmd.mix'            # ra2md.mix 中的 conqmd.mix（含 MOD SHP 等）

        # ============================================================
        # 更新相关的 MIX 文件名列表
        # ============================================================
        self.update_filenames = [
            'expandmd94.mix', 'expandmd95.mix', 'expandmd96.mix',
            'expandmd98.mix', 'expandmd99.mix', 'gamemd.exe', 'langmd.mix',
            'stringtable00.csf'
        ]
        # 恢复出厂设置时需要删除的 MIX 编号
        self.factory_reset_mix_ids = ['94', '95', '96', '98', '99']

        # ============================================================
        # 游戏核心文件（当前目录）
        # ============================================================
        self.inifile = '.\\RA2MD.INI'             # 游戏配置文件
        self.logfile = '.\\DEBUG.txt'             # 游戏调试日志
        self.gamemd_exe = 'gamemd.exe'            # 游戏主程序
        self.yuri_exe = 'YURI.exe'                # 尤里主程序
        self.ra2md_ini = 'RA2MD.INI'              # 游戏配置 INI 文件名

        # ============================================================
        # 临时目录及临时文件（.temp/）
        # ============================================================
        self.temp_dir = '.temp'                   # 临时文件根目录
        self.global_mix_database = os.path.join(
            self.temp_dir, 'global mix database.dat')
        self.cache_file = os.path.join(self.temp_dir, 'mix_cache.pkl')              # MIX 解析缓存
        self.adapters_txt = os.path.join(self.temp_dir, 'adapters.txt')             # 网卡适配器缓存
        self.launcher_version_new = os.path.join(self.temp_dir, 'launcher_version_new.txt')  # 启动器最新版本（正式）
        self.launcher_version_beta = os.path.join(self.temp_dir, 'launcher_version_beta.txt')  # 启动器最新版本（内测）
        self.test_list_filename = 'test_list.txt'               # 内测名单文件名（下载到 temp_dir）
        self.bad_id_filename = 'bad_id.txt'                     # 黑名单文件名（下载到 temp_dir）
        self.info_json_filename = 'info.json'                   # 额外信息 JSON 文件名（下载到 temp_dir）
        self.info2_json_filename = 'info2.json'                 # 公告信息 JSON 文件名（下载到 temp_dir）

        # ============================================================
        # src 配置文件（./src/ 用户个人设置/状态）
        # ============================================================
        self.src_dir = './src'                                  # src 配置根目录
        self.user_config_json = './src/user_config.json'            # 统一用户配置（JSON）
        self.inner_member_lst = './src/inner_test_member.lst'   # 内测成员列表
        self.base_lst = './src/base.lst'                        # 基础配置（签到等）
        self.tap_lst = './src/tap.lst'                          # tap 提示信息
        self.first_run_cc = './src/first_run.cc'                # 首次运行标记
        self.ui_lst = './src/ui.lst'                            # UI 主题状态
        self.music_lst = './src/music.lst'                      # 音乐播放状态
        self.screen_lst = './src/screen.lst'                    # 全屏/窗口化标记
        self.dpi_lst = './src/dpi.lst'                          # DPI 缩放提示标记
        self.force_window_lst = './src/force_window.lst'        # 强制窗口化设置
        self.multicpu_lst = './src/multicpu.lst'                # 多核/轮核设置
        self.page_lst = './src/page.lst'                        # 首页自定义路径
        self.seed_lst = './src/seed.lst'                        # 随机种子
        self.kbn_lst = './src/kbn.lst'                          # 看板娘选择状态
        self.qun_lst = './src/OURKDJLSDKDQWE.lst'              # 群号验证文件
        self.font_ui_txt = './src/font_ui.txt'                  # 字体 UI 调整
        self.min_ui_txt = './src/min_ui.txt'                    # 最小 UI 调整
        self.max_ui_txt = './src/max_ui.txt'                    # 最大 UI 调整
        self.email_time_lst = './src/last_time.lst'             # 邮件发送时间记录

        # ============================================================
        # src 版本历史文件（./src/）
        # ============================================================
        self.test_version_history_lst = './src/test_version_history.lst'
        self.release_version_history_lst = './src/release_version_history.lst'

        # ============================================================
        # src/country 国家资源文件（./src/country/）
        # ============================================================
        self.kbn_text = './src/country/kanbanniang.txt'                         # 看板娘文字内容
        self.country_details_list = './src/country/country_details.list'        # 国家详情
        self.country_introduction_list = './src/country/country_introduction.list'  # 国家介绍
        self.country_declaration_json = './src/country/country_declaration.json'
        self.country_declaration_xlsx = './src/country/country_declaration.xlsx'

        # ============================================================
        # src/music 音效资源（./src/music/）
        # ============================================================
        self.sound_dir = './src/music/sound/'                   # 音效目录

        # ============================================================
        # image 图片资源（./image/）
        # ============================================================
        self.kbn_json = './image/kbn/kbn_data_0411.json'        # 看板娘 JSON 配置（本地缓存）
        self.kbn_json_url = 'https://gitee.com/ccworld/waw_assets/releases/download/v1.33-kbn-json/kbn_data_0411.json'  # 看板娘 JSON 远程地址
        self.kbn_base_dir = './image/kbn/'                      # 看板娘图片根目录
        self.kbn_tips_url = 'https://gitee.com/ccworld/wawsucai/releases/download/xiaotieshi/kanbanniang.txt'  # 看板娘小贴士文字远程地址
        self.kbn_tips_image_base_url = 'https://gitee.com/ccworld/wawsucai/releases/download/xiaotieshi/'  # 看板娘小贴士图片远程前缀
        self.country_image_dir = './image/country/'             # 国家图片目录
        self.default_page_gif = './image/round2.gif'            # 默认首页 GIF
        self.default_page_mp4 = './image/ra2ts_l.mp4'           # 默认首页视频；不存在时回退 GIF
        self.default_page_mp4_url = ('https://gitee.com/ccworld/wawsucai/releases/download/'
                                     'qiddongqidmp4/ra2ts_l.mp4')  # 默认首页视频下载地址
        self.logo_icon = '../logo_trans.png'                    # 窗口图标路径

        # ============================================================
        # 离线 WIKI 资源（本地 HTML 静态站点，替换 fandom 在线页）
        # ============================================================

        # ============================================================
        # WIKI 同步配置（Gitee 仓库：编辑者上传用 git push，其他用户下载用 git clone/pull）
        # ============================================================
        self.wiki_gitee_owner = 'ccworld'      # Gitee 仓库所有者（命名空间）
        self.wiki_gitee_repo = 'waw_wiki'      # Gitee 仓库名
        self.wiki_gitee_branch = 'master'      # 默认分支
        self.wiki_gitee_username = 'ccworld'   # Gitee 账号（写死，push 认证时的用户名）

        # ============================================================
        # 远程 URL 配置
        # ============================================================
        # 基础 URL 前缀
        self.url_base_main = 'https://gitee.com/ccworld/world-war/releases/download/'
        self.url_base_official = 'https://gitee.com/ccworld/world-war-official/releases/download/'
        self.url_base_patch = 'https://gitee.com/ccworld/qidongqddcdc/releases/download/'
        self.url_base_tap = 'https://gitee.com/ccworld/tap_download/releases/download/'

        # 版本检测
        self.url_test_version = self.url_base_main + 'test/version.txt'
        self.url_release_version = self.url_base_official + 'release/version.txt'

        # 更新文件列表
        self.url_release_update_list = self.url_base_official + 'release/update_list.txt'
        self.url_release_download_base = self.url_base_official + 'release/'
        self.url_test_download_base = self.url_base_main  # 后接 '{label}/'

        # 启动器相关
        self.url_launcher_version = self.url_base_main + 'launcher/launcher_version_new.txt'
        self.url_launcher_version_beta = self.url_base_main + 'launcher/launcher_version_beta.txt'
        self.url_bad_id = self.url_base_main + 'launcher/bad_id.txt'
        self.url_info_json = self.url_base_main + 'launcher/info.json'
        self.url_info2_json = self.url_base_main + 'launcher/info2.json'
        self.url_run_game = self.url_base_main + 'launcher/run_game.exe'
        self.url_test_list = self.url_base_main + 'test/test_list.txt'

        # 奖励配置
        self.url_rewards_json = self.url_base_main + 'launcher/rewards.json'

        # 工具下载
        self.url_tap_windows = self.url_base_tap + 'release/tap-windows.exe'

        # ============================================================
        # 启动器 / 游戏 EXE 相关名称
        # ============================================================
        self.start_game_exe = 'StartGame.exe'           # 统一启动器名称
        self.start_game_cn_exe = '启动游戏.exe'          # 中文名启动器
        self.download_password = 'RA2WAW'                # 首次下载密码
        self.update_list_filename = 'update_list.txt'    # 更新文件列表名
        self.version_filename = 'version.txt'            # 版本信息文件名
        # 启动器旧名称列表（用于重命名）
        self.possible_old_exe_names = ['启动游戏.exe', 'StartGame.exe']
        # 启动器更新时需要清理的旧文件名列表（不含 temp_dir 前缀的部分）
        self.legacy_delete_filenames = [
            'StartGame.exe.tmp',
            '启动游戏.exe.tmp',
            '世界战火启动器更新程序.exe',
            '启动游戏debug_old.exe',
        ]
        # 启动器更新时需要清理的旧文件名列表（位于 temp_dir 下）
        self.legacy_delete_temp_filenames = [
            '启动游戏debug_old.exe',
            '启动游戏_old.exe',
            'WAW_launcher_updater.exe',
            'run_game.exe',
            'run_game_debug.exe',
        ]

        # ============================================================
        # DatReader 加密密钥
        # ============================================================
        self.dat_reader_key = b'wawisverygood'
        self.dat_reader_secret = 'wawisverygoodcc'
        self.game_info_dat = 'game_info.dat'           # 游戏数据 DAT 文件名
        self.game_info_json = 'game_info.json'         # 游戏数据 JSON 文件名

        # ============================================================
        # 邮件配置
        # ============================================================
        self.mail_host = 'smtp.163.com'
        self.mail_user = 'wawtest'
        self.mail_pass = 'QTY56axKddB2baW5'
        self.email_sender = 'wawtest@163.com'
        self.email_receiver = ['wawtest@163.com']

        # ============================================================
        # 分辨率预设列表
        # ============================================================
        self.fixed_resolutions = [
            '1600x900', '1920x1080', '1680x1050', '1366x768',
            '1280x1024', '1280x800', '1280x768', '1024x768',
            '800x600', '自定义分辨率',
        ]

        # ============================================================
        # 国家映射表（id / 英文代号）
        # ============================================================
        self.country_mapping = {
            '美利坚合众国': {'id': 0, 'eng': 'Americans'},
            '西太平洋公约': {'id': 1, 'eng': 'Alliance'},
            '法兰西与西非': {'id': 2, 'eng': 'French'},
            '德意志帝国': {'id': 3, 'eng': 'Germans'},
            '联合王国': {'id': 4, 'eng': 'British'},
            '红海酋长国': {'id': 5, 'eng': 'Africans'},
            '新月抵抗联盟': {'id': 6, 'eng': 'Arabs'},
            '拉丁革命联盟': {'id': 7, 'eng': 'Confederation'},
            '苏维埃俄罗斯': {'id': 8, 'eng': 'Russians'},
            '尤里心灵军团': {'id': 9, 'eng': 'YuriCountry'},
            '尤里菁英守卫': {'id': 10, 'eng': 'YuriGuard'},
            '尤里登月部队': {'id': 11, 'eng': 'YuriMoon'},
            '澳大拉西亚': {'id': 12, 'eng': 'Australasia'},
            '民主阿非利加': {'id': 13, 'eng': 'Demoafrica'},
            '加拿大': {'id': 14, 'eng': 'Canadians'},
            '多瑙河联邦': {'id': 15, 'eng': 'Danube'},
            '北海联合政府': {'id': 16, 'eng': 'Nordiceurope'},
            '巴西共和国': {'id': 17, 'eng': 'Brasil'},
            '印度共和国': {'id': 18, 'eng': 'India'},
            '地中海共同体': {'id': 19, 'eng': 'Mediterranean'},
            '东欧自由阵线': {'id': 20, 'eng': 'Freeeuro'},
            '东欧革命阵线': {'id': 21, 'eng': 'Revoeuro'},
            '巴尔干邦联国': {'id': 22, 'eng': 'Balkan'},
            '苏维埃乌克兰': {'id': 23, 'eng': 'Ukraine'},
            '苏维埃阿拉什': {'id': 24, 'eng': 'Arash'},
            '苏维埃高加索': {'id': 25, 'eng': 'Caucasus'},
            '人民合作组织': {'id': 26, 'eng': 'Asians'},
            '伊比利亚公社': {'id': 27, 'eng': 'Iberia'},
            '拉普拉塔同盟': {'id': 28, 'eng': 'Laplata'},
            '暹罗王国': {'id': 29, 'eng': 'Siam'},
            '奥斯曼土耳其': {'id': 30, 'eng': 'Osman'},
            '随机隐秘部队': {'id': 31, 'eng': 'Communist'},
        }

    # ============================================================
    # 便捷方法
    # ============================================================

    @property
    def release_dir(self):
        """正式版下载目录"""
        return os.path.join(self.temp_dir, 'release')

    @property
    def test_dir(self):
        """测试版下载目录"""
        return os.path.join(self.temp_dir, 'test')

    def sound_file(self, ui_state):
        """获取指定 UI 状态的音效文件路径，不存在则返回通用音效"""
        specific = os.path.join(self.sound_dir, f'style_{ui_state}.mp3')
        common = os.path.join(self.sound_dir, 'style_common.mp3')
        return specific if os.path.exists(specific) else common

    def kbn_hero_dir(self, kbn_type):
        """获取指定类型看板娘的图片目录"""
        return os.path.join(self.kbn_base_dir, kbn_type)
