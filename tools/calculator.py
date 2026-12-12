
import ast
import math

from smolagents import tool


@tool
def engineering_calculator(expression: str) -> str:
    """
    Evaluate a mathematical expression using safe arithmetic operations.

    Supported operators: +, -, *, /, //, %, ** and parentheses.

    Args:
        expression: A mathematical expression, for example
                    "(50000 * 0.15) + 2500".
    """

    if len(expression) > 200:
        return "Error: Expression is too long."

    allowed_operators = {
        ast.Add: lambda a, b: a + b,
        ast.Sub: lambda a, b: a - b,
        ast.Mult: lambda a, b: a * b,
        ast.Div: lambda a, b: a / b,
        ast.FloorDiv: lambda a, b: a // b,
        ast.Mod: lambda a, b: a % b,
        ast.Pow: lambda a, b: a ** b,
    }

    unary_operators = {
        ast.UAdd: lambda a: a,
        ast.USub: lambda a: -a,
    }

    try:
        tree = ast.parse(expression, mode="eval")

        if len(list(ast.walk(tree))) > 50:
            return "Error: Expression is too complex."

        def calculate(node):
            
            if isinstance(node, ast.Expression):
                return calculate(node.body)

            if isinstance(node, ast.Constant):
                if isinstance(node.value, bool):
                    raise ValueError("Boolean values are not allowed.")

                if not isinstance(node.value, (int, float)):
                    raise ValueError("Only numeric values are allowed.")

                return node.value

            if isinstance(node, ast.BinOp):
                operator = type(node.op)

                if operator not in allowed_operators:
                    raise ValueError("Unsupported operator.")

                left = calculate(node.left)
                right = calculate(node.right)

                if operator is ast.Pow and abs(right) > 10:
                    raise ValueError("Exponent is too large.")

                result = allowed_operators[operator](left, right)

                if not isinstance(result, (int, float)):
                    raise ValueError("Invalid result.")

                if not math.isfinite(result) or abs(result) > 1e100:
                    raise ValueError("Result is outside the allowed range.")

                return result

            if isinstance(node, ast.UnaryOp):
                operator = type(node.op)

                if operator not in unary_operators:
                    raise ValueError("Unsupported unary operator.")

                return unary_operators[operator](
                    calculate(node.operand)
                )

            raise ValueError("Invalid mathematical expression.")

        result = calculate(tree)

        return f"Result: {result}"

    except (ValueError, TypeError, SyntaxError, ZeroDivisionError, OverflowError) as error:
        return f"Calculation error: {error}"
