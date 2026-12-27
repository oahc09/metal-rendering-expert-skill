#!/usr/bin/env python3
"""Print canonical text fallback or check it has not drifted."""
import json
import sys
from pathlib import Path

root=Path(__file__).resolve().parents[1]/"rules"
rows=json.loads((root/"routes.json").read_text(encoding="utf-8"))
text="# 离线路由 / Offline routes\n\n纯其他 API 后端（没有 Metal 目标）退出。只有 Metal、MTL、MSL、Apple GPU 或明确深度后处理问题进入；按先后顺序匹配。结果均为建议，不授权修改。单独给出 MTL 符号时走 API。\n\n"
text+="\n".join("- **{}** → {}: {}".format(intent,mod," / ".join(words)) for intent,mod,words in rows)
text+="\n\n深度后处理出现异常时：M07 → M05、M06；缺少语境或未命中输出 UNKNOWN，而不是猜测。\n"
if sys.argv[1:]==["--check"]:
    sys.exit(0 if (root/"routes.md").read_text(encoding="utf-8")==text else 1)
sys.stdout.write(text)
