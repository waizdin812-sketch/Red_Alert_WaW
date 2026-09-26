"""gamemd.exe 补丁总调度器。

每项补丁独立放在同目录模块中；本类只负责根据配置检测、应用和复核。
"""

import logging

from . import animation_repair, fix_rng, jumpover_list, ini_auto_loading


PATCHES = {
    jumpover_list.NAME: jumpover_list,
    fix_rng.NAME: fix_rng,
    ini_auto_loading.NAME: ini_auto_loading,
    animation_repair.NAME: animation_repair,
}
DEFAULT_PATCH_LIST = [jumpover_list.NAME, fix_rng.NAME]


class PatchExe:
    """根据 ``patch_list`` 管理 gamemd.exe 的可选补丁。"""

    def __init__(self, exe_path, user_config=None, parent_widget=None):
        self.exe_path = exe_path
        self.user_config = user_config
        self.parent_widget = parent_widget

    def patch_names(self):
        if self.user_config is None:
            return list(DEFAULT_PATCH_LIST)
        configured = self.user_config.get("patch_list", None)
        if configured is None:
            return list(DEFAULT_PATCH_LIST)
        if not isinstance(configured, (list, tuple)):
            logging.warning("[PatchExe] invalid patch_list=%r; using defaults", configured)
            return list(DEFAULT_PATCH_LIST)
        return list(dict.fromkeys(str(name) for name in configured))

    def ensure(self):
        names = self.patch_names()
        unknown = [name for name in names if name not in PATCHES]
        if unknown:
            logging.error("[PatchExe] unknown patches: %s", ", ".join(unknown))
            return False

        results = []
        for name in names:
            feature = PATCHES[name]
            if feature.is_applied(self.exe_path):
                results.append((name, True, "already applied"))
                continue
            result = feature.apply(self.exe_path)
            results.append((name, bool(result.get("success")), result.get("message", "")))

        failed = [(name, message) for name, ok, message in results if not ok]
        if failed:
            logging.error("[PatchExe] patch installation failed: %s", failed)
            return False
        if any(not PATCHES[name].is_applied(self.exe_path) for name, _, _ in results):
            logging.error("[PatchExe] post-install verification failed")
            return False

        if self.user_config is not None:
            self.user_config.set("patch_list", names)
            self.user_config.save_if_dirty()
        logging.info("[PatchExe] patches complete: %s", ", ".join(names) or "none")
        return True
