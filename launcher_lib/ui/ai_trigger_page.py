"""Country AI trigger list and linked TeamType / TaskForce / Script inspection."""

import html
from urllib.parse import quote, unquote

from PyQt5 import QtCore, QtWidgets

from launcher_lib.ui.ai_trigger_model import (
    AITriggerModel, FIELDS, TEAM_LABELS, enabled, integer, numbered,
)


def escape(value):
    return html.escape(str(value))


def table(rows):
    return '<table width="100%" cellspacing="0" cellpadding="7">' + ''.join(
        '<tr>' + ''.join('<td style="border-bottom:1px solid #34465b">' + str(cell) + '</td>'
                        for cell in row) + '</tr>' for row in rows) + '</table>'


class AITriggerPage(QtWidgets.QWidget):
    unit_requested = QtCore.pyqtSignal(str)

    def __init__(self, ai, rules, csf, source='', error='', parent=None,
                 combo_class=QtWidgets.QComboBox, combo_style=''):
        super().__init__(parent)
        self.model = AITriggerModel(ai, rules, csf)
        self.country_triggers = []
        self.source, self.error = source, error
        self.query = ''
        self.current_trigger = None
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 6, 0, 0)
        filters = QtWidgets.QHBoxLayout()
        self.summary = QtWidgets.QLabel()
        self.summary.setWordWrap(True)
        filters.addWidget(self.summary, 1)
        self.difficulty = combo_class()
        self.difficulty.addItems(['全部难度', '简单', '中等', '困难'])
        self.state = combo_class()
        self.state.addItems(['全部状态', '启用', '显式禁用'])
        for combo in (self.difficulty, self.state):
            combo.setStyleSheet(combo_style)
            combo.setFixedHeight(34)
        filters.addWidget(self.difficulty)
        filters.addWidget(self.state)
        layout.addLayout(filters)
        self.splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        self.list = QtWidgets.QTreeWidget()
        self.list.setHeaderLabels(['触发名称 / ID', '范围', '难度', '权重'])
        self.list.setRootIsDecorated(False)
        self.list.setAlternatingRowColors(True)
        self.list.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.list.setUniformRowHeights(True)
        self.list.header().setStretchLastSection(False)
        self.list.header().setSectionResizeMode(0, QtWidgets.QHeaderView.Stretch)
        for column in (1, 2, 3):
            self.list.header().setSectionResizeMode(column, QtWidgets.QHeaderView.ResizeToContents)
        self.tabs = QtWidgets.QTabWidget()
        self.details = QtWidgets.QTextBrowser()
        self.details.document().setDefaultStyleSheet('body { font-family:"Microsoft YaHei"; }')
        self.details.setOpenLinks(False)
        self.details.anchorClicked.connect(self._open_unit)
        self.raw = QtWidgets.QPlainTextEdit()
        self.raw.setReadOnly(True)
        self.tabs.addTab(self.details, '触发与小队详情')
        self.tabs.addTab(self.raw, '原始配置')
        self.splitter.addWidget(self.list)
        self.splitter.addWidget(self.tabs)
        self.splitter.setStretchFactor(0, 2)
        self.splitter.setStretchFactor(1, 3)
        self.splitter.setChildrenCollapsible(False)
        layout.addWidget(self.splitter, 1)
        self.help = QtWidgets.QLabel(
            '包含国家专属与阵营共享触发；搜索覆盖条件、单位编组和行动脚本。'
            '这是配置浏览，实际触发还取决于地图、科技等级和游戏状态。')
        self.help.setWordWrap(True)
        layout.addWidget(self.help)
        self.setStyleSheet('''
            QTreeWidget, QTextBrowser, QPlainTextEdit {
                background:rgba(16,24,35,235); color:#e4edf6; border:1px solid #40536b;
                border-radius:6px; selection-background-color:#305c89;
            }
            QTreeWidget { alternate-background-color:#1d2b3c; }
            QTreeWidget::item { padding:7px 4px; }
            QHeaderView::section { background:#293f58; color:#edf3fa; padding:7px; border:0; }
            QTabWidget::pane { border:0; }
            QTabBar::tab { background:#26394e; color:#e4edf6; padding:8px 14px; }
            QTabBar::tab:selected { background:#3a6287; }
            QLabel { color:#e4edf6; background:transparent; }
        ''')
        self.list.currentItemChanged.connect(self._select)
        self.difficulty.currentIndexChanged.connect(self.refresh)
        self.state.currentIndexChanged.connect(self.refresh)

    def apply_control_metrics(self, height, style):
        for combo in (self.difficulty, self.state):
            combo.setFixedHeight(height)
            combo.setStyleSheet(style)

    def set_country(self, country):
        self.country_triggers = self.model.for_country(country)
        self.refresh()

    def set_query(self, query):
        self.query = query.strip().lower()
        self.refresh()

    def refresh(self, *_):
        previous = self.current_trigger.id if self.current_trigger else None
        difficulty = self.difficulty.currentIndex()
        state = self.state.currentIndex()
        visible = [t for t in self.country_triggers
                   if (not difficulty or enabled(t.field(14 + difficulty)))
                   and (state == 0 or t.active == (state == 1))
                   and all(word in self.model.search_text(t) for word in self.query.split())]
        shared = sum(t.field(2).lower() == '<all>' for t in self.country_triggers)
        self.summary.setText(f'显示 {len(visible)} / {len(self.country_triggers)} 条 · '
                             f'专属 {len(self.country_triggers) - shared} · 共享 {shared}')
        self.list.blockSignals(True)
        self.list.clear()
        selected = None
        for trigger in visible:
            try:
                weight = f'{float(trigger.field(7)):g}'
            except ValueError:
                weight = trigger.field(7)
            item = QtWidgets.QTreeWidgetItem([
                trigger.name + '  [' + trigger.id + ']' + ('（禁用）' if not trigger.active else ''),
                '阵营不匹配' if self.model.side_mismatch(trigger) else
                ('共享' if trigger.field(2).lower() == '<all>' else '专属'),
                '全部' if all(enabled(trigger.field(i)) for i in (15, 16, 17)) else
                trigger.difficulties.replace('简单', '简').replace('中等', '中').replace('困难', '难'),
                weight])
            item.setData(0, QtCore.Qt.UserRole, trigger)
            item.setToolTip(0, trigger.name + '\n' + trigger.id + '\n' + self.model.condition(trigger))
            self.list.addTopLevelItem(item)
            if trigger.id == previous:
                selected = item
        self.list.blockSignals(False)
        if visible:
            self.list.setCurrentItem(selected or self.list.topLevelItem(0))
        else:
            self.current_trigger = None
            self.raw.clear()
            message = self.error or ('没有符合筛选条件的触发。' if self.country_triggers
                                     else '此国家没有匹配的 AI 触发配置。')
            self.details.setHtml('<h3>' + escape(message) + '</h3><p>' + escape(self.source) + '</p>')

    def _open_unit(self, url):
        if url.scheme() == 'unit':
            uid = unquote(url.path()).lower()
            if uid in self.model.rules:
                self.unit_requested.emit(uid)

    def unit_link(self, uid):
        uid = str(uid).strip().lower()
        label = escape(self.model.unit_name(uid)) + ' [' + escape(uid) + ']'
        if uid not in self.model.rules:
            return label + '（未找到定义）'
        return '<a style="color:#8fcaff" href="unit:' + quote(uid) + '">' + label + '</a>'

    def _select(self, item, previous=None):
        if item is None:
            return
        trigger = item.data(0, QtCore.Qt.UserRole)
        self.current_trigger = trigger
        content = ['<h2>' + escape(trigger.name) + '</h2>', '<p>' + escape(trigger.id) + '</p>',
                   '<h3>触发条件</h3><p>' + escape(self.model.condition(trigger)) + '</p>']
        if self.model.side_mismatch(trigger):
            content.append('<p style="color:#ffce86">配置异常：所属国家与阵营编号不匹配。'
                           '保留此专属配置供查看，不代表该国家在游戏中能够触发。</p>')
        rows = [('所属国家', trigger.field(2)), ('阵营编号', trigger.field(12)),
                ('配置科技等级', trigger.field(3)), ('难度', trigger.difficulties),
                ('配置启用状态', trigger.enable_value if trigger.enable_value is not None else '全局触发默认启用'),
                ('遭遇战可用', '是' if enabled(trigger.field(10)) else '否'),
                ('基地防御标记', trigger.field(13)),
                ('权重：初始 / 下限 / 上限', ' / '.join(trigger.field(i) for i in (7, 8, 9)))]
        content.append(table([[escape(k), escape(v)] for k, v in rows]))
        content.append('<p>权重是相对选择权重，不是触发概率；运行时可能随小队成败调整。'
                       '地图可以覆盖全局 AI 配置。超武就绪程度还受 AIMinorSuperReadyPercent 控制。</p>')
        if len(trigger.values) != 18:
            content.append('<p>配置字段数异常：预期 18，实际 ' + str(len(trigger.values)) + '。</p>')
        source = [f'; 来源：{self.source}', '[AITriggerTypes]', trigger.id + '=' + trigger.raw,
                  '', '[AITriggerTypesEnable]', trigger.id + '=' +
                  (trigger.enable_value if trigger.enable_value is not None else '; 未显式配置（全局默认启用）')]
        seen = set()
        for role, team_id in (('主小队', trigger.field(1)), ('支援小队', trigger.field(14))):
            content.append('<h3>' + role + ' · ' + escape(team_id) + '</h3>')
            if not team_id or team_id.lower() == '<none>':
                content.append('<p>无</p>')
                continue
            team = self.model.section(team_id)
            if not team:
                content.append('<p>未找到小队定义。</p>')
                continue
            content.append('<p>' + escape(team.get('name', '')) + ' · 同时存在上限：' +
                           escape(team.get('max', '未配置')) + ' · 优先级：' + escape(team.get('priority', '未配置')) + '</p>')
            force_id, script_id = team.get('taskforce', ''), team.get('script', '')
            force, script = self.model.section(force_id), self.model.section(script_id)
            content.append('<h4>单位编组 · ' + escape(force_id) + ' · ' + escape(force.get('name', '')) + '</h4>')
            units = []
            total = 0
            for index, value in numbered(force):
                fields = value.split(',')
                if len(fields) >= 2:
                    total += integer(fields[0], 0)
                    units.append([escape(fields[0]) + ' ×', self.unit_link(fields[1])])
                else:
                    units.append([str(index), '无效成员配置：' + escape(value)])
            content.append(table(units) if units else '<p>无成员或未找到编组定义。</p>')
            content.append('<p>合计 ' + str(total) + ' 个单位；Group=' + escape(force.get('group', '未配置')) + '</p>')
            content.append('<h4>行动脚本 · ' + escape(script_id) + ' · ' + escape(script.get('name', '')) + '</h4>')
            steps = []
            for index, value in numbered(script):
                action, argument = self.model.script_step(value)
                steps.append([str(index + 1) + ' <small>(索引 ' + str(index) + ')</small>',
                              escape(action), escape(argument), '<code>' + escape(value) + '</code>'])
            content.append(table(steps) if steps else '<p>无动作或未找到脚本定义。</p>')
            content.append('<h4>小队完整参数</h4>' + table([
                [escape(TEAM_LABELS.get(k, k)) + ' <small>(' + escape(k) + ')</small>', escape(v)]
                for k, v in team.items()]))
            for uid in (team_id, force_id, script_id):
                if uid.lower() not in seen:
                    seen.add(uid.lower())
                    source.extend(['', '[' + uid + ']'] + [k + '=' + v for k, v in self.model.section(uid).items()])
        content.append('<h3>触发字段完整对照</h3>' + table([
            [str(i), escape(FIELDS[i] if i < len(FIELDS) else '额外字段'), escape(value)]
            for i, value in enumerate(trigger.values)]))
        self.details.setHtml('<html><body style="color:#e4edf6;">' + ''.join(content) + '</body></html>')
        self.raw.setPlainText('\n'.join(source))
        self.details.verticalScrollBar().setValue(0)

    def resizeEvent(self, event):
        self.splitter.setOrientation(QtCore.Qt.Vertical if self.width() < 850 else QtCore.Qt.Horizontal)
        super().resizeEvent(event)
