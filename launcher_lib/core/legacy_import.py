"""从旧启动器目录导入个人资料、设置、游戏文件和存档。

所有文件按旧目录中的相对位置放入当前目录；旧目录只读取，不修改。
ddraw.ini 与 RA2MD.INI 永不导入，生效于这两个文件的配置键也一并排除。
"""
from datetime import datetime
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
from types import SimpleNamespace
import zipfile

from launcher_lib.core.config import PathConfig
from launcher_lib.core.game_preferences import read_section, write_setting
from launcher_lib.core.user_config import UserConfig, _DEFAULTS

PROFILE, SETTINGS, GAME, SAVES = 'profile', 'settings', 'game', 'saves'

NEVER_IMPORT = {'ddraw.ini', 'ra2md.ini'}

PROFILE_KEYS = (
    'user_code', 'known_user_codes', 'display_name', 'avatar_jpeg',
    'sign_in_days', 'have_signed', 'max_battle_score',
    'total_battle_wins', 'total_battle_games',
)
# multicpu、screen_set、resolution_user_selected 描述的是 ddraw.ini / RA2MD.INI
# 的状态，那两个文件不导入，单独带过来会让界面与实际设置不一致。
SETTING_KEYS = (
    'ui_state', 'window_theme', 'enable_frameless_window', 'music_state',
    'kbn_show', 'tips_show', 'kbn_windowset',
    'singleplayer_random_map_mode', 'singleplayer_random_country_mode',
    'singleplayer_random_country_pool', 'multiplayer_last_room_settings',
    'multiplayer_last_identity', 'window_resolution', 'force_windowed',
    'auto_clean_non_waw_files', 'score_breakdown_overlay',
    'stretch_background_max_size', 'seed', 'dpi_hint', 'tap_tishi', 'logging_level',
)
KBN_SELECTION_KEYS = ('kbn_type', 'kbn_animation', 'kbn_hero')

ESSENTIAL_GAME_FILES = ('gamemd.exe', 'langmd.mix', 'expandmd99.mix')
EXTRA_GAME_FILES = ('NPSE2.0.mix', 'Ra2md.exe', 'YURI.exe')
MUSIC_PACK = 'expandmd97.mix'
_VERSION_SUFFIX = re.compile(r'_(\d+(?:\.\d+)+(?:_test)?)$')
_CACHE_METADATA = {'manifest.json', 'update_list.txt', 'version.txt'}
_SPACE_MARGIN = 200 * 1024 * 1024


class ImportCancelled(Exception):
    pass


def _read_text(path):
    raw = Path(path).read_bytes()
    try:
        return raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        return raw.decode('gbk')


def _version_of(root):
    try:
        return _read_text(Path(root) / 'version.txt').strip()
    except OSError:
        return ''


def _load_config(root):
    path = root / 'src' / 'user_config.json'
    if path.is_file():
        data = json.loads(_read_text(path))
        if not isinstance(data, dict):
            raise ValueError('user_config.json 格式错误')
        return data
    # 更早的启动器只有 .lst 文件，复用现有迁移逻辑，但不写回旧目录。
    paths = SimpleNamespace(src_dir=str(root / 'src'), **{
        key: str(root / value) for key, value in vars(PathConfig()).items()
        if key.endswith('_lst')})
    legacy = UserConfig(paths)
    legacy._migrate_from_lst()
    return {key: value for key, value in legacy._data.items()
            if value != _DEFAULTS.get(key)}


def _load_bucket(root, label):
    """读取 .temp/release 或 .temp/test 的安装清单，不完整时返回 None。"""
    folder = root / '.temp' / label
    try:
        manifest = json.loads(_read_text(folder / 'manifest.json'))
        version, files = str(manifest['version']), dict(manifest['files'])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if not files or any(not (folder / f'{name}_{version}').is_file() for name in files):
        return None
    return SimpleNamespace(label=label, folder=folder, version=version, files=files)


def _inside(name):
    """拒绝清单或压缩包里指向目录之外的名字。"""
    parts = str(name).replace('\\', '/').split('/')
    return bool(name) and not any(part in ('', '..') or ':' in part for part in parts)


