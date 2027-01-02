---
name: metal-rendering-expert-skill
description: Route Metal rendering questions, look up documented Apple symbols offline, and isolate depth attachment lifetime or store-action mistakes in declared render passes. Distinguishes static evidence from SDK compilation and hardware captures.
---

# Metal rendering expert · PR01 离线入口

先确定任务是概念、API、实现、故障、性能、架构、迁移、源码审查还是验收。纯其他后端退出；评估不改工程。没有设备或 SDK 不能根据芯片名称、其他 API 的语义或模拟器结果宣称支持。文本路由见 [权威路由表](rules/routes.md)。

```sh
python3 tools/metal.py route "后处理深度花屏"
python3 tools/metal.py api MTLStorageModeMemoryless
python3 tools/metal.py graph examples/depth-fog.json
python3 tools/metal.py doctor
```

**深度花屏先看哪里？** 找最后写入的 pass、同一逻辑版本的附件和下一个读者，而不是先改 shader。临时深度附件离开 pass 后不存在（R07）；生产者选择 dontCare 后不承诺保留像素（R25）。只改变存储模式不能修好后者。保留跨 pass 的单采样深度应核对可持久化的存储模式、store、用途、格式和依赖；也可重构成不需要跨 pass 读取的算法。两条规则不报错只代表静态前提没有冲突，不能签收成像。未绑定的 Metal 4 依赖、MSAA resolve 和子资源图均不得推断为正确。

**回答顺序**：结论及证据等级 → 生产者/对象/消费者 → 单变量排查与反证 → 修改风险 → 尚未验证的 SDK、设备或画面。输出把“文档里存在”“本地 SDK 编过”和“目标设备跑过”分开。

本阶段只检查有序单队列、单采样的合成输入，不操作用户工程，不运行示例里的脚本。全量任务及硬件门槛见 [阶段边界](acceptance/status.md)。

**复查证据**：`python3 tools/metal.py validate index.json` 或 `report index.json`。索引给出独立取得的 skill_commit、tests_commit、package_sha256 、目标 suite 和回执相对路径；每条回执记录 run_id、suite、status、相同 pin 及按职责命名的产物/摘要。主机回执检查 run-log；硬件画面回执额外检查设备探测、参考、实图、差分和数值误差。校验成功只表明所列记录内部一致，不是设备签名或视觉验收。完整输入示例见独立测试。

**临时深度是否可选**：`python3 tools/metal.py capability examples/device-replay.json` 只回放同一设备、同一描述符的证据。缺数据返回 UNKNOWN。名称、统一内存或新系统版本本身都不能推出 GPU 支持。该项只覆盖单采样 depth32Float，不等于 GPU 设备上执行过。

**布局和带宽**：`python3 tools/metal.py abi examples/msl/abi.json` / `python3 tools/metal.py bandwidth examples/tile/traffic.json`。标准 MSL 值类型的静态布局比较与附件理论流量计算，不是目标 SDK 或硬件测量。规则见 examples/msl/ABI.md 和 patterns/tile.md。

**性能记录**：`python3 tools/metal.py advise profile.json` 只分析输入的 GPU 耗时样本，画质和实验条件不足时停止推断；阈值通过也须独立核对才考虑采纳，不能据此宣称设备提速。见 reports/perf.md。

**帧槽管理**：`python3 tools/metal.py submission examples/frame_ring/trace.json` 离线回放传统单队列的帧拥有者、Encoder 录制、提交、完成与空 Drawable 回收；见 patterns/encoder.md。

**颜色与深度采用不同 storeAction**：`graph` 输入的 pass 可用 `"stores":{"depth":"dontCare"}` 逐个声明 `writes` 中附件的动作；未覆盖的附件使用原有 `store` 简写。两者都未声明则该读边 UNKNOWN，不能根据颜色是否保存推断深度；拼错附件 ID 返回 INVALID。[Apple：storeAction 属于附件](https://developer.apple.com/documentation/metal/mtlrenderpassattachmentdescriptor/storeaction)。回放 G-buffer/fog 与独立控制：`python3 examples/attachment-replay/verify.py`。

**SDL 转 Metal**：[共用顶点属性与立方图拷贝](patterns/sdl-metal.md) 给出两种具体故障的核查顺序及反例；入口如 `route "Metal SDL zero pitch sprite tint"` 或 `route "Metal cube array Y faces mirrored during blit"`。命中仅表示找到了排查步骤。
