# -*- coding: utf-8 -*-
"""WIKI 站点同步模块

实现离线 WIKI（本地 HTML 静态站点）的分发与协作编辑：

1. 下载（普通用户侧）：
   用 dulwich（纯 Python Git 库）从 Gitee 仓库 clone / pull 最新 WIKI 文件，
   天然支持增量（git 只传输 diff），避免逐文件 HTTP 请求导致的限流。

2. 上传（编辑者侧）：
   编辑者在启动器里修改本地 WIKI 文件后，由本模块扫描改动，
   通过 Gitee 开放 API（contents 接口）逐个文件上传（创建/更新/删除），
   编辑者无需了解任何 git 知识。

设计说明：
   - 上传端每次只改少数文件，走 Gitee API 请求量小，合理；
   - 下载端要拉取海量小文件，走 git（dulwich）增量，避免 API 限流；
   - 编辑者本地改动通过“文件内容哈希清单”识别（不依赖 git 工作区状态），
     对“直接用记事本改 html”的场景最友好。
"""
import os
import json
import base64
import urllib.request
import urllib.parse
import urllib.error
import time

from launcher_lib.core.logger import log_info, log_error, log_warning

# 本地发布状态文件名（存放于 src 目录，避免污染 git 仓库）
SYNC_STATE_FILENAME = 'wiki_sync_state.json'

# Gitee API 基础地址
GITEE_API_BASE = 'https://gitee.com/api/v5'

# 上传时的默认提交说明
DEFAULT_COMMIT_MESSAGE = '启动器更新 WIKI 内容'


def _file_sha256(filepath: str) -> str:
    """计算文件的 SHA256"""
    import hashlib
    h = hashlib.sha256()
    try:
        with open(filepath, 'rb') as f:
            for chunk in iter(lambda: f.read(65536), b''):
                h.update(chunk)
        return h.hexdigest()
    except Exception as e:
        log_error(f'[wiki_sync.py] _file_sha256: 计算失败 {filepath} - {e}')
        return ''


