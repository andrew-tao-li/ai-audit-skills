---
name: audit-course-kit
slug: andrew-tao-li-audit-course-kit
displayName: AI审计课程工具包
summary: 一键装齐五个离线审计技能（费用报销审计、采购舞弊红旗筛查、授权内调查材料整理、中国工商关联排查、审计取数 SQL 生成器）。
description: "课程学员的一键安装包：把五个离线审计技能一次装齐。完全离线、不上传数据、不调用大模型。"
version: 1.0.0
license: MIT-0
homepage: https://github.com/andrew-tao-li/ai-audit-skills
tags: [审计, 费用审计, 反舞弊, 工具上手]
---

# AI审计课程工具包

这个包本身没有分析功能，它只做一件事：**把课程要用的五个离线审计技能一次装齐**。

## 装哪些

| Skill | 干什么 |
|---|---|
| 费用报销审计 | 扫费用/报销/发票/差旅台账：重复报销、超制度上限、拆分报销、自审自批、发票跨人复用 |
| 采购舞弊红旗筛查 | 供应商关系、价格离群、拆单、流程倒置、投标文本雷同 |
| 授权内调查材料整理 | 把举报、邮件、消息、日志整理成证据清单与时间线 |
| 中国工商关联排查 | 两个主体之间有没有公开工商关联，输出「关联 / 不关联 / 待核查」 |
| 审计取数 SQL 生成器 | 把审计需求翻译成能在业务系统执行的 SQL |

## 怎么装

```bash
bash scripts/install_all.sh
```

脚本会用官方 CLI 依次装这五个：

```
skillhub install andrew-tao-li-expense-audit
skillhub install andrew-tao-li-procurement-fraud
skillhub install andrew-tao-li-investigation-assistant
skillhub install andrew-tao-li-cn-entity-relation
skillhub install andrew-tao-li-audit-sql-builder
```

装完在你的 Agent 里说人话就行，例如「用费用报销审计扫一下这份台账」。

## 装完建议先跑一次示例（顺手带上来源码）

```bash
export AUDIT_SOURCE_TAG=<课程期号>     # 例：W46；不知道就填 0
```

来源码会写进 `run_manifest.json`，并出现在报告末尾。它**不联网、不外传**，只是让作者知道这一份是第几期课程装的，方便他把课程效果和安装量对上。

## 三个前提

- **完全离线、不上传数据**：核心分析脚本零网络请求（唯一的联网动作是可选的版本检查，只读一个公开的版本号文件，可关）
- **不调用大模型、不写业务系统**：分析是确定性计算，怎么判断交给你的 Agent
- **事实、推断、假设分开**：异常只用来定「先复核哪一条」，不做舞弊认定

## 问题与建议

微信公众号「美会侠」（回复「费用审计」）· 邮箱 andrew.tao.li@foxmail.com
