# UGStore 开发者接入说明

UGStore 是面向 UGOS Pro 的第三方应用商店。外部开发者有两种方式让自己的应用出现在商店里：

1. **自定义目录源（无需审核）**：自己托管一份 `apps.json`，用户在商店侧栏「设置」的「自定义目录源」里添加该地址即可看到并安装。适合自用、测试或小范围分发。
2. **官方目录收录（GitHub PR 审核一次）**：首次上架时在官方仓库 `apps.json` 的 `sources` 中登记你的应用源和应用 ID，提 PR 经审核合并后，所有用户默认可见；以后发新版只改你自己的 `apps.json`，商店刷新自动拉取，无需再提 PR。

> 说明：根 `apps.json` 中现有的官方应用由维护者直接维护；外部开发者一律通过下面的 `sources` 方式登记，不需要改官方内联条目。

## 一、应用源（`apps.json`）格式

应用源可以托管在任意公开可访问的 HTTPS 地址（GitHub raw、Gitee raw 或其他静态托管均可），顶层为：

```json
{ "apps": [ { "appname": "com.example.app", ... } ] }
```

当前商店支持的字段：

| 字段 | 必填 | 说明 |
|---|---|---|
| `appname` | 是 | 应用 ID，必须与 UPK 内 `project.yaml` 的 `app_id` 完全一致 |
| `display_name` | 建议 | 列表与详情展示名称 |
| `upk_version` | 是 | 四段版本号 `x.y.z.构建号`（如 `1.0.0.0001`），更新判定只看它是否变大 |
| `assets` | 是（安装校验） | UPK 资产数组；每项含 `kind: "upk"`、`platform`、`url`、`sha256`（64 位小写 hex），可选 `file_name`/`label`/`size`。0030 起商店优先使用 `assets`，缺失摘要会拒绝安装 |
| `download_urls` | 兼容保留 | 按架构的 UPK 直链 `{"amd64": "...", "arm64": "..."}`；仅当条目没有 `assets` 时使用（旧版客户端兼容），新条目请同时填写 |
| `download_url` | 可选 | 不分架构的单一下载直链；在没有 `assets` 且当前架构无 `download_urls` 时兜底（无摘要仍会被安装校验拒绝） |
| `icon_url` | 建议 | 正方形 PNG 图标 HTTPS 直链，需公开可读 |
| `category` | 可选 | 支持 `ai` / `network` / `utility` / `media` / `automation` / `download` / `content` / `system` / `browser` / `game`（其他值会归到 `utility`） |
| `platforms` | 可选 | 可用架构列表，如 `["amd64", "arm64"]` |
| `version` | 可选 | 展示用版本号 |
| `description` | 可选 | 详情页描述 |
| `subtitle` | 可选 | 卡片副标题（单行短句） |
| `homepage_url` | 可选 | 应用主页 |
| `updated_at` | 可选 | 最近更新日期 `YYYY-MM-DD` |
| `service_port` | 可选 | 应用内部端口（用于运行状态/已安装探测） |
| `post_install_note` | 可选 | 安装后的使用提示（详情页无 `release_notes` 时也作为说明展示） |
| `release_notes` | 可选 | 本版更新日志，独立于安装提示 |
| `build_source` | 可选 | `ci` / `manual`；`ci` 会在详情显示「自动构建」 |
| `install_params` | 可选 | 安装前参数表单：`[{"key":"COMIC_DIR","name":"漫画库","description":"选择 comics 目录"}]`。仅支持单行字符串/路径参数（由包内 `project.yaml` parameters 决定类型），首次安装时收集并作为 `parameters` 传给 App Center；更新复用旧值。 |
| `app_type` | 可选 | `native` / `docker` |
| `gateway_probe` | 可选 | `{ "path": "/", "match": "<title>Example</title>" }`，无 `version.json` 的应用用于静态网关识别 |

最小可安装示例（0030 起每个架构必须登记正确的 SHA-256）：

```json
{
  "apps": [
    {
      "appname": "com.example.app",
      "display_name": "示例应用",
      "description": "一句话简介",
      "version": "1.0.0",
      "upk_version": "1.0.0.0001",
      "download_urls": {
        "amd64": "https://example.com/upk/amd64_nasync_com.example.app_1.0.0.0001.upk",
        "arm64": "https://example.com/upk/arm64_nasync_com.example.app_1.0.0.0001.upk"
      },
      "assets": [
        {
          "kind": "upk",
          "platform": "amd64",
          "url": "https://example.com/upk/amd64_nasync_com.example.app_1.0.0.0001.upk",
          "file_name": "amd64_nasync_com.example.app_1.0.0.0001.upk",
          "label": "amd64 安装包",
          "size": 12345678,
          "sha256": "<64位小写hex>"
        },
        {
          "kind": "upk",
          "platform": "arm64",
          "url": "https://example.com/upk/arm64_nasync_com.example.app_1.0.0.0001.upk",
          "file_name": "arm64_nasync_com.example.app_1.0.0.0001.upk",
          "label": "arm64 安装包",
          "size": 12345678,
          "sha256": "<64位小写hex>"
        }
      ],
      "icon_url": "https://example.com/icons/example.png",
      "category": "utility",
      "platforms": ["amd64", "arm64"],
      "service_port": 28200,
      "app_type": "native",
      "post_install_note": "安装完成后的提示"
    }
  ]
}
```

