# 孤注一掷 · 对局文字演出系统

> 版本：v1.0（2026-12-03） · 适用范围：所有模式（三档难度 + 无尽模式）
> 代码位置：`scripts/systems/battle_lines.gd`（文案库）/ `scripts/ui/battle_screen.gd`（演出逻辑）

## 一、系统概述

对局文字演出在视觉演出（骰盅、横幅、震屏、伤害数字）之外，为对局补充**文字叙事层**，由三部分构成：

| 形式 | 呈现方式 | 定位 |
|---|---|---|
| **对手台词气泡** | 头像右侧米色像素气泡（带小尾巴），2.6 秒淡出 | 角色感：对手"开口说话" |
| **骰灵旁白**（命运之声） | 屏幕下方黑底金字横幅，淡入→停留 1.6s→淡出 | 仪式感：大事件渲染气氛 |
| **战斗日志富化** | 台词与旁白同步写入右侧日志，带专属配色 | 记录感：完整战报可回溯 |

核心设计原则：
1. **按对手差异化**——每个对手一套独立性格台词，与专属徽记/半身像的设计思路一致
2. **不拖慢节奏**——所有文字均为非阻塞演出，不等待、不锁操作
3. **防刷屏**——节流、概率、一次性触发三重控制

## 二、对手人格（persona）

persona 键决定台词取自哪一套文案池：

| persona | 对手 | 获取方式 | 性格基调 |
|---|---|---|---|
| `stone` | 新手 · 阿布（血量 50） | 普通模式取 `DIFFS[bust]` | 天真热血 |
| `bronze` | 老手 · 薇拉（血量 75） | 同上 | 老练从容 |
| `gold` | 赌王 · 福尔摩沙（血量 100） | 同上 | 狂妄王者 |
| `endless` | 无尽 · 影主 | 无尽模式固定 | 阴森虚空 |

取键逻辑（`_persona()`）：

```gdscript
func _persona() -> String:
    return "endless" if GameState.endless else cfg["bust"]
```

## 三、台词场景与触发时机

### 3.1 对手台词六场景（`BattleLines.LINES`）

| 场景键 | 时机 | 频率控制 |
|---|---|---|
| `open` | 先手判定结束、双方落座后 | 每局 1 次 |
| `hurt_big` | 玩家单次造成伤害 ≥ 10（结算演出后） | 每次满足即触发 |
| `mock` | 玩家本回合**第二次**点击重摇骰子、动画结束后（计数器 `player_rerolls`，每回合重置） | 每回合至多 1 次 |
| `low` | 对手进入残血（见 3.3 判定） | 每局 1 次 |
| `win` | 对手获胜，结算面板出现前 | 每局 1 次 |
| `lose` | 玩家获胜，结算面板出现前 | 每局 1 次 |

### 3.2 骰灵旁白五场景（`BattleLines.NARRATOR`）

| 场景键 | 时机 | 文案占位符 |
|---|---|---|
| `player_big` | 玩家单次伤害 ≥ 10 | `{d}` → 实际伤害值 |
| `ai_big` | 对手单次伤害 ≥ 10 | `{d}` → 实际伤害值 |
| `player_low` | 玩家进入残血/危局 | 无 |
| `win` | 玩家胜利 | 无 |
| `lose` | 玩家失败 | 无 |

旁白统一受 **8 秒节流**（`_narrate_ok()`）保护：8 秒内不重复插播，但台词气泡不受此限制。

### 3.3 残血判定（普通 / 无尽分别处理）

| 模式 | 对手残血（触发 `low` 台词） | 玩家危局（触发 `player_low` 旁白） |
|---|---|---|
| 普通 | HP ≤ max_hp × 25% | HP ≤ max_hp × 25% |
| 无尽 | AI 净损 − 玩家净损 ≥ 15（明显落后） | 玩家净损 ≥ 20 |

判定挂在 `_check_end()` 开头的 `_flavor()` 中，每次组合结算后检查，双方各自**整局只触发一次**（`said_ai_low` / `said_p_low` 标记）。

## 四、技术实现

### 4.1 文件结构

