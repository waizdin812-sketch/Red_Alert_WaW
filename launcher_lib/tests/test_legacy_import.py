import hashlib
import json
import os
from types import SimpleNamespace
import zipfile

import pytest

from launcher_lib.core import legacy_import as li
from launcher_lib.core.user_config import UserConfig


def put(root, name, data):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else data.encode('utf-8'))


def make_bucket(root, label, version, files):
    for name, data in files.items():
        put(root, f'.temp/{label}/{name}_{version}', data)
    put(root, f'.temp/{label}/manifest.json', json.dumps({
        'version': version,
        'files': {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}}))


def zipped(tmp_path, name, data):
    path = tmp_path / 'member.zip'
    with zipfile.ZipFile(path, 'w') as archive:
        archive.writestr(name, data)
    return path.read_bytes()


@pytest.fixture
def dirs(tmp_path, monkeypatch):
    monkeypatch.setattr(li, '_login_name', lambda: 'player')
    old, new = tmp_path / 'old', tmp_path / 'new'
    put(old, 'src/user_config.json', json.dumps({
        'user_code': '123_abcde', 'known_user_codes': ['123_abcde'], 'display_name': '指挥官',
        'avatar_jpeg': 'QUJD', 'sign_in_days': 9, 'have_signed_123_abcde': '2026 12 30 1',
        'user_profiles_cache': {'123_abcde': {'display_name': '指挥官'}},
        'kbn_catalog_version': 1113, 'kbn_unlocked': {'heros|tany|happy': True},
        'kbn_hero': 'ldml', 'ui_state': 5, 'force_windowed': 1, 'window_resolution': '1280x720',
        'page_path': './src/page.png', 'current_music_pack': '国风',
        'multicpu': 0, 'screen_set': True, 'resolution_user_selected': True,
        'glm_api_key': 'old-key', 'wiki_gitee_token': 'secret'}))
    put(old, 'src/first_run.cc', '0')
    put(old, 'src/page.png', 'page')
    put(old, 'src/inner_test_member.lst', 'code#player')
    put(old, 'game_info.dat', 'records')
    put(old, 'KeyboardMD.ini', '[Hotkey]\nOptions=99\n')
    put(old, 'ddraw.ini', 'old ddraw')
    put(old, 'RA2MD.INI', 'old ra2md')
    put(old, 'Saved Games/A.SAV', 'save-a')
    put(old, 'Saved Games/B.SAV', 'save-b')
    put(old, 'version.txt', '1.9.4.1\n')
    for name in ('gamemd.exe', 'langmd.mix', 'expandmd99.mix', 'expandmd97.mix', 'expandmd98.mix'):
        put(old, name, 'root-' + name)
    make_bucket(old, 'release', '1.9.4.1', {
        'gamemd.exe': b'release-exe', 'langmd.mix': b'release-lang',
        'expandmd99.zip': zipped(tmp_path, 'expandmd99.mix', b'release-99')})
    put(old, '.temp/release/expandmd99.mix', b'release-99')
    put(old, '.temp/release/gamemd.exe_1.9.3.0', 'stale')
    put(old, '.temp/release/version.txt', '1.9.5.0')
    put(new, 'ddraw.ini', 'new ddraw')
    put(new, 'RA2MD.INI', 'new ra2md')
    put(new, 'KeyboardMD.ini', '[Hotkey]\nOptions=27\nNewCommand=65\n')
    put(new, 'src/first_run.cc', '1')
    put(new, 'version.txt', '1.9.0.0')
    return old, new


def config_for(root):
    config = UserConfig(SimpleNamespace(src_dir=str(root / 'src')))
    config.save()
    return config


def snapshot(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()}


def run(old, new, items=(li.PROFILE, li.SETTINGS, li.GAME, li.SAVES), **kwargs):
    config = config_for(new)
    notes = li.run_import(li.inspect_source(old, new), new, config, items, **kwargs)
    return config, notes, json.loads((new / 'src/user_config.json').read_text(encoding='utf-8'))


