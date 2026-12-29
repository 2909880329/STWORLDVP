# 接口契约目录

## M0 已形成的契约

- `m0-health.openapi.json`：由 `tools/export_health_contract.py` 从 FastAPI 应用实际导出；M0 唯一业务端点为 `GET /health`，没有登录、世界、对话、八字或报告端点。
- 共享错误信封基线：`{"error":{"code":"...","message":"...","request_id":"..."}}`。404=`NOT_FOUND`，405=`METHOD_NOT_ALLOWED`，422=`VALIDATION_ERROR`（可带仅位置/提示/类型的 `details`，不回显输入值），未处理异常=500 `INTERNAL_ERROR` 且不暴露堆栈/内部信息。响应头带 `X-Request-ID`（客户端可传 8–64 位 `[A-Za-z0-9_-]`，否则生成 32 位十六进制相关 ID）。

## 尚未授权/未冻结

开发书 §6 的 `POST /player/session`、`GET /world/state`、`POST /world/events`、`POST /bazi/chart`、`GET /bazi/chart/{id}`、`POST /npc/chat`、`GET /npc/profile/{id}` 仍是 M3/M4/M6 的**提案路径**，不得在 M0/M1/M2 提前实现或当成已批准字段契约。各业务字段、认证、幂等、权限、数据最小化须到对应阶段先评审契约，再实现消费者。
