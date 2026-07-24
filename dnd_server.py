from fastmcp import FastMCP
import random
import re

mcp = FastMCP("DND Dice Roller")

# 匹配单个项：可选符号 + 骰子(XdY) 或 纯常数
_TERM_RE = re.compile(r'^([+-]?)(\d*)d(\d+)$|^([+-]?\d+)$')


def _validate_expression(expression: str) -> None:
    """校验表达式字符合法性，仅允许数字、d/D、+、-、空格。"""
    if not expression or not expression.strip():
        raise ValueError("骰子表达式不能为空")
    if not re.fullmatch(r'[\d dD+\-]+', expression.strip()):
        raise ValueError(
            f"非法表达式 '{expression}'：仅允许数字、d、+、- 和空格"
        )


def _parse_and_roll(expression: str) -> int:
    """内部解析引擎：解析并计算骰子表达式。

    支持格式：
        - 骰子项: [N]dM  (N可省略，默认为1)
        - 常数项: 纯整数
        - 运算符: + 和 -
    示例: '1d20', '2d6+3', '3d8+2d6', '1d20-2', 'd20+5'
    """
    _validate_expression(expression)

    # 去除空格，拆分为带符号的项
    expr = expression.replace(' ', '')
    # 使用正则拆分：在 + 或 - 前切分（保留符号）
    terms = re.findall(r'[+-]?[^+-]+', expr)

    if not terms:
        raise ValueError(f"无法解析表达式 '{expression}'")

    total = 0
    for term in terms:
        m = _TERM_RE.match(term)
        if not m:
            raise ValueError(f"无法解析项 '{term}'（来自表达式 '{expression}'）")

        if m.group(4) is not None:
            # 纯常数项，如 '+3' 或 '-2'
            total += int(m.group(4))
        else:
            # 骰子项: sign + count + sides
            sign = -1 if m.group(1) == '-' else 1
            count_str = m.group(2)
            count = int(count_str) if count_str else 1
            sides = int(m.group(3))

            if count < 1:
                raise ValueError(f"骰子数量必须 >= 1，收到 '{term}'")
            if sides < 1:
                raise ValueError(f"骰子面数必须 >= 1，收到 '{term}'")

            roll_sum = sum(random.randint(1, sides) for _ in range(count))
            total += sign * roll_sum

    return total


def _double_dice(expression: str) -> str:
    """将表达式中所有骰子数量翻倍（暴击规则），常数不变。

    例: '2d6+3' -> '4d6+3', 'd8+1d6' -> '2d8+2d6'
    """
    def _replace(m: re.Match) -> str:
        sign = m.group(1)
        count_str = m.group(2)
        count = int(count_str) if count_str else 1
        sides = m.group(3)
        return f"{sign}{count * 2}d{sides}"

    return re.sub(r'([+-]?)(\d*)d(\d+)', _replace, expression)


@mcp.tool()
def roll(expression: str) -> int:
    """掷骰子，返回总和。支持标准D&D骰子表达式。

    支持格式:
        - 单骰: '1d20', 'd20'
        - 多骰: '2d6', '3d8'
        - 带加值: '2d6+3', '1d20+5'
        - 带减值: '1d20-2'
        - 复合: '3d8+2d6+1', '2d6+1d4-1'

    Args:
        expression: 骰子表达式，如 '1d20' '2d6+3' '3d8+2d6' '1d20-2'

    Returns:
        骰子点数总和（纯整数）
    """
    return _parse_and_roll(expression)


@mcp.tool()
def roll_d20() -> int:
    """掷一个 d20，返回 1-20 的随机值。"""
    return random.randint(1, 20)


@mcp.tool()
def roll_with_advantage() -> int:
    """优势检定：掷2个d20取高，返回最终结果。"""
    return max(random.randint(1, 20), random.randint(1, 20))


@mcp.tool()
def roll_with_disadvantage() -> int:
    """劣势检定：掷2个d20取低，返回最终结果。"""
    return min(random.randint(1, 20), random.randint(1, 20))


@mcp.tool()
def roll_damage(dice: str, critical: bool = False) -> int:
    """掷伤害骰，返回纯伤害数值。

    Args:
        dice: 伤害骰表达式，如 '2d6' '1d8+3' '2d6+1d4+2'
        critical: 是否暴击。为 True 时所有骰子数量翻倍（D&D 5e规则），常数加值不变。

    Returns:
        伤害总值（纯整数）
    """
    if critical:
        dice = _double_dice(dice)
    return _parse_and_roll(dice)


if __name__ == "__main__":
    mcp.run()
