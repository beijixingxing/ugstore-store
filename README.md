# ugstore-store

UGStore 应用商店的目录源。

- `apps.json`：商店目录（`main` 分支根目录）。商店内置 GitHub 商店源，也可在「商店设置 → 自定义目录源」里添加自己的目录源。
- 上架/更新一个应用 = 修改 `apps.json` 对应条目后提交，商店会自动刷新，也可点击商店顶栏的「刷新」立即拉取。
- `download_urls` 按架构提供 UPK 直链（`amd64` / `arm64`），`icon_url` 提供应用图标。
- 常用字段：`appname`、`display_name`、`subtitle`、`description`、`version`、`upk_version`、`service_port`、`category`（`ai` / `network` / `utility` / `media`）、`platforms`、`download_urls`、`post_install_note`；可选 `gateway_probe`。
