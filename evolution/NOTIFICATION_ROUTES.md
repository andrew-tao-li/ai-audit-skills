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
