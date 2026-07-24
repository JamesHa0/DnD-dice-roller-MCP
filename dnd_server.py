from fastmcp import FastMCP
import random
import re

mcp = FastMCP("DND Dice Roller")

# 安全上限
MAX_DICE_COUNT = 100   # 单次最多掷骰数量
MAX_DICE_SIDES = 1000  # 最大骰子面数

# 匹配单个项：可选符号 + 骰子(XdY[kh/kl K]) 或 纯常数
_TERM_RE = re.compile(
    r'^([+-]?)(\d*)d(\d+)(?:(kh|kl)(\d+))?$'  # 骰子项: 2d6kh1, 4d6kl3, 1d20
    r'|^([+-]?\d+)$'                            # 常数项: +3, -1
)


def _validate_expression(expression: str) -> None:
    """校验表达式字符合法性，仅允许数字、d/D、+、-、空格、k、h、l。"""
    if not expression or not expression.strip():
        raise ValueError("骰子表达式不能为空")
    if not re.fullmatch(r'[\d dD+\-kKlLhH]+', expression.strip()):
        raise ValueError(
            f"非法表达式 '{expression}'：仅允许数字、d、+、-、kh、kl 和空格"
        )


def _roll_dice_group(count: int, sides: int, keep_mode: str | None, keep_n: int | None) -> tuple[int, list[int]]:
    """掷一组骰子，返回 (有效总和, 所有骰子结果列表)。

    Args:
        count: 骰子数量
        sides: 面数
        keep_mode: 'kh'(保留最高) / 'kl'(保留最低) / None(全部保留)
        keep_n: 保留数量
    """
    if count < 1:
        raise ValueError(f"骰子数量必须 >= 1，收到 {count}")
    if sides < 1:
        raise ValueError(f"骰子面数必须 >= 1，收到 {sides}")
    if count > MAX_DICE_COUNT:
        raise ValueError(f"骰子数量超出上限（最多 {MAX_DICE_COUNT} 颗），收到 {count}")
    if sides > MAX_DICE_SIDES:
        raise ValueError(f"骰子面数超出上限（最大 {MAX_DICE_SIDES} 面），收到 {sides}")

    rolls = [random.randint(1, sides) for _ in range(count)]

    if keep_mode and keep_n is not None:
        if keep_n < 1 or keep_n > count:
            raise ValueError(f"保留数量必须在 1-{count} 之间，收到 {keep_n}")
        sorted_rolls = sorted(rolls, reverse=(keep_mode == 'kh'))
        kept = sorted_rolls[:keep_n]
        return sum(kept), rolls
    else:
        return sum(rolls), rolls


def _parse_and_roll_detail(expression: str) -> tuple[int, list[str]]:
    """内部解析引擎：解析并计算骰子表达式，返回 (总和, 各项明细列表)。

    支持格式：
        - 骰子项: [N]dM  (N可省略，默认为1)
        - 保留语法: NdMkh K / NdMkl K (保留最高/最低K颗)
        - 常数项: 纯整数
        - 运算符: + 和 -
    示例: '1d20', '2d6+3', '4d6kh3', '2d20kl1', '1d20-2'
    """
    _validate_expression(expression)

    # 去除空格，统一小写
    expr = expression.replace(' ', '').lower()
    # 使用正则拆分：在 + 或 - 前切分（保留符号）
    terms = re.findall(r'[+-]?[^+-]+', expr)

    if not terms:
        raise ValueError(f"无法解析表达式 '{expression}'")

    total = 0
    details = []

    for term in terms:
        m = _TERM_RE.match(term)
        if not m:
            raise ValueError(f"无法解析项 '{term}'（来自表达式 '{expression}'）")

        if m.group(6) is not None:
            # 纯常数项，如 '+3' 或 '-2'
            val = int(m.group(6))
            total += val
            details.append(f"{val}")
        else:
            # 骰子项: sign + count + sides + keep_mode + keep_n
            sign = -1 if m.group(1) == '-' else 1
            count_str = m.group(2)
            count = int(count_str) if count_str else 1
            sides = int(m.group(3))
            keep_mode = m.group(4)  # 'kh' or 'kl' or None
            keep_n = int(m.group(5)) if m.group(5) else None

            roll_sum, rolls = _roll_dice_group(count, sides, keep_mode, keep_n)
            signed_sum = sign * roll_sum
            total += signed_sum

            # 构建明细描述
            sign_str = '-' if sign == -1 else ''
            if keep_mode and keep_n:
                details.append(f"{sign_str}{count}d{sides}{keep_mode}{keep_n}={rolls}→{roll_sum}")
            else:
                if count == 1:
                    details.append(f"{sign_str}{rolls[0]}")
                else:
                    details.append(f"{sign_str}{count}d{sides}={rolls}→{roll_sum}")

    return total, details


def _parse_and_roll(expression: str) -> int:
    """解析并计算骰子表达式，仅返回总和。"""
    total, _ = _parse_and_roll_detail(expression)
    return total


def _double_dice(expression: str) -> str:
    """将表达式中所有骰子数量翻倍（暴击规则），常数不变。

    例: '2d6+3' -> '4d6+3', 'd8+1d6' -> '2d8+2d6'
    注意：含 kh/kl 的项也会翻倍骰子数量，保留数不变。
    """
    def _replace(m: re.Match) -> str:
        sign = m.group(1)
        count_str = m.group(2)
        count = int(count_str) if count_str else 1
        sides = m.group(3)
        keep_part = m.group(4) if m.group(4) else ''  # 'kh3' or 'kl1' or ''
        return f"{sign}{count * 2}d{sides}{keep_part}"

    return re.sub(r'([+-]?)(\d*)d(\d+)((?:kh|kl)\d+)?', _replace, expression.lower())


@mcp.tool()
def roll(expression: str) -> int:
    """掷骰子，返回总和。支持标准D&D骰子表达式及高级语法。

    支持格式:
        - 单骰: '1d20', 'd20'
        - 多骰: '2d6', '3d8'
        - 带加值: '2d6+3', '1d20+5'
        - 带减值: '1d20-2'
        - 复合: '3d8+2d6+1', '2d6+1d4-1'
        - 保留最高: '4d6kh3' (掷4d6保留最高3颗，用于属性生成)
        - 保留最低: '2d20kl1' (掷2d20保留最低1颗)

    Args:
        expression: 骰子表达式，如 '1d20' '2d6+3' '4d6kh3' '2d20kl1'

    Returns:
        骰子点数总和（纯整数）
    """
    return _parse_and_roll(expression)


@mcp.tool()
def roll_detail(expression: str) -> str:
    """掷骰子并返回详细过程，包含每颗骰子的点数明细和最终总和。

    适用于需要向玩家展示掷骰过程的场景。

    Args:
        expression: 骰子表达式，如 '2d6+3' '4d6kh3' '1d20+5'

    Returns:
        格式化的掷骰结果字符串，如 '2d6+3: [4, 6]+3 = 13'
    """
    total, details = _parse_and_roll_detail(expression)
    detail_str = " + ".join(details) if details else "0"
    return f"{expression}: {detail_str} = {total}"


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
