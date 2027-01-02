# ugstore-store

UG store 的官方目录源。

## 已上架应用

| 应用 | 应用 ID | 版本 | 分类 | 平台 | 简介 |
|---|---|---|---|---|---|
| **Suwayomi** | `com.beijixing.suwayomi` | 2.4.73.0005 | media | amd64 / arm64 | 开源漫画阅读服务器，兼容 Mihon（Tachiyomi）扩展源，支持书库管理、自动更新、离线下载与备份；桌面窗口直接打开，自带 JRE。 |
| **Fluxor** | `com.beijixing.fluxor` | 2.2.1.0005 | network | amd64 / arm64 | Mihomo（Clash.Meta）管理面板与订阅生成：内核启停/热重载、订阅合并/切换、规则与流量隧道、TProxy 透明代理与 TUN、实时流量与节点测速。Docker 应用。 |
| **go-music-dl** | `com.beijixing.gomusicdl` | 1.1.13.0006 | media | amd64 / arm64 | 聚合搜索与下载多平台音乐（网易云、QQ、酷狗、酷我、咪咕、汽水等），网页试听、下载无损与歌词，也可把 NAS 已有音乐建成本地音乐库。 |
| **Komga** | `com.beijixing.komga` | 1.30.3.0015 | media | amd64 / arm64 | 开源漫画与电子书服务器，支持 CBZ/CBR/PDF/EPUB、多用户、阅读进度同步与 OPDS；自带 JRE，桌面窗口直接打开。 |
| **论坛签到助手** | `com.beijixing.clubcheckin` | 0.1.0.0044 | utility | amd64 / arm64 | 自动签到本站论坛：日历视图展示已签/漏签，支持连续签到统计、每日定时+随机抖动、失败通知；Cookie 仅保存在本机并加密。 |
| **轻视频** | `com.beijixing.litevideo` | 1.1.8.0003 | media | amd64 / arm64 | 本地短视频播放器：把 NAS 上的短视频、剧集和音乐整理成上下滑信息流，支持合集、番剧、播放历史与多用户。 |
| **UG Store** | `com.beijixing.ugstore` | 0.1.0.0068 | utility | amd64 / arm64 | 第三方应用商店：浏览应用目录、查看本机已安装应用与可用更新；填写 UGOS 管理员账号后可直接安装/更新/卸载。 |
| **SillyTavern** | `com.beijixing.sillytavern` | 1.0.0.0028 | ai | amd64 / arm64 | SillyTavern 1.20.1 原生应用：角色卡、世界书、预设、扩展、中文界面；多用户使用原生账号，数据按账号隔离保存在 NAS。 |
| **爪爪岛** | `com.beijixing.tangmaolab` | 0.12.0.0002 | game | amd64 / arm64 | 面向亲子编程学习的开源 3D 海岛算术游戏：和宠物一起探险、练算术，包含纸艺工坊、伙伴对战、深海秘境与精灵王国；家长后台、每日游玩时长、语音朗读。非官方 UGOS 打包版（PolyForm 非商业许可）。 |
| **道理鱼音乐** | `com.beijixing.daoliyu` | 1.0.6.0007 | media | amd64 / arm64 | 私有音乐管理系统：音乐库扫描与标签整理、专辑/歌手/歌单、歌词、有声书、音乐视频，在线转码与串流。 |
| **Magpie** | `com.beijixing.magpie` | 0.1.0.0007 | ai | amd64 / arm64 | AI 计划池网关：把多家 AI 订阅 / API Key 聚合成一个本地网关，配额用尽自动切换，带 Web 面板管理供应商、路由组、用量与网关 Key。 |
| **红果短剧** | `com.beijixing.hongguo` | 0.22.0.0002 | media | amd64 / arm64 | 红果短剧网页版：在 NAS 桌面窗口内浏览、播放与下载短剧，支持账号同步、收藏追剧、自定义 JS 数据源与下载到 NAS。非官方 UGOS 打包版（上游 hongguo-web 以 GPL-3.0 开源，仅供个人学习与自用）。 |
| **壁纸** | `com.beijixing.wallpaper` | 0.1.0.0027 | utility | amd64 / arm64 | 管理并真正更换 UGOS 系统桌面壁纸：浏览 NAS 上的图片文件夹、点开看大图、挑选多张图片或整个文件夹加入轮播队列，按设定间隔自动换壁纸；需在应用内设置填写 UGOS 管理员账号。 |
| **x.erp 进销存** | `com.beijixing.xerp` | 3.1.1.0001 | utility | amd64 / arm64 | 轻量级 ERP：商品与库存、销售采购、往来财务、人事报表，支持多账套、多仓库、角色权限与开放 API；数据保存在 NAS 本地 SQLite 并每日自动备份。非官方 UGOS 打包版（上游 x.erp 以 AGPL-3.0 开源）。 |
| **魔方简历** | `com.beijixing.magicresume` | 2.0.15.0012 | utility | amd64 / arm64 | 中文界面、实时预览的 AI 简历编辑器：多套模板、深色模式、导出 PDF/长图/Markdown、AI 润色与语法检查、PDF 简历导入，支持任意服务商 API Key；简历与配置自动保存到 NAS 数据目录。 |
| **音乐坞 MusicDock** | `com.beijixing.musicdock` | 2.1.1.0005 | media | amd64 / arm64 | 多音源聚合音乐播放器与下载器：网易云、酷我、5sing、Audius 等音源并行搜索，无损优先下载并写入封面、歌手、专辑与歌词，每首歌独立文件夹（歌名 - 歌手）；支持下载队列、本地曲库、公开歌单导入与同步歌词。 |
| **Motrix 下载器** | `com.beijixing.motrix` | 2.7.3.0008 | utility | amd64 / arm64 | 全功能下载管理器（HTTP/FTP/BitTorrent/磁力），aria2 内核，中文界面桌面窗口直接使用；下载保存到 NAS，支持限速、选种子文件、定时任务、浏览器扩展与插件。非官方 UGOS 打包版。 |
| **ZCode 工作台** | `com.beijixing.zcode` | 0.1.0.0006 | ai | amd64 / arm64 | 在 NAS 上运行的 ZCode 4.2.4 AI 编程工作台（官方渲染层 + 官方运行时）：浏览器或手机打开即可对话、派发任务、浏览工作区，应用内登录 Z.AI / BigModel；支持多工作区与出网代理，仅管理员可用。非官方 UGOS 打包版（上游 ZCode 闭源）。 |
| **Readest Lite 阅读器** | `com.beijixing.readestlite` | 8.23.4.0011 | media | amd64 / arm64 | 自托管电子书阅读器：EPUB/PDF/MOBI/AZW3、书库与阅读进度同步、批注笔记、词典翻译、TTS 朗读、OPDS 书源与收件箱；无边框自绘窗口，数据保存在 NAS 本地。非官方 UGOS 打包版（上游 AGPL-3.0 开源）。 |

