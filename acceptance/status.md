# PR01 · 可复验的范围，不是 v1.0 发布

- 主机：Linux x86_64，未找到 xcrun。Apple SDK、MSL 编译器、macOS/iOS 设备、Metal 4 运行时和物理 GPU 核验均 BLOCKED，没有模拟替代。
- 来源：registry/sources.json 固定 14 个研究对象与 2 个工程参考的 commit/blob；S11 与任务书指纹不同，已在新提交复核 enableDepthClip（424 行）和 isPrivate（530 行），仅确认定位，不当作完整项目审查。指纹核对不是完成源码研究。
- CLI: route (M00), api (M01 文档索引), graph (R07/R25 离线链), doctor (M23 环境探测)。API 只有已核实的文档条目；不输出 SDK 验证、绑定兼容或当前设备支持的猜测。
- 冻结的主线示例：E05 深度跨 pass；关联 C011、R07/R25。独立回归见配套测试仓。路由公共回放不是 200 题私有独立盲测。
- 未完成：完整 120 个 API / 30 个错误项分层检查；其余模块、运行时实验、证据聚合、真机参考图及 Apple 家族设备矩阵。当前不得打 v1.0 标签。
