# 企业微信通知分工

2026-12-15 按星主要求整理。不改现有 webhook 密钥，不增加定时任务。

| webhook | 时间 | 内容 | 入口 |
|---|---|---|---|
| 知识星球 | 09:00 晨报，其他仅业务事件/待办 | 星球成员（含体验）、评论、发布、排期；不含技能下载或主机体检 | 星球 tools/notify.sh 等，使用 tools/webhook.txt |
| 技能状态 | 09:00 任务开始，检查完成后发 | 测试、安装验收、GitHub 与审批；不附主机详情或 SkillHub 数据 | evolve.sh → evolution/notify.sh |
| 技能状态 | 10:00 | SkillHub 逐技能下载、增量、收藏、评论 | evolution/skillhub_notify.sh |
| 技能状态 | 21:00 | Mac mini 与网络健康；不含星球业务数据 | 星球 tools/daily_report.sh → 审计 evolution/notify.sh |

技能状态统一使用仓库外私有 env 的 WECOM_WEBHOOK。主机日报不再使用 report_webhook.txt 覆盖路由，文件保留但不读取。

8 周下载与运营动作对照表仅保存到 evolution/log/skillhub-attribution-latest.md，不再每日通过 webhook 推送。统计采样保存在 skillhub-notify-stdout.log，兼容旧主日报历史。

测试应拦截发送或使用 dry-run，不刷真实群。接口接受不等于手机实际可见，不能以 errcode=0 单独宣称已送达。

安装冒烟（evals/install_smoke.py）的 release 下载带 4 次重试：2026-12-17 实测本机 DNS 解析到 198.18.x.x 代理段，资产下载偶发 EOF/连接中断，或返回 200 但内容不是 zip。下载先落 .part 再改名，解压失败记为失败项而非崩溃——避免网络噪声被当成产物损坏。

发送前判定（2026-12-17，`evolution/notify.sh` 内置，同样记录在 `evolution/log/notifications.log`）：
1. **归属校验**：标题必须以「技能状态 / Audit Skill Box / [Audit Box]」开头，否则抑制——防止星球或其他内容混进本群。
2. **当日去重**：同一「标题 + 正文」指纹当天只发一次。
3. **事实冲突**：正文含「失败/未发/未通过」但状态文件显示当天无失败且写明「失败: 0」→ 抑制。
4. **体量**：Markdown 上限 4096 字节 → 超限跳过企微、转邮件兜底，并明确写「skipped」而不是伪装发送成功。