def test_full_import(dirs):
    old, new = dirs
    before = snapshot(old)
    config, notes, saved = run(old, new)
    assert snapshot(old) == before
    assert notes == []
    assert saved['display_name'] == '指挥官' and saved['avatar_jpeg'] == 'QUJD'
    assert saved['have_signed_123_abcde'] == '2026 12 30 1'
    assert saved['ui_state'] == 5 and saved['kbn_hero'] == 'ldml'
    assert saved['page_path'] == './src/page.png' and saved['current_music_pack'] == '国风'
    assert saved['release_version_history'] == '1.9.4.1'
    # 不导入的键保持新启动器的值
    assert saved['multicpu'] == 1 and not saved['screen_set'] and not saved['resolution_user_selected']
    assert saved['glm_api_key'] != 'old-key' and saved['wiki_gitee_token'] == ''
    assert (new / 'ddraw.ini').read_text() == 'new ddraw'
    assert (new / 'RA2MD.INI').read_text() == 'new ra2md'
    assert (new / 'KeyboardMD.ini').read_text() == '[Hotkey]\nOptions=99\nNewCommand=65\n'
    for name in ('gamemd.exe', 'expandmd97.mix', 'expandmd98.mix', 'game_info.dat',
                 'src/page.png', 'src/inner_test_member.lst', 'Saved Games/A.SAV'):
        assert (new / name).read_bytes() == (old / name).read_bytes(), name
    assert (new / 'version.txt').read_text() == '1.9.4.1'
    assert (new / 'src/first_run.cc').read_text() == '0'
    assert (new / '.temp/release/gamemd.exe_1.9.4.1').is_file()
    assert (new / '.temp/release/manifest.json').is_file()
    assert not (new / '.temp/release/gamemd.exe_1.9.3.0').exists()
    assert not (new / '.temp/release/version.txt').exists()
    assert not list(new.rglob('*.tmp'))
    # 关闭启动器时的回写不能覆盖导入结果
    config.set('force_windowed', 0)
    config.save()
    assert json.loads((new / 'src/user_config.json').read_text(encoding='utf-8'))['force_windowed'] == 1


def test_only_selected_items(dirs):
    old, new = dirs
    _, _, saved = run(old, new, (li.SAVES,))
    assert (new / 'Saved Games/B.SAV').is_file()
    assert saved['display_name'] == '' and not (new / 'gamemd.exe').exists()
    assert (new / 'src/first_run.cc').read_text() == '1'


def test_existing_data_is_backed_up_and_saves_kept(dirs):
    old, new = dirs
    put(new, 'game_info.dat', 'new records')
    put(new, 'Saved Games/A.SAV', 'new save')
    _, notes, _ = run(old, new)
    backup, = (new / '.temp/import_backup').iterdir()
    assert (backup / 'game_info.dat').read_text() == 'new records'
    assert (backup / 'src/user_config.json').is_file() and (backup / 'KeyboardMD.ini').is_file()
    assert (new / 'Saved Games/A.SAV').read_text() == 'new save'
    assert any('1 个同名存档' in note for note in notes)


def make_test_install(old):
    put(old, 'version.txt', '1.9.4.5_test')
    make_bucket(old, 'test', '1.9.4.5_test', {'gamemd.exe': b'test-exe'})


def test_inner_install_keeps_test_version(dirs):
    old, new = dirs
    make_test_install(old)
    _, _, saved = run(old, new)
    assert (new / 'version.txt').read_text() == '1.9.4.5_test'
    assert (new / 'gamemd.exe').read_text() == 'root-gamemd.exe'
    assert saved['test_version_history'] == '1.9.4.5_test'
    assert saved['release_version_history'] == '1.9.4.1'
    assert (new / '.temp/test/gamemd.exe_1.9.4.5_test').is_file()


def test_other_windows_user_falls_back_to_release(dirs, monkeypatch):
    old, new = dirs
    make_test_install(old)
    monkeypatch.setattr(li, '_login_name', lambda: 'someone')
    _, notes, saved = run(old, new)
    assert (new / 'version.txt').read_text() == '1.9.4.1'
    assert (new / 'gamemd.exe').read_bytes() == b'release-exe'
    assert (new / 'expandmd99.mix').read_bytes() == b'release-99'
    assert saved['test_version_history'] == ''
    assert not (new / 'src/inner_test_member.lst').exists() and not (new / '.temp/test').exists()
    assert len(notes) == 2


