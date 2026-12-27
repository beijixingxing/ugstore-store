## 应用上架 / 更新登记

- [ ] 新应用源登记（在根 `apps.json` 的 `sources` 新增一项）
- [ ] 变更已有登记（修改源地址 / `appnames` / 下架）

### 应用信息

- 应用名称：
- `appname`（应用 ID）：
- 应用源地址（raw `apps.json`）：
- 应用主页 / 仓库：
- 支持的架构：`amd64` / `arm64`
- 应用简介：

### 自测确认

- [ ] `appname` 与 UPK 内 `project.yaml` 的 `app_id` 一致
- [ ] 应用源可公开访问，`apps.json` 为合法 JSON，图标和下载链接可访问
- [ ] 已在 UGOS 设备上实测安装、打开、停止/启动、升级（如为更新）、卸载
- [ ] 本地已运行 `python3 scripts/validate_catalog.py apps.json --check-remote` 通过（CI 也会自动校验）
- [ ] 更新时 `upk_version` 已增大且使用新的 UPK 文件名
- [ ] 已确认拥有该应用的分发权，应用不含恶意代码或凭据窃取行为
- [ ] 了解：合并后本应用源的版本更新会自动生效，无需再次提 PR；源地址/appname 变更需重新提 PR
