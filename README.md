# Before It Existed — 频道知识库与全自动制作工坊

> **YouTube 频道**：`Before It Existed`（*The Hidden Evolution of Everyday Things*）
> **核心定位**：复古杂志水粉（Mid-century Editorial Gouache / TED-Ed）画风 + 「痛点 → 发明 → 新痛点 → 下一代」严密因果进化史。
> **制作效率**：已打通 **ElevenLabs MCP + Google Flow 零上传（23 张 2K 图 `0 点数` + 10 段 Veo 视频）+ Python/FFmpeg/Swift** 45–50 分钟无人值守全自动产线！

---

## 🤖 更换 AI 工具时的「一键交接指令」

如果以后换了新对话或新的 AI 助手（Claude Code / Cursor / Antigravity / Gemini CLI 等），**直接把下面对应的一段话发给它，它立刻就能按同一标准无缝接着做**：

* **做下一期英文版（YouTube 美区）**：
```text
请先完整阅读 /Users/hectorhe/万物进化/docs/03-AI全自动制作流水线操作手册.md 和 /Users/hectorhe/万物进化/docs/01-频道策划与选题库.md，然后按手册标准流程开始制作下一期视频（先核实史实、确认 ElevenLabs 额度，再全自动推进）。
```

* **做下一期中文版（B 站 / 抖音 / 微信视频号 / 小红书）**：
```text
请先完整阅读 /Users/hectorhe/万物进化/docs/04-中文版全自动制作与多平台发布手册.md，然后严格按手册规范（云舟 3.0 配音 + 1–2 张中国古代平行线补充图 + B站横屏/抖音视频号纯净版三段式竖屏完整版/小红书9图 + 3:4竖封面与16:9横封面）开始制作 EP0X 中文版。
```

---

## 📁 仓库目录结构

### 核心规范文档
- **[docs/03-AI全自动制作流水线操作手册.md](docs/03-AI全自动制作流水线操作手册.md)** ⭐ **（英文版必读！）** 端到端零人工介入操作手册、工具参数、防坑规则与 YouTube 发布清单
- **[docs/04-中文版全自动制作与多平台发布手册.md](docs/04-中文版全自动制作与多平台发布手册.md)** ⭐ **（中文版必读！）** 火山引擎云舟 3.0 配音、中国平行线补图、纯净三段式竖屏完整版与 3:4/16:9 双封面标准规范
- **[docs/01-频道策划与选题库.md](docs/01-频道策划与选题库.md)** — 频道定位、YouTube AI 合规底线、选题库与因果链备忘
- **[docs/02-单人中英双版标准化SOP.md](docs/02-单人中英双版标准化SOP.md)** — 早期 7 阶段制作 SOP 备忘

### 已制作剧集归档（英文长视频 + 中文全平台三件套 + 双封面 + SRT）
- **EP01《闹钟进化史》**（✅ 英文版已上线｜✅ 中文版全平台已完工）
  - 英文：[脚本与发布物料](docs/episodes/EP01-闹钟进化史/01-脚本与发布物料.md) · [分镜与质检](docs/episodes/EP01-闹钟进化史/02-24镜分镜表与剪辑修正备忘.md) · [build_ep01.py](001-闹钟-英文/build_ep01.py) · [EN SRT](001-闹钟-英文/成片输出/EP01_AlarmClock_EN.srt)
  - 中文：[中文升级脚本与发布包](docs/episodes/EP01-闹钟进化史/03-中文版升级脚本与全平台发布包.md) · [build_ep01_zh.py](中文版/001-闹钟-中文/build_ep01_zh.py) · [build_ep01_zh_long_framed.py](中文版/001-闹钟-中文/build_ep01_zh_long_framed.py) · [make_ep01_zh_covers.swift](中文版/001-闹钟-中文/make_ep01_zh_covers.swift) · [ZH SRT](中文版/001-闹钟-中文/成片输出/EP01_AlarmClock_ZH.srt)
