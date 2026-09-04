# -*- coding: utf-8 -*-
"""WIKI 站点同步模块（全 git 方案）

实现离线 WIKI（本地 HTML 静态站点）的分发与协作编辑，统一使用 git：

1. 下载（普通用户侧）：
   用 dulwich（纯 Python Git 库）从 Gitee 仓库 clone / pull 最新 WIKI 文件，
   天然支持增量（git 只传输 diff）。

2. 上传（编辑者侧）：
   编辑者在启动器里修改本地 WIKI 文件后，点击「发布更改」，
   启动器后台用 dulwich 执行 add + commit + push，
   与下载侧完全统一，天然拥有增量、历史与冲突检测能力。

设计说明：
   - 上传与下载共用同一套 git 机制，状态天然一致，无需额外对齐；
   - 凭证（Gitee 用户名 + 私人令牌）由编辑者首次点击「编辑」时输入，
     保存在本地 src 配置中，不硬编码、不随启动器分发；
   - 编辑者无需了解任何 git 知识，全程只需点击按钮。
"""
import os
import subprocess
import time
import urllib.request

from launcher_lib.core.logger import log_info, log_error, log_warning

# 上传时的默认提交说明
DEFAULT_COMMIT_MESSAGE = '启动器更新 WIKI 内容'

# 提交作者/提交者标识（不影响 push 认证，仅作为 git 元数据）
GIT_COMMITTER_NAME = 'WIKI Editor'
GIT_COMMITTER_EMAIL = 'wiki@waw.local'


class WikiPushConflict(Exception):
    """Raised before creating a local commit when the remote branch moved."""

    def __init__(self, remote_ref, local_ref):
        self.remote_ref = remote_ref
        self.local_ref = local_ref
        super().__init__(remote_ref, local_ref)


def _git_status_change_lists(status):
    """从 dulwich porcelain.status 的返回对象中提取 (added, modified, deleted)。

    关键：dulwich 不同版本中 staged/unstaged 字典的键可能是 bytes（b'add'）
    或 str（'add'），此处统一兼容，避免键类型不匹配导致检测不到任何改动。
    """
    def _pick(d, *keys):
        """从 dict 中取第一个存在的键对应的值，否则返回空列表。"""
        if not isinstance(d, dict):
            return []
        for k in keys:
            if k in d:
                v = d[k]
                return list(v) if v else []
        return []

    def _decode(p):
        return p.decode('utf-8', 'replace') if isinstance(p, bytes) else str(p)

    added, modified, deleted = [], [], []

    for changes in (getattr(status, 'staged', None), getattr(status, 'unstaged', None)):
        if isinstance(changes, dict):
            added.extend(_decode(p) for p in _pick(changes, 'add', b'add'))
            modified.extend(_decode(p) for p in _pick(changes, 'modify', b'modify'))
            deleted.extend(_decode(p) for p in _pick(changes, 'delete', b'delete'))
        else:
            # dulwich 0.24.x 返回 unstaged 为文件路径列表；这些都是
            # 工作区修改，不能被当作空状态忽略。
            modified.extend(_decode(p) for p in (changes or []))

    # 未跟踪文件视为新增
    untracked = getattr(status, 'untracked', None) or []
    added.extend(_decode(p) for p in untracked)

    # 去重并保持顺序
    return (
        list(dict.fromkeys(added)),
        list(dict.fromkeys(modified)),
        list(dict.fromkeys(deleted)),
    )


def _filter_line_ending_only_changes(repo, paths):
    """Remove worktree paths differing from the index only by line endings."""
    try:
        index = repo.open_index()
    except Exception:
        return paths
    result = []
    for path in paths:
        raw_path = path.encode('utf-8') if isinstance(path, str) else path
        try:
            entry = index[raw_path]
        except KeyError:
            result.append(path)
            continue
        try:
            with open(os.path.join(repo.path, raw_path.decode('utf-8')), 'rb') as stream:
                worktree = stream.read()
            indexed = repo[entry.sha].data
            if worktree.replace(b'\r\n', b'\n') != indexed.replace(b'\r\n', b'\n'):
                result.append(path)
        except (OSError, KeyError, UnicodeError):
            result.append(path)
    return result


def _get_ref(repo, ref_name):
    """Return a ref value, supporting dulwich refs containers without get()."""
    try:
        return repo.refs[ref_name]
    except KeyError:
        return None