```
scripts/
├── systems/
│   └── battle_lines.gd      # BattleLines 类：LINES 台词池 + NARRATOR 旁白池
│                            # line(persona, cat) / narrator(cat) 静态取词
└── ui/
    └── battle_screen.gd     # 演出逻辑与触发挂点
```

### 4.2 演出函数（battle_screen.gd）

| 函数 | 职责 |
|---|---|
| `_say(text)` | 台词气泡：Panel(StyleBoxFlat 羊皮纸色圆角) + autowrap Label + 左缘菱形尾巴；位置紧贴对手头像右侧、垂直居中（`ai_bust.get_global_rect()` 推导），尾巴从左缘指向头像；出现时同步 `_log("%s：「%s」")`；Tween 淡入 0.15s → 停留 2.6s → 淡出 0.4s 后释放；同气泡存在则先替换 |
| `_narrate(text)` | 旁白条：640×22 黑色半透明 ColorRect + 金色居中文字；同步 `_log("【骰灵】…")`；淡入 0.25s → 停留 1.6s → 淡出 0.4s；同条存在则先替换 |
| `_narrate_ok()` | 8 秒节流闸门（`last_narrate_ms`） |
| `_flavor()` | 残血/危局一次性演出判定 |
| `_persona()` | 当前 persona 键 |

所有演出节点 `mouse_filter = MOUSE_FILTER_IGNORE`，不拦截操作。

### 4.3 触发挂点分布

```
_start_initiative()   末尾        → open 台词
_play_combo_effects() 攻击分支    → 大伤害旁白 + hurt_big 台词
_on_roll()            动画结束后  → mock 嘲讽（40%）
_check_end()          开头        → _flavor() 残血判定
_check_lead()         （无尽）    → 领先易主横幅（原有，未改动）
_show_result()        开头        → win/lose 感言 + 旁白
```

### 4.4 状态变量

```gdscript
var ai_short := "对手"           # 对手简称（取 cfg["name"] "·" 后段）
var bubble_node: Control = null  # 当前气泡（重复触发时替换）
var narrate_node: Control = null # 当前旁白条
var said_ai_low := false         # 对手残血台词一次性标记
var said_p_low := false          # 玩家危局旁白一次性标记
var last_narrate_ms := 0         # 旁白节流时间戳
var player_rerolls := 0          # 本回合玩家重摇计数（第 2 次触发嘲讽）
```

## 五、文案规范

- 台词以 **「」** 包裹写入日志，旁白以 **【骰灵】** 前缀写入，颜色区分：
  - 台词日志 `#b8a888`（羊皮灰金）· 旁白日志 `#c9b070`（暗金）· 旁白条文字 `#f2c14e`（亮金）
- 伤害占位符 `{d}` 统一用 `replace("{d}", str(值))` 注入，旁白文案不直接写具体数字
- 每场景每 persona 至少 2 条台词，随机取用避免重复感
- 语气与对手人设强绑定（阿布口语化、薇拉冷静、福尔摩沙狂傲、影主虚空感）

## 六、如何扩展

**加台词**：在 `battle_lines.gd` 对应 persona 的场景数组里追加字符串即可，无需改代码。

**加新场景**（如"反超""连胜"）：
1. `LINES` 各 persona 下加新键 + 文案
2. 在 `battle_screen.gd` 对应逻辑点调用 `_say(BattleLines.line(_persona(), "新键"))`

**加新对手**：在 `DIFFS` 加条目（含唯一 `bust`），`battle_lines.gd` 加同名 persona 键即可，触发逻辑零改动。

**加新 persona 触发模式**：`_persona()` 单点修改。

## 七、已知边界与验证

- 自动对战测试 `tests/auto_battle.tscn` 已覆盖：普通模式完整打满一局（含残血 low 触发、胜负感言）、无尽模式净损流转，均无报错、不阻断回合
- 气泡/旁白与暂停菜单、规则弹窗互不冲突（弹窗暗层会盖住演出，属预期）
- 连续大伤害受 8 秒节流，但台词气泡不受限——同一回合内多次触发 `hurt_big` 会逐条替换气泡
