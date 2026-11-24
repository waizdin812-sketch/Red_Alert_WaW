"""Build a pinned GPLv3 WAE YR fork with native launcher embedding."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import urllib.request
import zipfile
import os
from concurrent.futures import ThreadPoolExecutor
ROOT = Path(__file__).resolve().parents[2]
REVISION = '6d8c4bf2044982980d165f8640b4093869f7788a'
RELEASE = 'https://github.com/CnCNet/WorldAlteringEditor/releases/download/v1.9.9.1/WorldAlteringEditor_YurisRevenge.zip'
RELEASE_SHA256 = 'e64c70af04355219e54715222b9c6a3fa5541544d9ef03a930e2a7a42e25ec8f'
NL = chr(10)
CRLF = chr(13) + NL


def replace(path, old, new):
    data = path.read_bytes()
    bom = data.startswith(bytes.fromhex('efbbbf'))
    text = data.decode('utf-8-sig').replace(CRLF, NL)
    if old not in text:
        raise RuntimeError(f'Upstream patch anchor missing: {path}: {old[:50]}')
    path.write_bytes((bytes.fromhex('efbbbf') if bom else b'') + text.replace(old, new, 1).replace(NL, CRLF).encode())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dotnet', default='dotnet')
    parser.add_argument('--source', type=Path)
    parser.add_argument('--release', type=Path)
    parser.add_argument('--work', type=Path)
    args = parser.parse_args()
    work = args.work or ROOT / '.temp/map-editor-build'
    work.mkdir(parents=True, exist_ok=True)
    source = work / 'source'
    if source.exists():
        shutil.rmtree(source)
    origin = str(args.source) if args.source else 'https://github.com/CnCNet/WorldAlteringEditor.git'
    subprocess.run(['git', 'clone', '--no-hardlinks', origin, str(source)], check=True)
    subprocess.run(['git', '-C', str(source), 'checkout', '--detach', REVISION], check=True)
    archive = args.release or work / 'upstream-yr.zip'
    if not archive.exists():
        urllib.request.urlretrieve(RELEASE, archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != RELEASE_SHA256:
        raise ValueError('Official release archive SHA-256 mismatch')
    release = work / 'assets'
    if release.exists():
        shutil.rmtree(release)
    with zipfile.ZipFile(archive) as bundle:
        for item in bundle.infolist():
            if not (release / item.filename).resolve().is_relative_to(release.resolve()):
                raise ValueError('Invalid release archive path')
        bundle.extractall(release)
    project = source / 'src/TSMapEditor'
    bridge = (ROOT / 'tools/map_editor/WawEmbeddedHost.cs').read_text()
    (project / 'Rendering/WawEmbeddedHost.cs').write_bytes(bridge.replace(CRLF, NL).replace(NL, CRLF).encode())
    replace(project / 'Program.cs', 'new GameClass().Run();', NL.join([
        'var game = new GameClass();',
        '        var gameDirectory = Environment.GetEnvironmentVariable("WAW_EDITOR_GAME_DIR");',
        '        if (!string.IsNullOrEmpty(gameDirectory))',
        '            Settings.UserSettings.Instance.GameDirectory.UserDefinedValue = gameDirectory;',
        '        game.Run();']))
    replace(project / 'Rendering/GameClass.cs', '        InitMainMenu();',
            '        WawEmbeddedHost.Attach(Window.Handle);' + NL + '        InitMainMenu();')
    replace(project / 'Rendering/GameClass.cs', '        powerSaveManager.Update();',
            '        WawEmbeddedHost.Update();' + NL + '        powerSaveManager.Update();')
    replace(project / 'UI/UIManager.cs', '        InitialDisplayModeSet = true;',
            '        InitialDisplayModeSet = true;' + NL + '        if (WawEmbeddedHost.Enabled) { RefreshRenderResolution(); return; }')
    signature = '    private void ToggleFullscreen_Triggered(object sender, EventArgs e)' + NL + '    {'
    replace(project / 'UI/UIManager.cs', signature, signature + NL + '        if (WawEmbeddedHost.Enabled) return;')
    replace(project / 'UI/UIManager.cs', '        WindowManager.SetMaximizeBox(true);',
            '        if (!WawEmbeddedHost.Enabled) WindowManager.SetMaximizeBox(true);')
    csproj = project / 'TSMapEditor.csproj'
    replace(csproj, '<PackageReference Include="MonoGame.Content.Builder.Task" Version="3.8.6.1" />', '')
    replace(csproj, '<Target Name="RestoreDotnetTools" BeforeTargets="Restore">', '<Target Name="RestoreDotnetTools" BeforeTargets="Never">')
    output = work / 'publish'
    subprocess.run([args.dotnet, 'publish', str(csproj), '-c', 'Release', '-r', 'win-x64',
                    '--self-contained', 'true', '-p:EnableWindowsTargeting=true', '-o', str(output)], check=True, cwd=source)
    install(source, release, output, archive)


def install(source, release, output, archive):
    destination = ROOT / '.temp' / 'MapEditor'
    files = {}
    for base in (release, output):
        for path in base.rglob('*'):
            if path.is_file():
                files[path.relative_to(base)] = path
    # Keep official compiled shaders and the YR configuration in the final bundle.
    for folder in ('Config', 'Content'):
        for path in (release / folder).rglob('*'):
            if path.is_file():
                files[path.relative_to(release)] = path
    def copy(item):
        relative, path = item
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    with ThreadPoolExecutor(max_workers=16) as pool:
        list(pool.map(copy, files.items()))
    for name in ('COPYING', 'LICENSE.txt'):
        shutil.copy2(source / name, destination / name)
    source_archive = output.parent / 'corresponding-source.zip'
    with zipfile.ZipFile(source_archive, 'w', zipfile.ZIP_DEFLATED) as bundle:
        for directory, dirs, names in os.walk(source):
            dirs[:] = [name for name in dirs if name not in ('.git', 'bin', 'obj')]
            for name in names:
                path = Path(directory) / name
                bundle.write(path, path.relative_to(source))
    shutil.copy2(source_archive, destination / source_archive.name)
    settings = destination / 'MapEditorSettings.ini'
    if not settings.exists():
        settings.write_text(NL.join(['[General]', 'Language=zh-Hans', '[Display]', 'TargetFPS=60', 'FullscreenWindowed=no', '']))
    manifest = {'protocol': 1, 'revision': REVISION, 'upstream': RELEASE,
                'archive_sha256': hashlib.sha256(archive.read_bytes()).hexdigest()}
    (destination / 'waw-embedded.json').write_text(json.dumps(manifest, indent=2))
    print('Installed embedded editor:', destination)


if __name__ == '__main__':
    main()
