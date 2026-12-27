# ugstore-store

UGStore 应用商店的官方目录源。

- [`apps.json`](apps.json)：商店目录（`main` 分支根目录）。商店内置 GitHub 商店源，也可在「设置」的「自定义目录源」里添加自己的目录源。
- [`DEVELOPERS.md`](DEVELOPERS.md)：开发者接入与上架流程。初次上架通过 PR 将应用源登记到 `apps.json` 的 `sources`，后续版本由开发者更新自己的 `apps.json` 自动生效，无需重复提 PR。
- [`apps.schema.json`](apps.schema.json)：目录 JSON Schema（编辑器校验与字段说明）。
- [`scripts/validate_catalog.py`](scripts/validate_catalog.py)：本地/CI 校验脚本；[`SECURITY.md`](SECURITY.md) 说明安全问题报告方式。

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
