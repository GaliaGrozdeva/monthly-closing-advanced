from django import template

register = template.Library()


@register.filter
def period(value):
    if isinstance(value, dict):
        month, year = value["month"], value["year"]
    else:
        month, year = value.month, value.year
    return f"{int(month):02d}.{int(year):04d}"