> 计算摘要：`sha256sum <upk文件>`。不同架构的包必须使用各自的真实摘要；摘要不匹配、缺少摘要或上传响应的应用 ID 与 `appname` 不一致时，商店都会拒绝安装。

## 二、官方目录收录（GitHub PR）

首次上架时，在官方仓库根 `apps.json` 的 `sources` 数组中登记你的应用源：

```json
{
  "apps": [ "...现有应用..." ],
  "sources": [
    {
      "url": "https://raw.githubusercontent.com/<owner>/<repo>/main/apps.json",
      "appnames": ["com.example.app"]
    }
  ]
}
```

- `url`：你的 `apps.json` 的公开地址（优先 raw 链接，HTTPS）。
- `appnames`：本次申请收录的应用 ID 白名单。商店只会导入这里列出的 `appname`，同一源里的其他条目会被忽略；要上架多个应用就都列出来（或分开提 PR）。
- 商店会拒绝登记源覆盖官方 `apps` 中的同名应用。
- 登记地址/应用 ID 变更或下架，需要再提 PR。

### 提交步骤

1. Fork 本仓库，在根 `apps.json` 的 `sources` 中添加上述登记项（修改一个应用条目即可，尽量不要改无关内容）。
2. 按 `.github/pull_request_template.md` 填写信息并提交 PR。
3. 维护者审核：确认 `appname` 与 UPK 的 `app_id` 一致、应用源可访问、下载链接与图标可用、有分发权、已做安装/升级/卸载自测。
4. 审核通过合并后，商店刷新即可看到应用；之后发新版**不需要再提 PR**。

### 版本更新（合并后无需 PR）

1. 准备好新 UPK，`upk_version` 必须比上一版大（如 `1.0.0.0002`），UPK 文件名使用新版本号。
2. 上传新包，更新你自己 `apps.json` 里的 `upk_version`、`version`、`download_urls` 与 `assets`（更新 URL、`size`、`sha256`）。
3. 商店后台每 5 分钟刷新一次，用户也可点顶栏「刷新」立即拉取；刷新后新版本自动出现在更新中心。

> 请保持应用源长期稳定可访问；源不可用时商店会记录日志并跳过该源，对应应用在源恢复前不会展示。改源地址或 appname 仍需 PR。

## 三、开发要求与自测

> 本仓库 PR 会自动运行校验器自测与 `scripts/validate_catalog.py apps.json --check-remote`，校验目录结构、分类、按架构 SHA-256、下载链接与登记源；字段定义可参考 [`apps.schema.json`](apps.schema.json)。校验器默认拒绝登记源/下载链接指向 loopback、私网或链路本地地址（本地测试可显式加 `--allow-private`）。提交前可在本地执行：
> ```bash
> python3 -m unittest discover -s scripts -p "test_*.py" -v
> python3 scripts/validate_catalog.py apps.json --check-remote
> # 可选：实际下载 UPK 核对大小与 SHA-256（可按 --app 限定单个应用）
> python3 scripts/validate_catalog.py apps.json --check-remote --check-assets --app com.example.app
> ```


- 使用 ugcli 1.1.0.25 打包，`ugcli check` 通过；`app_id` 与 `project.yaml` 的 `app_id` 一致。
- 更新必须保持同一 `appname`，发布新包使用新的四段版本号和文件名（下载地址缓存时间较长，不能覆盖同名文件）。
- 下载链接按架构填写，至少提供当前用户设备的架构；不要填写带账号密码或内网不可达的地址。
- 应用源与图标需公开可读；不要依赖登录态或 Cookie。
- 遵守权限最小化，不携带凭据，不访问无关目录；确认你拥有应用的分发权。
- 提交前请在 UGOS 设备上实测：安装、打开、停止/启动、升级、卸载；有参数的应用请确认应用中心「配置」入口正常。
- 0030 起商店会强制校验 `assets[].sha256`、`size`（如填写）以及上传响应中的 `app_id` 与 `appname` 一致；请务必登记真实摘要，审核也会人工核对。

## 四、常见问题

- **商店里搜不到应用**：确认官方 `apps.json` 的 `sources` 已合并，且应用源的 `appname` 与登记白名单完全一致；点一下商店「刷新」。
- **发了新版但不提示更新**：检查 `upk_version` 是否变大、下载地址是否更新为新文件名。
- **安装按钮不可用**：当前设备的架构在 `assets` / `download_urls` 中没有对应链接。
- **报「无法验证来源且未登记 SHA-256 摘要」**：为对应架构补充 `assets[].sha256`（64 位小写 hex）。
- **报「摘要不匹配」或「安装包与应用不匹配」**：核对摘要是否对应新包，且 UPK 内 `app_id` 与 `appname` 完全一致。
- **登记源改了但没生效**：应用源缓存约 5 分钟，商店刷新周期也是 5 分钟；手动点「刷新」可立即拉取。
- **源挂了应用消失**：恢复源地址可访问后重新刷新即可；不要频繁更换源地址。