def _installed_names(bucket):
    """清单中会安装到根目录的文件（展开 ZIP 与 MIX 分片）。"""
    names = set()
    for name in bucket.files:
        lower = name.lower()
        chunk = re.match(r'^(.+)_\d+\.mix$', name, re.I)
        if chunk:
            names.add(chunk.group(1) + '.mix')
        elif lower.endswith('.zip'):
            with zipfile.ZipFile(bucket.folder / f'{name}_{bucket.version}') as archive:
                for member in archive.infolist():
                    if member.is_dir() or not member.file_size:
                        continue
                    try:
                        names.add(member.filename.encode('cp437').decode('gbk'))
                    except (UnicodeDecodeError, UnicodeEncodeError):
                        names.add(member.filename)
        else:
            names.add(name)
    return {name.replace('\\', '/') for name in names
            if _inside(name) and name.lower() not in NEVER_IMPORT}


def _inner_code(root):
    """返回 (内测码, Windows 用户名)，未认证时返回 None。"""
    try:
        code, name = _read_text(root / 'src' / 'inner_test_member.lst').splitlines()[0].split('#')
    except (OSError, ValueError, IndexError):
        return None
    return code.strip(), name.strip()


def _login_name():
    try:
        return os.getlogin()
    except OSError:
        return ''


def inspect_source(source, target):
    """检查旧目录并返回可导入内容；目录不合适时抛出 ValueError。"""
    source, target = Path(source).resolve(), Path(target).resolve()
    if source == target:
        raise ValueError('选择的是当前启动器所在目录，请选择旧启动器的目录。')
    if not (source / 'src').is_dir() or not (
            (source / 'src' / 'user_config.json').is_file()
            or (source / 'src' / 'first_run.cc').is_file()
            or (source / 'src' / 'base.lst').is_file()):
        raise ValueError('这里不是启动器目录，请选择 StartGame.exe 所在的文件夹。')
    try:
        config = _load_config(source)
    except (OSError, ValueError) as exc:
        raise ValueError(f'无法读取旧启动器的配置文件：{exc}') from exc

    inner = _inner_code(source)
    saves_dir = source / 'Saved Games'
    saves = sorted(p for p in saves_dir.rglob('*') if p.is_file()) if saves_dir.is_dir() else []
    try:
        installed = _read_text(source / 'src' / 'first_run.cc').strip()[:1] == '0'
    except OSError:
        installed = True
    game = installed and bool(_version_of(source)) and all(
        (source / name).is_file() for name in ESSENTIAL_GAME_FILES)
    return SimpleNamespace(
        root=source, config=config, version=_version_of(source), saves=saves,
        inner=inner, inner_usable=bool(inner and inner[1] == _login_name()),
        display_name=str(config.get('display_name') or ''),
        available={
            PROFILE: bool(any(config.get(key) for key in PROFILE_KEYS) or inner
                          or (source / 'game_info.dat').is_file()),
            SETTINGS: True, GAME: game, SAVES: bool(saves)})


