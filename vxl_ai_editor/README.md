# VXL AI Studio

运行 `VXL_AI_Editor.exe`。完整发行目录需整体分发，内置 Python、Codex、Node、技能和 TokenAdvent 路由配置，不依赖电脑上另行安装这些运行环境。

首次使用请在软件目录 `config.toml` 的 `api_key` 字段填入自己的 TokenAdvent API Key，并保存。该文件包含密钥，应仅保存在本机，不要分享或上传。

TokenAdvent 使用 OpenAI Responses API 路由：`https://tokenadvent.com/v1`。API Key 只从 exe 同目录的 `config.toml` 读取，界面不显示或编辑密钥。对话记录会保留在当前会话中，后续消息会带上此前的用户与 AI 回复。
