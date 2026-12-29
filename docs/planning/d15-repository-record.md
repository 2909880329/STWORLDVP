# D-15 仓库配置记录

**记录日期：2026-12-29（Asia/Shanghai）　状态：远端已建立并推送首个基线；许可证与提交身份待负责人最终确认**

| 项目 | 实际决定/状态 |
|---|---|
| 远端地址 | `https://github.com/2909880329/STWORLDVP.git` |
| 可见性 | **公开**（负责人明确回复“公开空仓库”，覆盖计划中私有仓库的推荐；不视为敏感资料存放处） |
| 默认分支 | `main` |
| 本地配置 | 仅 repo-local：`user.name=2909880329`，`user.email=221012552+2909880329@users.noreply.github.com`（GitHub noreply 形式）；未修改全局 Git 身份 |
| 许可证 | **尚未选定，因此未添加 LICENSE 文件**；在负责人选定之前不作开源授权声明 |
| 首个提交 | `76ce1116b20ec39103a270dfd72791b752036cad`，62 个文件，提交信息 `chore: establish approved MVP planning and PoC-01 verification baseline` |
| 推送核验 | GitHub API 查询远端 `main` 的 commit SHA 与本地 HEAD 一致；本地 `main` 跟踪 `origin/main` 且工作区 clean |
| 登录方式 | Git Credential Manager 的 GitHub 浏览器 OAuth；未在仓库/聊天/日志写入密码或 Token |
| 网络备注 | 本机到 `github.com` 默认 DNS 地址不稳定；使用 GitHub 官方前端 IP 的 repo-local `http.curloptResolve` 完成访问/推送，不属于项目内容 |
| 公开前隐私处理 | 日志中本机用户名/机器名替换为 `<local-user>` / `<host>`；本地 Windows 账号标识不包含在提交中。`.venv`、缓存、认证临时日志未提交 |

**仍需负责人：**确认或修改提交显示名/邮箱；明确许可证（可回复“暂不添加开源许可证，保留所有权利”）；确认 ENV-01/PoC-01 门禁及 PoC 三项规则参数。在此之前不开始 M0。
