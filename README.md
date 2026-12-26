# ugstore-store

UGStore 应用商店的目录源。

- `apps.json`：商店目录（`main` 分支根目录），商店默认从 `https://raw.githubusercontent.com/beijixingxing/ugstore-store/main/apps.json` 拉取，不可用时回退 ugapps dev 源。
- 上架/更新一个应用 = 改 `apps.json` 对应条目后提交，商店 5 分钟内自动刷新，或在商店头像菜单点「刷新目录数据」。
- `download_urls` 按架构给 UPK 直链（建议用 GitHub Release 附件）。
