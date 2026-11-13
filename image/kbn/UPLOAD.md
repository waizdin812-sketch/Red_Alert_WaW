# 看板娘资源发布

将 `kbn_data_1113.json` 上传到 `v1.33-kbn-json` 发行版：

https://gitee.com/ccworld/waw_assets/releases/download/v1.33-kbn-json/kbn_data_1113.json

三个角色分别建立以下发行版，每个目录内的 16 个 MP4 文件以原文件名上传：

| 角色 | 单位 ID / 发行版名称 | CSF 显示名键 | 本地源文件 |
| --- | --- | --- | --- |
| 谭雅 | tany | name:tanya（譚雅） | tany/*.mp4 |
| 柳德米拉 | ldml | name:ldml（柳德米拉） | ldml/*.mp4 |
| 尤里 | yuripr | name:yuriprime（核心尤里） | yuripr/*.mp4 |

例如：

https://gitee.com/ccworld/waw_assets/releases/download/tany/angry_mask.mp4

清单共 24 个动画，48 个文件，包含 SHA256 校验值。上传时不要修改视频内容或文件名。
更新源视频后运行 `conda run -n waw2 python tools/build_kbn_catalog.py` 重新生成清单。

启动器安装包不包含这些视频；首次启动可以没有角色目录，由清单下载并校验。
本工作区保留以上三个目录作为上传源文件。每次启动请求云端清单，网络失败时可使用已缓存的新版清单；不再读取旧版清单或旧动画目录。
