# 数据字典目录（M0 仅建立治理入口）

M0 **不创建数据库、迁移脚本或最终表结构**。开发书表 3 的八个逻辑对象（`PlayerProfile`、`WorldState`、`NPCProfile`、`Conversation`、`BaziInput`、`BaziChart`、`BaziReport`、`AuditLog`）仍是数据设计基线；字段、类型、索引、外键、保留/删除策略、所有权约束需按计划在 M6 前经过数据字典评审并通过 Alembic 迁移落地。

- 目前只有内存配置 `Settings`（M0 API 环境/本地地址/端口/日志级别/文档开关）与无状态 `GET /health`，没有用户数据表或持久化行为。
- PoC 的 `BaziResult` 是领域返回值，不等同于最终 `BaziChart` 表；M4/M6 若持久化必须另行冻结结构、版本/哈希/引用字段。
- 禁止在早期阶段加入真实出生资料、密钥、Token 原文、无必要历史/位置数据；M3/M4 的临时内存/Mock 存储不能宣称为 M6 持久化验收。