每个应用的图标见 [`icons/`](icons/)（多数为 `<appname 末段>.png`；UG Store 使用版本化文件名 `ugstore-0053.png`，内容与 `ugstore.png` 相同）。当前 19 个应用由维护者直接维护在根 `apps.json`；外部开发者可通过 `sources` 登记自己的应用源，流程见 [`DEVELOPERS.md`](DEVELOPERS.md)。

## 仓库内容

- [`apps.json`](apps.json)：商店目录（`main` 分支根目录）。商店内置 GitHub 商店源，也可在「设置」的「自定义目录源」里添加自己的目录源。
- [`icons/`](icons/)：已上架应用的图标（PNG）。
- [`DEVELOPERS.md`](DEVELOPERS.md)：开发者接入与上架流程。初次上架通过 PR 将应用源登记到 `apps.json` 的 `sources`，后续版本由开发者更新自己的 `apps.json` 自动生效，无需重复提 PR。
- [`apps.schema.json`](apps.schema.json)：目录 JSON Schema（编辑器校验与字段说明）。
- [`scripts/validate_catalog.py`](scripts/validate_catalog.py)：本地/CI 校验脚本；[`SECURITY.md`](SECURITY.md) 说明安全问题报告方式。
- **最新版本资产**：[`store-assets-latest`](https://github.com/beijixingxing/ugstore-store/releases/tag/store-assets-latest) 仅包含当前 `apps.json` 中各应用的最新版本 UPK（amd64 / arm64），由 GitHub Actions 在目录更新时自动同步；历史旧版本不再保留。下载地址、大小与 SHA-256 以 `apps.json` 的 `assets[]` 为准。

常用字段：`appname`、`display_name`、`subtitle`、`description`、`version`、`upk_version`、`service_port`、`category`（`ai` / `network` / `utility` / `media` / `automation` / `download` / `content` / `system` / `browser` / `game`）、`platforms`、`download_urls`、`assets`（0030 起安装要求按架构登记 `sha256`/`size`）、`post_install_note`、`release_notes`、`build_source`、`install_params`；可选 `gateway_probe`。

## 校验

```bash
# 结构 + 登记源校验（CI 默认步骤）
python3 scripts/validate_catalog.py apps.json --check-remote

# 校验器自测
python3 -m unittest discover -s scripts -p "test_*.py" -v

# 可选：下载并核对 UPK 的真实大小与 SHA-256（耗时较长，可按 --app 限定）
python3 scripts/validate_catalog.py apps.json --check-remote --check-assets --app com.beijixing.ugstore
```

PR 与 push 会由 `.github/workflows/validate-catalog.yml` 自动执行快速校验；完整资产摘要校验可通过 GitHub Actions 的 **Verify catalog assets** 手动触发。

## 许可

MIT，见 [LICENSE](LICENSE)。
