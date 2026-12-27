# 安全策略

## 报告漏洞

请**不要**在公开 Issue 中披露安全问题。请通过 GitHub 的私密漏洞报告提交：

- <https://github.com/beijixingxing/ugstore-store/security/advisories/new>

报告中请尽量包含：受影响的 `apps.json` 条目或脚本、复现步骤、影响范围与建议修复方式。请勿附带真实密码、访问令牌、Cookie 或个人隐私数据。

## 范围

本仓库包含 UGStore 的目录清单、校验脚本与 GitHub Actions 配置。以下问题属于本仓库范围：

- 目录校验脚本可被绕过（例如错误接受缺失/错误的 SHA-256、`appname` 校验失效）
- `apps.json` 或登记源中混入恶意链接、凭据或误导性元数据
- GitHub Actions 工作流权限或脚本注入问题

具体应用包（UPK）的功能与安全问题请同时联系对应应用条目中 `homepage_url` 的维护者；UGStore 客户端（商店本体）问题请在对应应用仓库反馈。

## 支持版本

默认只对 `main` 分支的最新目录与校验脚本提供安全更新。