class WikiGiteeApi:
    """通过 Gitee API v5 的 contents 接口操作 WIKI 仓库文件。

    用于编辑者侧上传：创建 / 更新 / 删除单个文件。
    """

    def __init__(self, owner, repo, branch='master', token=''):
        """
        参数:
            owner: Gitee 仓库所有者（命名空间），如 'ccworld'
            repo:  Gitee 仓库名，如 'waw_wiki'
            branch: 分支名，默认 'master'
            token: Gitee access_token（编辑者才需要，普通用户留空）
        """
        self.owner = owner
        self.repo = repo
        self.branch = branch
        self.token = token
        self.api_base = GITEE_API_BASE

    # ------------------------------------------------------------------
    # 底层 HTTP 请求
    # ------------------------------------------------------------------
    def _request(self, method, path, params=None):
        """向 Gitee contents 接口发起请求，返回解析后的 JSON 字典。

        参数:
            method: 'GET' / 'POST' / 'PUT' / 'DELETE'
            path:   仓库内文件相对路径，如 'pages/1-xxx/index.html'
            params: 额外表单参数（不含 access_token，会自动追加）
        """
        url = f'{self.api_base}/repos/{self.owner}/{self.repo}/contents/{urllib.parse.quote(path, safe="/")}'

        if method.upper() == 'GET':
            query = {'ref': self.branch}
            if self.token:
                query['access_token'] = self.token
            url = url + '?' + urllib.parse.urlencode(query)
            body = None
            headers = {'User-Agent': 'WAWLauncher/1.0'}
        else:
            payload = dict(params or {})
            payload['access_token'] = self.token
            payload['branch'] = self.branch
            body = urllib.parse.urlencode(payload).encode('utf-8')
            headers = {
                'User-Agent': 'WAWLauncher/1.0',
                'Content-Type': 'application/x-www-form-urlencoded',
            }

        req = urllib.request.Request(url, data=body, headers=headers, method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read().decode('utf-8')
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            # 404 表示文件不存在，调用方据此判断创建还是更新
            if e.code == 404:
                return None
            err_body = ''
            try:
                err_body = e.read().decode('utf-8', errors='replace')
            except Exception:
                pass
            log_error(f'[wiki_sync.py] Gitee API {method} {path} 失败: HTTP {e.code} - {err_body[:200]}')
            raise
        except Exception as e:
            log_error(f'[wiki_sync.py] Gitee API {method} {path} 异常: {e}')
            raise

    def get_file(self, path):
        """获取文件元信息，返回 (content_bytes, sha)；不存在返回 (None, None)"""
        data = self._request('GET', path)
        if not data:
            return None, None
        content = data.get('content')
        sha = data.get('sha')
        if content:
            try:
                content_bytes = base64.b64decode(content)
            except Exception:
                content_bytes = b''
        else:
            content_bytes = b''
        return content_bytes, sha

    def create_file(self, path, content_bytes, message=DEFAULT_COMMIT_MESSAGE):
        """新建文件"""
        params = {
            'content': base64.b64encode(content_bytes).decode('ascii'),
            'message': message,
        }
        self._request('POST', path, params)
        log_info(f'[wiki_sync.py] 已创建文件: {path}')

    def update_file(self, path, content_bytes, sha, message=DEFAULT_COMMIT_MESSAGE):
        """更新已有文件（需提供 sha 做乐观锁）"""
        params = {
            'content': base64.b64encode(content_bytes).decode('ascii'),
            'sha': sha,
            'message': message,
        }
        self._request('PUT', path, params)
        log_info(f'[wiki_sync.py] 已更新文件: {path}')

    def delete_file(self, path, sha, message=DEFAULT_COMMIT_MESSAGE):
        """删除文件"""
        params = {
            'sha': sha,
            'message': message,
        }
        self._request('DELETE', path, params)
        log_info(f'[wiki_sync.py] 已删除文件: {path}')

    def latest_commit(self):
        """Return the latest remote commit summary for publish reporting."""
        url = f'{GITEE_API_BASE}/repos/{self.owner}/{self.repo}/commits'
        query = urllib.parse.urlencode({
            'access_token': self.token,
            'sha': self.branch,
            'page': 1,
            'per_page': 1,
        })
        req = urllib.request.Request(
            f'{url}?{query}',
            headers={'User-Agent': 'WAWLauncher/1.0'},
            method='GET',
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            commits = json.loads(resp.read().decode('utf-8'))
        if not commits:
            return ''
        commit = commits[0]
        sha = commit.get('sha', '')[:10]
        message = (commit.get('commit') or {}).get('message', '').splitlines()[0]
        return f'{sha} {message}'.strip()

    def upload_file(self, path, content_bytes, message=DEFAULT_COMMIT_MESSAGE):
        """上传单个文件：自动判断是新建还是更新。

        返回 'created' / 'updated'。
        """
        _, sha = self.get_file(path)
        if sha:
            self.update_file(path, content_bytes, sha, message)
            return 'updated'
        self.create_file(path, content_bytes, message)
        return 'created'


class WikiGitSyncer:
    """用 dulwich（纯 Python Git）从 Gitee 仓库拉取 WIKI 站点文件。

    首次 clone，后续 pull（增量）。本地始终与远程分支保持一致。
    """

    def __init__(self, owner, repo, branch='master', local_dir='', progress_callback=None):
        self.owner = owner
        self.repo = repo
        self.branch = branch
        self.local_dir = local_dir
        self.progress_callback = progress_callback

    def _progress_stream(self):
        callback = self.progress_callback
        class Stream:
            def write(_, data):
                if isinstance(data, bytes):
                    data = data.decode('utf-8', errors='replace')
                log_info(f'[wiki_sync.py] dulwich raw progress: {data!r}', force=True)
                for line in str(data).splitlines():
                    if line.strip():
                        if callback:
                            callback(line.strip())
            def flush(_):
                pass
        return Stream()

    def _repo_url(self):
        return f'https://gitee.com/{self.owner}/{self.repo}.git'

    def _import_dulwich(self):
        """返回 (porcelain, Repo) 或抛出 ImportError"""
        from dulwich import porcelain
        from dulwich.repo import Repo
        return porcelain, Repo

    def clone(self):
        """首次克隆仓库到 local_dir。

        若目标目录已存在且非空（旧解压的静态站点、非 git 仓库），
        先克隆到临时目录，再原子替换旧目录，确保以 Gitee 仓库为唯一权威源。
        """
        import shutil
        porcelain, _ = self._import_dulwich()
        repo_url = self._repo_url()
        # 确保父目录存在
        parent = os.path.dirname(os.path.abspath(self.local_dir))
        os.makedirs(parent, exist_ok=True)

        if os.path.isdir(self.local_dir) and os.listdir(self.local_dir):
            # 旧数据存在：克隆到临时目录后替换
            tmp_dir = self.local_dir + '.clone_tmp'
            if os.path.isdir(tmp_dir):
                shutil.rmtree(tmp_dir, ignore_errors=True)
            porcelain.clone(repo_url, tmp_dir, checkout=True, errstream=self._progress_stream())

            backup = self.local_dir + '.old'
            if os.path.isdir(backup):
                shutil.rmtree(backup, ignore_errors=True)
            os.rename(self.local_dir, backup)
            os.rename(tmp_dir, self.local_dir)
            shutil.rmtree(backup, ignore_errors=True)
            log_info(f'[wiki_sync.py] 已克隆 WIKI 仓库并替换旧数据: {repo_url} -> {self.local_dir}')
        else:
            porcelain.clone(repo_url, self.local_dir, checkout=True, errstream=self._progress_stream())
            log_info(f'[wiki_sync.py] 已克隆 WIKI 仓库: {repo_url} -> {self.local_dir}')

    def pull(self):
        """拉取最新（fetch + 强制同步到远程分支）。

        采用 fetch + reset --hard 而非 merge，确保本地与远程完全一致，
        避免本地编辑残留导致的合并冲突（普通用户本地不应有改动）。
        """
        porcelain, Repo = self._import_dulwich()
        repo_url = self._repo_url()

        if not os.path.isdir(os.path.join(self.local_dir, '.git')):
            self.clone()
            return

        repo = Repo(self.local_dir)
        # fetch 远程分支
        porcelain.fetch(repo, remote_location=repo_url, errstream=self._progress_stream())
        # reset --hard 到远程分支，强制本地工作区 = 远程
        remote_ref = f'refs/remotes/origin/{self.branch}'.encode('utf-8')
        porcelain.reset(repo, 'hard', treeish=remote_ref)
        log_info(f'[wiki_sync.py] 已拉取并同步 WIKI 仓库到分支 {self.branch}')

    def sync(self):
        """对外统一入口：clone（首次）或 pull（后续）"""
        if not os.path.isdir(os.path.join(self.local_dir, '.git')):
            self.clone()
        else:
            self.pull()


class WikiSyncManager:
    """WIKI 同步门面：封装下载（pull）与发布（push）的高层流程。

    使用方式：
        mgr = WikiSyncManager(paths, user_config)
        mgr.pull()    # 普通用户：同步最新
        mgr.push()    # 编辑者：发布本地改动
    """

    def __init__(self, paths, user_config):
        self.paths = paths
        self.user_config = user_config
        self.owner = getattr(paths, 'wiki_gitee_owner', 'ccworld')
        self.repo = getattr(paths, 'wiki_gitee_repo', 'waw_wiki')
        self.branch = getattr(paths, 'wiki_gitee_branch', 'master')
        self.local_dir = getattr(paths, 'wiki_dir', './debug/ra2waw_recursive_dump')
        self.state_path = os.path.join(getattr(paths, 'src_dir', './src'), SYNC_STATE_FILENAME)
        # 硬编码 token（config 中配置，优先级高于 user_config 存储的 token）
        self._builtin_token = getattr(paths, 'wiki_gitee_token', '')

    # ------------------------------------------------------------------
    # 发布状态（文件内容哈希清单）
    # ------------------------------------------------------------------
    def _load_state(self):
        """读取发布状态 {相对路径: sha256}"""
        if not os.path.exists(self.state_path):
            return {}
        try:
            with open(self.state_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return data.get('files', {}) if isinstance(data, dict) else {}
        except Exception as e:
            log_error(f'[wiki_sync.py] _load_state: 读取失败 - {e}')
            return {}

    def _save_state(self, files):
        """保存发布状态"""
        try:
            os.makedirs(os.path.dirname(self.state_path), exist_ok=True)
            with open(self.state_path, 'w', encoding='utf-8') as f:
                json.dump({'files': files}, f, ensure_ascii=False, indent=2)
        except Exception as e:
            log_error(f'[wiki_sync.py] _save_state: 保存失败 - {e}')

    def _collect_files(self):
        """遍历 local_dir 下所有文件（排除 .git），返回 {相对路径: sha256}"""
        result = {}
        base = self.local_dir
        if not os.path.isdir(base):
            return result
        for root, dirs, files in os.walk(base):
            # 排除 .git 目录
            dirs[:] = [d for d in dirs if d != '.git']
            for name in files:
                full = os.path.join(root, name)
                rel = os.path.relpath(full, base).replace(os.sep, '/')
                sha = _file_sha256(full)
                if sha:
                    result[rel] = sha
        return result

    def _scan_changes(self):
        """对比本地文件与发布状态，返回 (added, modified, deleted)"""
        from dulwich import porcelain
        from dulwich.repo import Repo
        status = porcelain.status(Repo(self.local_dir))
        decode = lambda p: p.decode('utf-8', 'replace') if isinstance(p, bytes) else str(p)
        added, modified, deleted = [], [], []
        added.extend(decode(p) for p in (status.untracked or []))
        for changes in (status.staged or {}, status.unstaged or {}):
            if isinstance(changes, dict):
                added.extend(decode(p) for p in changes.get('add', []))
                modified.extend(decode(p) for p in changes.get('modify', []))
                deleted.extend(decode(p) for p in changes.get('delete', []))
        return added, modified, deleted, {}

    # ------------------------------------------------------------------
    # 下载（pull）
    # ------------------------------------------------------------------
    def pull(self, progress_callback=None):
        """同步最新 WIKI 内容（dulwich clone / pull）。

        pull 前先检查本地是否有未发布的改动：
        - 有改动：跳过 reset --hard，返回警告，保护本地编辑内容不被覆盖。
        - 无改动：正常 reset --hard，与远程保持一致。

        返回 (bool, str)：是否成功、结果描述。
        """
        try:
            if progress_callback:
                progress_callback('正在启动 Git 同步...')
            pull_started = time.time()
            log_info('[wiki_sync.py] pull: 开始执行 Git fetch/pull', force=True)
            before_commit = self._local_head()
            # 检查本地是否有未发布的改动
            staged = unstaged = untracked = []
            if os.path.isdir(os.path.join(self.local_dir, '.git')):
                from dulwich import porcelain
                from dulwich.repo import Repo
                status = porcelain.status(Repo(self.local_dir))
                staged = list(status.staged or [])
                unstaged = list(status.unstaged or [])
                untracked = list(status.untracked or [])
            has_local_changes = bool(staged or unstaged or untracked)
            if has_local_changes:
                detail = f'暂存 {len(staged)}，未暂存 {len(unstaged)}，未跟踪 {len(untracked)}'
                log_warning(f'[wiki_sync.py] pull: 本地有未发布改动（{detail}），跳过同步以保护本地内容')
                return False, (
                    f'本地有未发布的改动（{detail}），已跳过自动同步。\n'
                    '请先点击「发布更改」将改动上传，再同步最新版本。'
                )

            syncer = WikiGitSyncer(self.owner, self.repo, self.branch, self.local_dir, progress_callback)
            syncer.sync()
            log_info(f'[wiki_sync.py] pull: Git fetch/pull 执行完成，耗时 {time.time() - pull_started:.2f}s', force=True)
            log_info(f'[wiki_sync.py] pull: Git 流程完成，总耗时 {time.time() - pull_started:.2f}s（未执行全量哈希扫描）', force=True)
            after_commit = self._local_head()
            if before_commit and after_commit and before_commit == after_commit:
                result = 'WIKI 已是最新版本（没有远端更新）'
            elif before_commit and after_commit:
                result = f'WIKI 已更新到最新版本（commit {before_commit[:8]} -> {after_commit[:8]}）'
            else:
                result = 'WIKI 已同步到最新版本'
            log_info(f'[wiki_sync.py] pull: 结果={result}', force=True)
            return True, result
        except ImportError:
            log_error('[wiki_sync.py] pull: 缺少 dulwich 库')
            return False, '缺少 dulwich 库，无法同步 WIKI（请安装 dulwich）'
        except Exception as e:
            log_error(f'[wiki_sync.py] pull: {e}')
            return False, f'同步 WIKI 失败：{e}'

    def _local_head(self):
        """Return the checked-out commit id for user-facing sync reporting."""
        try:
            from dulwich.repo import Repo
            repo = Repo(self.local_dir)
            return repo.head().decode('ascii')
        except Exception:
            return ''

    # ------------------------------------------------------------------
    # 发布（push）
    # ------------------------------------------------------------------
    def push(self, token, message=DEFAULT_COMMIT_MESSAGE, progress_callback=None):
        """发布本地改动（Gitee API 上传）。

        参数:
            token: Gitee access_token（编辑者提供）
            message: 提交说明
        返回 (bool, str, dict)：是否成功、结果描述、统计信息。
        """
        if not token:
            return False, '未配置 Gitee access_token，无法发布', {}

        added, modified, deleted, local_files = self._scan_changes()
        total = len(added) + len(modified) + len(deleted)
        # 以 Git 工作树为最终依据，避免旧的哈希状态文件导致漏报改动。
        if os.path.isdir(os.path.join(self.local_dir, '.git')):
            try:
                from dulwich import porcelain
                from dulwich.repo import Repo
                git_status = porcelain.status(Repo(self.local_dir))
                decode = lambda p: p.decode('utf-8', 'replace') if isinstance(p, bytes) else str(p)
                untracked = list(git_status.untracked or [])
                staged = git_status.staged or {}
                unstaged = git_status.unstaged or {}
                # dulwich 返回 {'add'/'modify'/'delete': [路径]} 分类字典。
                staged_add = list(staged.get('add', [])) if isinstance(staged, dict) else []
                staged_mod = list(staged.get('modify', [])) if isinstance(staged, dict) else []
                staged_del = list(staged.get('delete', [])) if isinstance(staged, dict) else []
                unstaged_add = list(unstaged.get('add', [])) if isinstance(unstaged, dict) else []
                unstaged_mod = list(unstaged.get('modify', [])) if isinstance(unstaged, dict) else []
                unstaged_del = list(unstaged.get('delete', [])) if isinstance(unstaged, dict) else []
                added = [decode(p) for p in untracked + staged_add + unstaged_add]
                modified = [decode(p) for p in staged_mod + unstaged_mod]
                deleted = [decode(p) for p in staged_del + unstaged_del]
                total = len(added) + len(modified) + len(deleted)
                if total:
                    log_info(f'[wiki_sync.py] push: Git 检测到改动 added={added}, modified={modified}, deleted={deleted}', force=True)
            except Exception as e:
                log_warning(f'[wiki_sync.py] push: Git 状态检测失败，继续使用哈希状态: {e}')
        if total == 0:
            return True, '没有检测到改动，无需发布', {'added': 0, 'modified': 0, 'deleted': 0}

        api = WikiGiteeApi(self.owner, self.repo, self.branch, token)

        stat = {'added': 0, 'modified': 0, 'deleted': 0, 'failed': 0}
        errors = []
        done = 0

        def emit(message):
            percent = int(done * 100 / total) if total else 100
            log_info(f'[wiki_sync.py] push: {message} ({percent}%)', force=True)
            if progress_callback:
                try:
                    progress_callback(message, percent)
                except TypeError:
                    progress_callback(message)

        # 新增
        for path in added:
            full = os.path.join(self.local_dir, path.replace('/', os.sep))
            try:
                with open(full, 'rb') as f:
                    content = f.read()
                emit(f'正在处理文件: {path}')
                api.upload_file(path, content, message)
                stat['added'] += 1
            except Exception as e:
                stat['failed'] += 1
                errors.append(f'{path}: {e}')
                log_error(f'[wiki_sync.py] push 新增失败 {path}: {e}')
            finally:
                done += 1

        # 修改
        for path in modified:
            full = os.path.join(self.local_dir, path.replace('/', os.sep))
            try:
                with open(full, 'rb') as f:
                    content = f.read()
                emit(f'正在处理文件: {path}')
                api.upload_file(path, content, message)
                stat['modified'] += 1
            except Exception as e:
                stat['failed'] += 1
                errors.append(f'{path}: {e}')
                log_error(f'[wiki_sync.py] push 更新失败 {path}: {e}')
            finally:
                done += 1

        # 删除
        for path in deleted:
            try:
                emit(f'正在处理文件: {path}')
                _, sha = api.get_file(path)
                if sha:
                    api.delete_file(path, sha, message)
                stat['deleted'] += 1
            except Exception as e:
                stat['failed'] += 1
                errors.append(f'{path}: {e}')
                log_error(f'[wiki_sync.py] push 删除失败 {path}: {e}')
            finally:
                done += 1

        # 无论是否全部成功，只要没有失败，就更新本地发布状态
        if progress_callback:
            try:
                progress_callback('发布处理完成', 100)
            except TypeError:
                progress_callback('发布处理完成')

        if stat['failed'] == 0:
            # 本地 git 状态也强制同步到远程（保持 git 仓库干净）
            self._reset_local_git()
            try:
                commit_info = api.latest_commit()
                if commit_info:
                    log_info(f'[wiki_sync.py] push: latest commit {commit_info}', force=True)
            except Exception as e:
                commit_info = ''
                log_warning(f'[wiki_sync.py] push: failed to read commit log: {e}')

        desc = f"新增 {stat['added']}，修改 {stat['modified']}，删除 {stat['deleted']}"
        if stat['failed'] == 0 and commit_info:
            desc += f'，最新提交 {commit_info}'
        if stat['failed'] > 0:
            desc += f"，失败 {stat['failed']}"
            return False, desc + '\n' + '\n'.join(errors[:5]), stat
        return True, '发布成功：' + desc, stat

    def _reset_local_git(self):
        """发布成功后，把本地 git 仓库强制同步到远程，保持状态一致。"""
        try:
            syncer = WikiGitSyncer(self.owner, self.repo, self.branch, self.local_dir)
            syncer.pull()
        except Exception as e:
            log_warning(f'[wiki_sync.py] _reset_local_git: 本地 git 同步失败（不影响发布结果）- {e}')

    def has_token(self):
        """是否已配置编辑者 token（优先使用 config 硬编码）"""
        return bool(self._builtin_token or self.user_config.get('wiki_gitee_token', ''))

    def get_token(self):
        """获取 token：优先返回 config 硬编码，其次 user_config 存储的"""
        return self._builtin_token or self.user_config.get('wiki_gitee_token', '')

    def set_token(self, token):
        self.user_config.set('wiki_gitee_token', token)
        self.user_config.save()
