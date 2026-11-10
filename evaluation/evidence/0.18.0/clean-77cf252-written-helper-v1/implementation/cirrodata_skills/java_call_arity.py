"""Written argument counts for navigation, never Java overload resolution."""
import re

from .source_clues import TOKENS


def argument_count(text, opening):
    """Count a bounded balanced argument list; unsupported expressions stay unknown.

    Preserve literal presence, but not their commas/brackets. Generic syntax,
    lambdas, initializers and unbalanced input deliberately return None.
    """
    if opening < 0 or opening >= len(text) or text[opening] != '(':
        return None
    tail = text[opening + 1:opening + 1026]
    def mask(match):
        value = re.sub(r'[^\n]', ' ', match.group())
        return ('x' + value[1:]) if match.lastgroup == 'string' else value
    code = TOKENS.sub(mask, tail)
    stack, commas, present = [], 0, False
    for char in code:
        if char in '{}<>;\"\'':
            return None
        if char == ')' and not stack:
            if commas and not present:
                return None
            return commas + 1 if present else 0
        if char in '([':
            stack.append(char)
        elif char in ')]':
            if not stack or (stack.pop(), char) not in (('(', ')'), ('[', ']')):
                return None
        elif char == ',' and not stack:
            if not present:
                return None
            commas += 1
            present = False
            continue
        if not char.isspace():
            present = True
    return None


def parameter_count(signature):
    """Fixed simple formal lists only; varargs/generics/annotations stay unknown."""
    if '...' in signature or any(char in signature for char in '<>@'):
        return None
    return argument_count(signature, signature.find('('))
