# DnD Dice Roller MCP Server

一个基于 [FastMCP](https://github.com/jlowin/fastmcp) 框架的掷骰子 MCP（Model Context Protocol）服务器，专为桌面角色扮演游戏（如 **龙与地下城 D&D** 和 **克苏鲁的呼唤 CoC**）设计。

通过标准 MCP 协议，AI 助手可以直接调用掷骰工具，完成检定、伤害计算等游戏操作。

---

## 功能特性

- **标准 D&D 骰子表达式解析** — 支持 `XdY`、加减运算、复合表达式
- **高级保留语法** — 支持 `4d6kh3`（保留最高）、`2d20kl1`（保留最低）
- **d20 检定** — 普通掷骰、优势掷骰（Advantage）、劣势掷骰（Disadvantage）
- **伤害骰计算** — 支持暴击（Critical Hit）自动翻倍骰子数量
- **掷骰详情** — 可返回每颗骰子的点数明细，便于展示过程
- **输入校验** — 自动检测非法表达式并返回清晰错误提示
- **安全上限** — 单次最多 100 颗骰子、最大 1000 面，防止资源滥用
- **纯整数返回** — 所有工具函数返回 `int` 类型，便于 AI 直接处理

---

## 安装

### 环境要求

- Python 3.10+
- [FastMCP](https://github.com/jlowin/fastmcp) 框架

### 安装依赖

```bash
pip install fastmcp
```

### 获取代码

```bash
git clone https://github.com/JamesHa0/DnD-dice-roller-MCP.git
cd DnD-dice-roller-MCP
```

---

## 使用方法

### 直接运行

```bash
python dnd_server.py
```

服务器默认以 **stdio** 模式启动，等待 MCP 客户端连接。

### MCP 客户端配置

在你的 MCP 客户端（如 Claude Desktop、SillyTavern 等）配置文件中添加：

```json
{
  "mcpServers": {
    "dnd-dice-roller": {
      "command": "python",
      "args": ["path/to/dnd_server.py"]
    }
  }
}
```

将 `path/to/dnd_server.py` 替换为实际文件路径。

---

## 工具函数说明

### `roll(expression: str) -> int`

通用掷骰工具，解析并计算标准 D&D 骰子表达式（含高级保留语法）。

| 参数 | 类型 | 说明 |
|------|------|------|
| `expression` | `str` | 骰子表达式，如 `'2d6+3'`、`'4d6kh3'` |

**返回**：骰子点数总和（纯整数）

---

### `roll_detail(expression: str) -> str`

掷骰并返回详细过程，包含每颗骰子的点数明细和最终总和。适用于需要向玩家展示掷骰过程的场景。

| 参数 | 类型 | 说明 |
|------|------|------|
| `expression` | `str` | 骰子表达式，如 `'2d6+3'`、`'4d6kh3'` |

**返回**：格式化的掷骰结果字符串

**示例输出**：`2d6+3: 2d6=[4, 6]→10 + 3 = 13`

---

### `roll_d20() -> int`

掷一个 d20，返回 1-20 的随机值。适用于攻击检定、技能检定、豁免检定等。

**返回**：1-20 的随机整数

---

### `roll_with_advantage() -> int`

优势检定：掷 2 个 d20，取较高值。适用于 D&D 5e 中的优势（Advantage）机制。

**返回**：两个 d20 中的较大值

---

### `roll_with_disadvantage() -> int`

劣势检定：掷 2 个 d20，取较低值。适用于 D&D 5e 中的劣势（Disadvantage）机制。

**返回**：两个 d20 中的较小值

---

### `roll_damage(dice: str, critical: bool = False) -> int`

伤害骰计算工具，支持暴击规则。

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `dice` | `str` | — | 伤害骰表达式，如 `'2d6+3'` |
| `critical` | `bool` | `False` | 是否暴击（骰子数量翻倍，常数加值不变） |

**返回**：伤害总值（纯整数）

**暴击示例**：`roll_damage('2d6+3', critical=True)` → 实际掷 `4d6+3`

---

## 骰子表达式格式

| 表达式 | 含义 | 示例结果范围 |
|--------|------|--------------|
| `1d20` | 掷 1 个 20 面骰 | 1 - 20 |
| `d20` | 同上（省略数量 1） | 1 - 20 |
| `2d6` | 掷 2 个 6 面骰 | 2 - 12 |
| `2d6+3` | 掷 2d6 再加 3 | 5 - 15 |
| `1d20-2` | 掷 1d20 再减 2 | -1 - 18 |
| `3d8+2d6` | 掷 3d8 加 2d6 | 5 - 36 |
| `2d6+1d4-1` | 复合表达式 | 2 - 15 |
| `4d6kh3` | 掷 4d6 保留最高 3 颗（属性生成） | 3 - 18 |
| `2d20kl1` | 掷 2d20 保留最低 1 颗 | 1 - 20 |

### 表达式规则

- **骰子项**：`[N]dM` — N 为骰子数量（可省略，默认为 1），M 为面数
- **保留语法**：`NdMkhK` / `NdMklK` — 保留最高/最低 K 颗骰子
- **常数项**：纯整数，如 `+3`、`-1`
- **运算符**：`+`（加）和 `-`（减）
- **大小写**：`d`/`D`、`kh`/`KH`、`kl`/`KL` 均可识别
- **安全限制**：单次最多 100 颗骰子，最大 1000 面

---

## 技术架构

### FastMCP 框架

本项目使用 [FastMCP](https://github.com/jlowin/fastmcp) 框架构建 MCP 服务器：

```python
from fastmcp import FastMCP

mcp = FastMCP("DND Dice Roller")

@mcp.tool()
def roll(expression: str) -> int:
    ...
```

通过 `@mcp.tool()` 装饰器注册工具函数，FastMCP 自动处理：
- MCP 协议通信（stdio 传输）
- 参数类型校验与序列化
- 错误处理与响应格式化

### 内部解析引擎

核心解析逻辑位于 `_parse_and_roll()` 函数：

1. **输入校验**（`_validate_expression`）— 检查字符合法性
2. **Token 拆分** — 使用正则 `re.findall(r'[+-]?[^+-]+', expr)` 按符号切分
3. **逐项解析** — 匹配骰子项（`XdY`）或常数项，分别计算
4. **暴击翻倍**（`_double_dice`）— 将骰子数量 ×2，常数保持不变

---

## 项目结构

```
DnD-dice-roller-MCP/
├── dnd_server.py      # MCP 服务器主文件（所有工具函数）
├── README.md          # 项目文档
├── requirements.txt   # Python 依赖
├── LICENSE            # MIT 许可证
└── .gitignore         # Git 忽略规则
```

---

## 交互示例

以下是 AI 助手（扮演 DM）调用本 MCP 服务器的典型跑团对话场景：

**玩家**：我想推开这扇石门

**AI 调用**：`roll_d20()` → 返回 `17`（加上力量调整值 +3 = 20，DC 15，成功）

**AI 回复**：你双手抵住石门用力一推（力量检定 20），沉重的石门缓缓开启，露出一条幽暗的走廊。

---

**玩家**：我拔出长剑砍向那只地精！

**AI 调用**：`roll_d20()` → 返回 `19`（攻击命中）；`roll_damage("1d8+3")` → 返回 `9`

**AI 回复**：你的长剑划出一道弧光，精准地劈中地精的肩膀，造成 9 点挥砍伤害！它惨叫着倒退两步。

---

**玩家**：我向那只地精施放火焰箭！

**AI 调用**：`roll_d20()` → 返回 `20`（自然 20，暴击！）；`roll_damage("2d6+3", critical=True)` → 返回 `14`（骰子翻倍为 4d6+3）

**AI 回复**：暴击！你的火焰箭正中地精胸口，爆裂的烈焰造成 14 点伤害，它被炸飞出去，重重摔在地上不再动弹。

---

**玩家**：帮我掷一下新角色的属性

**AI 调用**：`roll_detail("4d6kh3")` → 返回 `4d6kh3: 4d6kh3=[2, 5, 6, 4]→15 = 15`

**AI 回复**：力量属性掷骰结果：[2, 5, 6, 4]，去掉最低的 2，保留 6+5+4 = 15。不错的开局！

---

## License

[MIT](https://opensource.org/licenses/MIT)