- **EP02《制冷与冰箱进化史》**（✅ 英文版已上线｜✅ 中文版全平台已完工）
  - 英文：[脚本与发布物料](docs/episodes/EP02-制冷与冰箱进化史/01-脚本与发布物料.md) · [分镜与质检](docs/episodes/EP02-制冷与冰箱进化史/02-24镜分镜表与剪辑修正备忘.md) · [build_ep02.py](002-冰箱-英文/build_ep02.py) · [EN SRT](002-冰箱-英文/成片输出/EP02_BeforeRefrigerators_EN.srt)
  - 中文：[中文升级脚本与发布包](docs/episodes/EP02-制冷与冰箱进化史/03-中文版升级脚本与全平台发布包.md) · [build_ep02_zh.py](中文版/002-冰箱-中文/build_ep02_zh.py) · [build_ep02_zh_long_framed.py](中文版/002-冰箱-中文/build_ep02_zh_long_framed.py) · [make_ep02_zh_covers.swift](中文版/002-冰箱-中文/make_ep02_zh_covers.swift) · [ZH SRT](中文版/002-冰箱-中文/成片输出/EP02_BeforeRefrigerators_ZH.srt)
- **EP03《镜子进化史》**（✅ 英文版已完工待排期｜中文版待补配音）
  - [脚本与发布物料](docs/episodes/EP03-镜子进化史/01-脚本与发布物料.md) · [分镜与动态清单](docs/episodes/EP03-镜子进化史/02-22镜分镜表与动态视频清单.md) · [build_ep03.py](003-镜子-英文/build_ep03.py) · [SRT](003-镜子-英文/成片输出/EP03_BeforeMirrors_EN.srt)
- **EP04《锁与钥匙进化史》**（✅ 英文版已完工待排期｜中文版待补配音）
  - [脚本与发布物料](docs/episodes/EP04-锁与钥匙进化史/01-脚本与发布物料.md) · [分镜与动态清单](docs/episodes/EP04-锁与钥匙进化史/02-22镜分镜表与动态视频清单.md) · [build_ep04.py](004-锁与钥匙-英文/build_ep04.py) · [SRT](004-锁与钥匙-英文/成片输出/EP04_BeforeKeys_EN.srt)
- **EP05《人类居住与摩天大楼进化史》**（✅ 英文版已完工待排期｜中文版待补配音）
  - [脚本与发布物料](docs/episodes/EP05-摩天大楼与人类居住进化史/01-脚本与发布物料.md) · [分镜与动态清单](docs/episodes/EP05-摩天大楼与人类居住进化史/02-22镜分镜表与动态视频清单.md) · [build_ep05.py](005-摩天大楼-英文/build_ep05.py) · [SRT](005-摩天大楼-英文/成片输出/EP05_Skyscrapers_EN.srt)
- **EP06《眼镜进化史》**（✅ 英文版已完工待排期｜中文版待补配音）
  - [脚本与发布物料](docs/episodes/EP06-眼镜进化史/01-脚本与发布物料.md) · [分镜与动态清单](docs/episodes/EP06-眼镜进化史/02-22镜分镜表与动态视频清单.md) · [build_ep06.py](006-眼镜-英文/build_ep06.py) · [SRT](006-眼镜-英文/成片输出/EP06_BeforeGlasses_EN.srt)
- **EP07《航海导航进化史》**（✅ 英文版已完工待排期｜中文版待补配音）
  - [脚本与发布物料](docs/episodes/EP07-航海导航进化史/01-脚本与发布物料.md) · [分镜与动态清单](docs/episodes/EP07-航海导航进化史/02-22镜分镜表与动态视频清单.md) · [build_ep07.py](007-航海导航-英文/build_ep07.py) · [SRT](007-航海导航-英文/成片输出/EP07_BeforeGPS_EN.srt)
- **EP08《厕纸与古人卫生进化史》**（📝 下一期已排入选题库并已在 EP07 片尾预告）

> ℹ️ 为保持仓库轻量，所有大体积音视频与图片素材（`.mp4` / `.mp3` / `.jpg`）均已通过 `.gitignore` 保留在本地硬盘，仅同步文档、自动化剪辑脚本与 `.srt` 字幕。