def _is_ancestor(repo, ancestor, descendant):
    """Return whether ancestor is reachable from descendant."""
    pending = [descendant]
    visited = set()
    while pending:
        commit_id = pending.pop()
        if commit_id in visited:
            continue
        if commit_id == ancestor:
            return True
        visited.add(commit_id)
        try:
            pending.extend(repo[commit_id].parents)
        except KeyError:
            return False
    return False


def _make_auth_opener(username, token):
    """构建带 HTTP Basic Auth 的 urllib opener，用于 Gitee HTTPS push 认证。

    Gitee 的 HTTPS 推送认证方式：用户名 = Gitee 账号，密码 = 私人令牌（access_token）。
    """
    password_mgr = urllib.request.HTTPPasswordMgrWithDefaultRealm()
    password_mgr.add_password(None, 'https://gitee.com', username, token)
    auth_handler = urllib.request.HTTPBasicAuthHandler(password_mgr)
    return urllib.request.build_opener(auth_handler)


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

    def push(self, username, token, message=DEFAULT_COMMIT_MESSAGE,
             create_commit=True):
        """提交本地所有改动并推送到远程（add + commit + push）。

        参数:
            username: Gitee 账号（用于 HTTPS Basic Auth）
            token:    Gitee 私人令牌（作为密码）
            message:  提交说明
        """
        porcelain, Repo = self._import_dulwich()
        repo_url = self._repo_url()
        repo = Repo(self.local_dir)

        # Refresh the remote-tracking ref before touching the worktree.  Without
        # this preflight, add/commit creates a local commit against a stale
        # base, and a rejected push leaves that commit behind for the next pull.
        porcelain.fetch(repo, remote_location=repo_url,
                        errstream=self._progress_stream())
        local_ref = repo.head()
        remote_ref_name = f'refs/remotes/origin/{self.branch}'.encode('utf-8')
        remote_ref = _get_ref(repo, remote_ref_name)
        if (remote_ref and local_ref and remote_ref != local_ref
                and not _is_ancestor(repo, remote_ref, local_ref)):
            raise WikiPushConflict(remote_ref, local_ref)

        def _notify(text):
            """向进度回调发送阶段提示（兼容单参数/双参数两种回调签名）。"""
            cb = self.progress_callback
            if not cb:
                return
            try:
                cb(text, -1)
            except TypeError:
                cb(text)

        if create_commit:
            # 1. 暂存所有改动（新增/修改/删除，等价 git add -A）
            _notify('正在暂存改动 (git add)...')
            porcelain.add(repo)

            # 2. 提交
            _notify('正在提交改动 (git commit)...')
            author = f'{GIT_COMMITTER_NAME} <{GIT_COMMITTER_EMAIL}>'.encode('utf-8')
            porcelain.commit(repo, message=message, author=author, committer=author)

        # 3. 推送（HTTPS Basic Auth）
        _notify('正在推送到远程 (git push)...')
        refspec = f'refs/heads/{self.branch}:refs/heads/{self.branch}'
        # 通过 dulwich 自身的 HTTP 客户端传递凭据，不依赖用户安装系统 Git。
        porcelain.push(
            repo,
            remote_location=repo_url,
            refspecs=[refspec],
            username=username,
            password=token,
            errstream=self._progress_stream(),
        )
        # Keep the local remote-tracking ref in sync immediately.  dulwich's
        # push does not consistently update it (unlike command-line git).
        pushed_ref = repo.head()
        if pushed_ref:
            repo.refs[remote_ref_name] = pushed_ref
        # dulwich push does not update the local remote-tracking ref. Refresh
        # it so a successful publish is immediately reflected by origin/<branch>.
        try:
            porcelain.fetch(repo, remote_location=repo_url,
                            errstream=self._progress_stream())
        except Exception as e:
            log_warning(f'[wiki_sync.py] push: 刷新远端跟踪引用失败 - {e}')
        _notify('推送完成')
        log_info(f'[wiki_sync.py] 已推送 WIKI 改动到 {repo_url} 分支 {self.branch}')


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
        log_info(
            f'[wiki_sync.py] WikiSyncManager初始化: cwd={os.getcwd()!r} '
            f'local_dir={self.local_dir!r} abs_local_dir={os.path.abspath(self.local_dir)!r}',
            force=True)

    # ------------------------------------------------------------------
    # 改动检测（基于 git status）
    # ------------------------------------------------------------------
    def _scan_changes(self):
        """基于 git status 检测工作树改动，返回 (added, modified, deleted)。

        兼容 dulwich 不同版本中 staged/unstaged 键为 bytes 或 str 的情况。
        本地不是 git 仓库时返回空列表（由调用方决定后续处理）。
        """
        if not os.path.isdir(os.path.join(self.local_dir, '.git')):
            return [], [], []
        try:
            from dulwich import porcelain
            from dulwich.repo import Repo
            status = porcelain.status(Repo(self.local_dir))
            added, modified, deleted = _git_status_change_lists(status)
            modified = _filter_line_ending_only_changes(Repo(self.local_dir), modified)
            return added, modified, deleted
        except Exception as e:
            log_warning(f'[wiki_sync.py] _scan_changes: git status 检测失败 - {e}')
            return [], [], []

    # ------------------------------------------------------------------
    # 下载（pull）
    # ------------------------------------------------------------------
    def pull(self, progress_callback=None, check_local_changes=False):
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
            has_unpublished_commit = False
            if check_local_changes and os.path.isdir(os.path.join(self.local_dir, '.git')):
                from dulwich import porcelain
                from dulwich.repo import Repo
                repo = Repo(self.local_dir)
                status = porcelain.status(repo)
                # dulwich 返回的 staged/unstaged 是按 add/modify/delete
                # 分类的字典，不能直接 list(dict)，否则空状态会被误判为
                # 3 个改动（字典键本身）。
                def _status_files(changes):
                    if not isinstance(changes, dict):
                        return list(changes or [])
                    files = []
                    for paths in changes.values():
                        files.extend(paths or [])
                    return files
                staged = _status_files(status.staged)
                unstaged = _status_files(status.unstaged)
                untracked = list(status.untracked or [])
                unstaged = _filter_line_ending_only_changes(repo, unstaged)
                remote_ref_name = f'refs/remotes/origin/{self.branch}'.encode('utf-8')
                remote_ref = _get_ref(repo, remote_ref_name)
                local_ref = repo.head()
                has_unpublished_commit = bool(
                    remote_ref and local_ref and local_ref != remote_ref)
                log_info(
                    f'[wiki_sync.py] pull: status仓库={os.path.abspath(self.local_dir)!r} '
                    f'staged={staged!r} unstaged={unstaged!r} untracked={untracked!r} '
                    f'has_unpublished_commit={has_unpublished_commit}',
                    force=True)
            else:
                log_warning(
                    f'[wiki_sync.py] pull: 未找到Git仓库 '
                    f'local_dir={self.local_dir!r} abs={os.path.abspath(self.local_dir)!r}')
            has_local_changes = bool(staged or unstaged or untracked)
            if has_unpublished_commit:
                syncer = WikiGitSyncer(
                    self.owner, self.repo, self.branch, self.local_dir,
                    progress_callback)
                if progress_callback:
                    progress_callback('正在合并本地提交与远程最新版本...')
                from dulwich import porcelain
                porcelain.fetch(
                    repo, remote_location=syncer._repo_url(),
                    errstream=syncer._progress_stream())
                remote_ref = _get_ref(repo, remote_ref_name)
                local_ref = repo.head()
                # The cached remote ref used above may be stale.  A fetch can
                # reveal that the local commit was already published, so do
                # not ask the user to publish it again in that case.
                if remote_ref and local_ref == remote_ref and not has_local_changes:
                    return True, 'WIKI 已是最新版本（本地提交已同步）'
                if remote_ref and local_ref != remote_ref:
                    env = os.environ.copy()
                    env.update({
                        'GIT_COMMITTER_NAME': GIT_COMMITTER_NAME,
                        'GIT_COMMITTER_EMAIL': GIT_COMMITTER_EMAIL,
                    })
                    result = subprocess.run(
                        ['git', '-C', self.local_dir, 'rebase',
                         remote_ref_name.decode('ascii')],
                        capture_output=True, text=True, encoding='utf-8',
                        errors='replace', env=env)
                    if result.returncode:
                        detail = (result.stderr or result.stdout).strip()
                        subprocess.run(
                            ['git', '-C', self.local_dir, 'rebase', '--abort'],
                            capture_output=True, text=True, encoding='utf-8',
                            errors='replace', env=env)
                        return False, (
                            '本地提交与远程版本存在文件冲突，已撤销自动合并以保护内容。\n'
                            f'{detail}\n请处理冲突后再次点击“发布更改”。')
                return True, '已合并本地提交与远程最新版本，请点击“发布更改”完成发布。'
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
    def push(self, username, token, message=DEFAULT_COMMIT_MESSAGE, progress_callback=None):
        """发布本地改动（git add + commit + push）。

        参数:
            username: Gitee 账号
            token:    Gitee 私人令牌（作为 push 密码）
            message:  提交说明
        返回 (bool, str, dict)：是否成功、结果描述、统计信息。
        """
        if not username or not token:
            return False, '未配置 Gitee 账号和令牌，无法发布', {}

        added, modified, deleted = self._scan_changes()
        total = len(added) + len(modified) + len(deleted)
        if total:
            log_info(f'[wiki_sync.py] push: 检测到改动 added={len(added)}, modified={len(modified)}, deleted={len(deleted)}', force=True)

        if not os.path.isdir(os.path.join(self.local_dir, '.git')):
            return False, '本地 WIKI 不是有效的 git 仓库，请先同步最新内容。', {'added': 0, 'modified': 0, 'deleted': 0}

        has_unpublished_commit = False
        if total == 0:
            try:
                from dulwich.repo import Repo
                repo = Repo(self.local_dir)
                remote_ref_name = f'refs/remotes/origin/{self.branch}'.encode('utf-8')
                remote_ref = _get_ref(repo, remote_ref_name)
                has_unpublished_commit = bool(
                    remote_ref and repo.head() != remote_ref)
            except Exception as e:
                log_warning(f'[wiki_sync.py] push: 检查本地提交失败 - {e}')
        if total == 0 and not has_unpublished_commit:
            return True, '没有检测到改动，无需发布', {'added': 0, 'modified': 0, 'deleted': 0}

        try:
            if progress_callback:
                if total:
                    progress_callback(f'检测到 {total} 处改动，正在提交并推送...')
                else:
                    progress_callback('正在推送已合并的本地提交...')
            syncer = WikiGitSyncer(self.owner, self.repo, self.branch, self.local_dir, progress_callback)
            syncer.push(username, token, message, create_commit=bool(total))
        except ImportError:
            return False, '缺少 dulwich 库，无法发布 WIKI（请安装 dulwich）', {'added': 0, 'modified': 0, 'deleted': 0}
        except WikiPushConflict as e:
            old_ref = e.remote_ref.decode('ascii', 'replace')
            new_ref = e.local_ref.decode('ascii', 'replace')
            raw_error = (f'远程 WIKI 分支已发生变化，当前提交无法直接推送。'
                         f'远程引用={old_ref[:8]}，本地引用={new_ref[:8]}。'
                         '请先同步最新版本并重新应用本地修改后再发布。')
            log_error(f'[wiki_sync.py] push: remote changed {old_ref} != {new_ref}')
            return False, f'发布 WIKI 失败：{raw_error}', {'added': 0, 'modified': 0, 'deleted': 0}
        except Exception as e:
            raw_error = str(e)
            if len(e.args) == 2 and all(isinstance(v, bytes) for v in e.args):
                old_ref, new_ref = (v.decode('ascii', 'replace') for v in e.args)
                raw_error = (f'远程 WIKI 分支已发生变化，当前提交无法直接推送。'
                             f'远程引用={old_ref[:8]}，本地引用={new_ref[:8]}。'
                             '请先同步最新版本并重新应用本地修改后再发布。')
            log_error(f'[wiki_sync.py] push: {e!r} -> {raw_error}')
            return False, f'发布 WIKI 失败：{raw_error}', {'added': 0, 'modified': 0, 'deleted': 0}

        desc = f"新增 {len(added)}，修改 {len(modified)}，删除 {len(deleted)}"
        return True, '发布成功：' + desc, {'added': len(added), 'modified': len(modified), 'deleted': len(deleted)}

    def has_token(self):
        """是否已配置编辑者令牌"""
        return bool(self.get_token())

    def get_username(self):
        """获取 Gitee 账号（写死在 config，push 认证时的用户名）"""
        return getattr(self.paths, 'wiki_gitee_username', self.owner)

    def get_token(self):
        return self.user_config.get('wiki_gitee_token', '')

    def set_token(self, token):
        """保存编辑者 Gitee 私人令牌到本地用户配置"""
        self.user_config.set('wiki_gitee_token', token)
        self.user_config.save()
