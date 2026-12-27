# ugstore-store

UGStore 应用商店的目录源。

- `apps.json`：商店目录（`main` 分支根目录）。商店内置 GitHub 商店源，也可在「商店设置 → 自定义目录源」里添加自己的目录源。
- 开发者接入与上架流程见 [DEVELOPERS.md](DEVELOPERS.md)：初次上架通过 PR 将应用源登记到 `apps.json` 的 `sources`，后续版本由开发者更新自己的 `apps.json` 自动生效，无需重复提 PR。
- 常用字段：`appname`、`display_name`、`subtitle`、`description`、`version`、`upk_version`、`service_port`、`category`（`ai` / `network` / `utility` / `media` / `automation` / `download` / `content` / `system` / `browser` / `game`）、`platforms`、`download_urls`、`assets`（0030 起安装要求按架构登记 `sha256`/`size`）、`post_install_note`、`release_notes`、`build_source`、`install_params`；可选 `gateway_probe`。