class LegacyImporter:
    def __init__(self, info, target, user_config, *, is_inner=False,
                 progress=None, status=None, cancelled=None):
        self.info = info
        self.source = info.root
        self.target = Path(target).resolve()
        self.user_config = user_config
        self.is_inner = is_inner
        self.progress = progress or (lambda value: None)
        self.status = status or (lambda text: None)
        self.cancelled = cancelled or (lambda: False)
        self.notes = []
        self._backup_dir = None
        self._total = self._done = 0
        self._percent = -1

    def run(self, items):
        items = {item for item in items if self.info.available.get(item)}
        inner = self.is_inner or (PROFILE in items and self.info.inner_usable)
        plan = self._plan_game(inner) if GAME in items else None
        saves = self.info.saves if SAVES in items else []
        self._total = sum(p.stat().st_size for p in saves)
        if plan:
            self._total += sum(src.stat().st_size for src, _, _ in plan.files)
        self._check_space()

        # 大文件先行；配置和安装标记最后写，中途失败时仍可重试或正常下载。
        if plan:
            self._copy_game(plan)
        if saves:
            self._copy_saves(saves)
        values = {}
        if PROFILE in items:
            self.status('正在导入个人资料…')
            values.update(self._profile())
        if SETTINGS in items:
            self.status('正在导入设置…')
            values.update(self._settings())
        if plan:
            values.update(plan.config)
        if values:
            self._commit(values)
        if plan:
            self._write('version.txt', plan.version)
            for key in ('release_version_history', 'test_version_history'):
                if plan.config.get(key):
                    self._write(f'src/{key}.lst', plan.config[key])
            self._write('src/first_run.cc', '0')
        self.progress(100)
        return self.notes

    # ---- 游戏文件 ----

    def _plan_game(self, inner):
        release = _load_bucket(self.source, 'release')
        test = _load_bucket(self.source, 'test') if inner else None
        version, root_files = self.info.version, {}
        if '_test' in version and not inner:
            # 当前 Windows 用户没有内测资格，停在内测版将收不到更新，改用正式版。
            if release is None:
                raise ValueError('旧目录正在使用内测版，而内测认证无法用于当前 Windows 用户，'
                                 '且没有完整的正式版缓存，无法导入游戏文件。')
            version = release.version
            for name in _installed_names(release):
                versioned = release.folder / f'{name}_{version}'
                path = versioned if versioned.is_file() else release.folder / name
                if not path.is_file():
                    raise ValueError(f'旧目录的正式版缓存缺少 {name}，无法导入游戏文件。')
                root_files[name] = path
            self.notes.append(f'内测认证无法用于当前 Windows 用户，游戏已导入为正式版 {version}。')
        else:
            # 内测更新是增量的，清单不等于完整安装，因此以旧根目录的实际文件为准。
            names = set(PathConfig().update_filenames) | set(EXTRA_GAME_FILES)
            names |= {p.name for p in self.source.glob('expandmd*.mix')}
            for bucket in (release, test):
                if bucket:
                    names |= _installed_names(bucket)
            root_files = {name: self.source / name for name in names
                          if (self.source / name).is_file()}
        lowered = {name.lower() for name in root_files}
        for name in ESSENTIAL_GAME_FILES:
            if name.lower() not in lowered:
                raise ValueError(f'旧目录缺少 {name}，无法导入游戏文件。')

        files, manifests = [], []
        for bucket in (release, test):
            if bucket is None:
                continue
            expected = {f'{name}_{bucket.version}': digest
                        for name, digest in bucket.files.items()}
            for path in sorted(p for p in bucket.folder.rglob('*') if p.is_file()):
                relative = path.relative_to(bucket.folder).as_posix()
                suffix = _VERSION_SUFFIX.search(relative)
                if (relative in _CACHE_METADATA or path.suffix in ('.part', '.tmp')
                        or suffix and suffix.group(1) != bucket.version):
                    continue
                files.append((path, f'.temp/{bucket.label}/{relative}', expected.get(relative)))
            manifests.append(bucket)
        files += [(path, name, None) for name, path in sorted(root_files.items())]
        config = {'release_version_history': '', 'test_version_history': ''}
        music = self.source / MUSIC_PACK
        if music.is_file():
            if MUSIC_PACK not in root_files:
                files.append((music, MUSIC_PACK, None))
            config['current_music_pack'] = self.info.config.get('current_music_pack', 'default')
        old = self.info.config
        config['release_version_history'] = (
            release.version if release else old.get('release_version_history')
            or ('' if '_test' in version else version))
        if inner:
            config['test_version_history'] = (
                test.version if test else version if '_test' in version else '')
        return SimpleNamespace(version=version, files=files, manifests=manifests, config=config)

    def _copy_game(self, plan):
        for source, relative, digest in plan.files:
            self.status(f'正在复制 {Path(relative).name}')
            self._copy(source, self.target / relative, digest)
        for bucket in plan.manifests:
            self._copy(bucket.folder / 'manifest.json',
                       self.target / '.temp' / bucket.label / 'manifest.json')

    # ---- 存档 ----

    def _copy_saves(self, saves):
        skipped = 0
        for path in saves:
            destination = self.target / path.relative_to(self.source)
            if destination.exists():
                skipped += 1
                continue
            self.status(f'正在复制存档 {path.name}')
            self._copy(path, destination)
        if skipped:
            self.notes.append(f'{skipped} 个同名存档已存在，保留了当前目录中的版本。')

    # ---- 个人资料与设置 ----

    def _profile(self):
        old = self.info.config
        if old.get('user_code'):
            values = {key: old.get(key, _DEFAULTS.get(key, '')) for key in PROFILE_KEYS}
        else:
            values = {key: old[key] for key in PROFILE_KEYS if old.get(key)}
        values.update((key, value) for key, value in old.items()
                      if key.startswith('have_signed_'))
        if old.get('user_profiles_cache'):
            values['user_profiles_cache'] = {
                **(self.user_config.get('user_profiles_cache') or {}),
                **old['user_profiles_cache']}
        if self._kbn_compatible() and old.get('kbn_unlocked'):
            values['kbn_unlocked'] = {
                **(self.user_config.get('kbn_unlocked') or {}), **old['kbn_unlocked']}
        for name in ('game_info.dat', 'game_info.json'):
            if (self.source / name).is_file():
                self._replace_small(self.source / name, name)
        if self.info.inner_usable:
            name = 'src/inner_test_member.lst'
            self._replace_small(self.source / name, name)
        elif self.info.inner:
            self.notes.append('内测认证绑定了另一个 Windows 用户名，未导入，需要重新认证。')
        return values

    def _settings(self):
        old = self.info.config
        values = {key: old[key] for key in SETTING_KEYS if key in old}
        if self._kbn_compatible():
            values.update((key, old[key]) for key in KBN_SELECTION_KEYS if old.get(key))
        page = str(old.get('page_path') or '').replace('\\', '/')
        if page:
            name = f'src/{page.rsplit("/", 1)[-1]}'
            if (self.source / name).is_file():
                self._replace_small(self.source / name, name)
                values['page_path'] = './' + name
            else:
                self.notes.append('旧目录中没有找到自定义首页文件，首页使用默认内容。')
        self._merge_hotkeys()
        return values

    def _kbn_compatible(self):
        # 与 UserConfig.load 一致：旧目录版本的看板娘选择和解锁记录会被重置。
        return self.info.config.get('kbn_catalog_version') == _DEFAULTS['kbn_catalog_version']

    def _merge_hotkeys(self):
        """逐项合并快捷键，保留新版本新增的按键。"""
        source, target = self.source / 'KeyboardMD.ini', self.target / 'KeyboardMD.ini'
        if not source.is_file():
            return
        current = read_section(target, 'Hotkey')
        changed = {key: value for key, value in read_section(source, 'Hotkey').items()
                   if value.isdigit() and current.get(key) != value}
        if changed:
            self._backup(target)
            for key, value in changed.items():
                write_setting(target, 'Hotkey', key, value)

    def _commit(self, values):
        config_path = Path(self.user_config.json_path)
        self._backup(config_path if config_path.is_absolute() else self.target / config_path)
        self.user_config.apply_import(values)

    # ---- 文件工具 ----

    def _check_space(self):
        free = shutil.disk_usage(self.target).free
        if self._total + _SPACE_MARGIN > free:
            raise ValueError(f'磁盘空间不足：需要约 {(self._total + _SPACE_MARGIN) / 1024 ** 3:.1f} GB，'
                             f'剩余 {free / 1024 ** 3:.1f} GB。')

    def _replace_small(self, source, relative):
        self._backup(self.target / relative)
        self._copy(source, self.target / relative)

    def _backup(self, path):
        if not path.is_file():
            return
        if self._backup_dir is None:
            self._backup_dir = (self.target / '.temp' / 'import_backup'
                                / datetime.now().strftime('%Y%m%d_%H%M%S'))
        destination = self._backup_dir / path.relative_to(self.target)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)

    def _write(self, relative, text):
        path = self.target / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')

    def _copy(self, source, destination, digest=None):
        destination.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(
            prefix=f'.{destination.name}.', suffix='.tmp', dir=destination.parent)
        try:
            checksum = hashlib.sha256()
            with os.fdopen(handle, 'wb') as output, open(source, 'rb') as stream:
                while chunk := stream.read(4 * 1024 * 1024):
                    if self.cancelled():
                        raise ImportCancelled()
                    output.write(chunk)
                    if digest:
                        checksum.update(chunk)
                    self._advance(len(chunk))
            if digest and checksum.hexdigest() != digest:
                raise ValueError(f'旧目录中的 {source.name} 已损坏（校验不一致），请取消勾选“游戏文件”后重试。')
            if destination.exists() and not os.access(destination, os.W_OK):
                os.chmod(destination, stat.S_IWRITE)
            os.replace(temporary, destination)
        finally:
            if os.path.exists(temporary):
                os.remove(temporary)

    def _advance(self, size):
        self._done += size
        percent = min(99, self._done * 100 // max(self._total, 1))
        if percent != self._percent:
            self._percent = percent
            self.progress(percent)


def run_import(info, target, user_config, items, **callbacks):
    logging.info('[LegacyImport] start source=%s items=%s', info.root, sorted(items))
    notes = LegacyImporter(info, target, user_config, **callbacks).run(items)
    logging.info('[LegacyImport] finished')
    return notes
