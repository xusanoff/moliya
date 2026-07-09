from django import template

register = template.Library()


@register.filter
def money(value):
    """10000 -> 10,000; 22.4 -> 22.40 (kasr bo'lsa 2 xona, bo'lmasa butun)."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return value
    if v == int(v):
        return f'{v:,.0f}'
    return f'{v:,.2f}'


@register.filter
def qty(value):
    """20.75 -> 20.75 (2 xona, vergul guruhlash bilan)."""
    try:
        return f'{float(value):,.2f}'
    except (TypeError, ValueError):
        return value
