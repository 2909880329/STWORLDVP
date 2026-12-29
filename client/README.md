# 客户端目录（当前为占位，尚无游戏代码）

本目录只说明批准后的客户端边界。**阶段 0 未创建 UE 工程、C++ 类、蓝图、地图或资产。**

按《MVP 开发实施计划 v0.1》第 4 节门禁，先确认计划与决策，再通过 ENV-01、PoC-01，之后才在 M0/M1 创建：

```text
client/Unreal/TaoistWorld/
  TaoistWorld.uproject
  Config/
  Content/             # 灰盒/经审核占位资产；记录来源和许可证
  Source/              # 一个主要 Game 模块，按职责组织
```

客户端不得自行计算八字、保存 LLM 密钥或依赖未审核古籍；具体模块职责见主计划 §3.4。
