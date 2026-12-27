# 离线路由 / Offline routes

纯其他 API 后端（没有 Metal 目标）退出。只有 Metal、MTL、MSL、Apple GPU 或明确深度后处理问题进入；按先后顺序匹配。结果均为建议，不授权修改。单独给出 MTL 符号时走 API。

- **migration** → M22: 迁移 / 移植 / 迁到 / port to / migrate / migration / translate from
- **acceptance** → M23: 验收 / 签收 / 回执 / acceptance / evidence / verify / release gate
- **source-review** → M01: 源码 / 源代码 / 审查 / source review / code review / audit source / inspect source
- **diagnosis** → M07: 花屏 / 闪烁 / 黑屏 / 丢帧异常 / 异常 / 崩溃 / flicker / black screen / corrupt / missing depth / diagnose / artifact
- **performance** → M15: 带宽 / 耗时 / 卡顿 / 优化 / 帧率 / performance / bandwidth / overdraw / latency / profile
- **architecture** → M13: 架构 / 设计选型 / 管线设计 / 组织图 / architecture / design a graph / render graph design / tradeoff
- **implementation** → M04: 实现 / 如何写 / 编写 / 加一个 / implement / build a / write a / add a
- **api** → M01: api / 符号 / 签名 / 可用性 / 接口 / signature / availability / declaration / symbol
- **concept** → M02: 概念 / 解释 / 原理 / 为什么 / 是什么 / 区别 / explain / what is / why / difference / meaning

深度后处理出现异常时：M07 → M05、M06；缺少语境或未命中输出 UNKNOWN，而不是猜测。