def test_game_import_without_cache(dirs):
    old, new = dirs
    (old / '.temp/release/manifest.json').unlink()
    _, _, saved = run(old, new)
    assert (new / 'expandmd98.mix').is_file()
    assert saved['release_version_history'] == '1.9.4.1'


@pytest.mark.parametrize('failure', ['corrupt', 'cancel', 'space'])
def test_failure_leaves_profile_and_install_state(dirs, monkeypatch, failure):
    old, new = dirs
    kwargs, error = {}, ValueError
    if failure == 'corrupt':
        put(old, '.temp/release/langmd.mix_1.9.4.1', 'broken')
    elif failure == 'cancel':
        kwargs, error = {'cancelled': lambda: True}, li.ImportCancelled
    else:
        monkeypatch.setattr(li.shutil, 'disk_usage', lambda path: SimpleNamespace(free=1))
    with pytest.raises(error):
        run(old, new, **kwargs)
    saved = json.loads((new / 'src/user_config.json').read_text(encoding='utf-8'))
    assert saved['display_name'] == ''
    assert (new / 'src/first_run.cc').read_text() == '1'
    assert (new / 'version.txt').read_text() == '1.9.0.0'
    assert not list(new.rglob('*.tmp'))


def test_rejects_wrong_directory(dirs, tmp_path):
    old, new = dirs
    with pytest.raises(ValueError, match='当前启动器'):
        li.inspect_source(new, new)
    with pytest.raises(ValueError, match='不是启动器目录'):
        li.inspect_source(tmp_path, new)


def test_uninstalled_game_not_offered(dirs):
    old, new = dirs
    put(old, 'src/first_run.cc', '1')
    assert not li.inspect_source(old, new).available[li.GAME]


def test_lst_only_launcher(dirs):
    old, new = dirs
    (old / 'src/user_config.json').unlink()
    put(old, 'src/base.lst', '7\n2020 1 1 1\n')
    put(old, 'src/ui.lst', '3')
    _, _, saved = run(old, new)
    assert saved['sign_in_days'] == 7 and saved['ui_state'] == 3
    assert not (old / 'src/user_config.json').exists()


def test_archive_member_outside_root_is_ignored(dirs, tmp_path):
    old, new = dirs
    make_bucket(old, 'release', '1.9.4.1', {
        'x.zip': zipped(tmp_path, '../evil.exe', b'x'), 'ddraw.ini': b'cached'})
    assert li._installed_names(li._load_bucket(old, 'release')) == set()


def test_ui_flow(dirs, monkeypatch):
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PyQt5 import QtWidgets
    from launcher_lib.ui import legacy_import as ui
    old, new = dirs
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    monkeypatch.chdir(new)
    monkeypatch.setattr(ui, 'is_game_process_running', lambda: False)
    monkeypatch.setattr(ui.QFileDialog, 'getExistingDirectory', lambda *a: str(old))
    shown = []
    monkeypatch.setattr(ui.QMessageBox, 'question',
                        lambda parent, title, text, *a: shown.append(text) or ui.QMessageBox.Yes)
    monkeypatch.setattr(ui.QMessageBox, 'information', lambda parent, title, text: shown.append(text))
    monkeypatch.setattr(ui.QMessageBox, 'warning', lambda parent, title, text: shown.append(text))

    class Host(QtWidgets.QWidget):
        closed = False

        def closeEvent(self, event):
            self.closed = True

    host = Host()
    host.user_config = config_for(new)
    host.first_run = '1'
    host.show()
    ui.import_from_old_launcher(host)
    assert '版本 1.9.4.1' in shown[0] and '指挥官' in shown[0]
    assert '导入完成' in shown[1] and host.closed
    assert (new / 'gamemd.exe').is_file()

    # 已安装游戏时跳过游戏文件
    host.first_run = '0'
    (new / 'gamemd.exe').unlink()
    ui.import_from_old_launcher(host)
    assert '已安装游戏，跳过' in shown[2] and not (new / 'gamemd.exe').exists()
    app.processEvents()
