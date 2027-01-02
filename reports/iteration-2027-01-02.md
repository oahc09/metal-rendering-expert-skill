# Metal 迭代实测 · 2027-01-02

原版：ede46b6f。宿主：Linux，无 xcrun。问题是离线技能会不会给出正确工程判断，不是测 GPU 帧率。测试通过外部进程调用 SKILL.md 的公开入口，不导入实现。

| 相同输入，同一组预期 | 原版 | 本次 |
|---|---|---|
| G-buffer 丢弃 depth、保存 albedo；雾效读取两者 | PASS（漏报） | FAIL，R25，仅 depth |
| 部分附件未声明动作 | UNKNOWN，但不指出哪个附件 | UNKNOWN，指向 gbuffer/albedo |
| 覆写不存在的附件 deph | PASS（误收） | INVALID |
| SDL 常量 tint、环境探针 Y 面 blit 两个真实故障描述 | 两者 UNKNOWN | 分别定位到对应排查步骤 |
| 六个控制：仅颜色、全部保存、旧简写、最后写入者、MSAA、其他后端 | 6/6 | 6/6 |
| 综合（按输出与预期相符计） | **6/11** | **11/11** |

复跑：`python3 examples/attachment-replay/verify.py`；同一脚本最后可传旧版 `tools/metal.py` 做对比。独立仓 [cc8aecbb](https://github.com/oahc09/metal-rendering-expert-skill-tests/tree/cc8aecbb9534444629d9952ec2051f31ed37c3c6) 的 `run.py --suite host --skill <本仓路径>`：119 CLI、41 ABI/流量、18 时序、8 提交，共 186 项通过。未编译 MSL，未跑 Apple 真机，未评估独立 agent 的盲测表现；仅证明这些输入和主机回归，没有视觉或性能结论。

本次近两周检索窗口为北京时间 2026-12-20 至 2027-01-02 检索时。GitHub 逐条复核 [SDL Y 面 MSL 差异](https://github.com/libsdl-org/SDL/commit/9a5a7c2a4cdac03d7ff95a8e26af2d997b66073e)（12-25 北京）和 [SDL 顶点输入 Metal 后端差异](https://github.com/libsdl-org/SDL/commit/a388d982237d24883dcb4b0dc525ada270005130)（12-27 北京），提炼进[可直接调用的案例](../patterns/sdl-metal.md)。同期检索 X 上 SDL/Metal、MetalFX、MoltenVK、metal-cpp 技术作者帖子；未找到同时可核对原作者、日期和技术内容的帖子，**暂未核实**，不作为新事实。Apple storeAction 文档是附件语义依据，不是此窗口发布的新功能。
