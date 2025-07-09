from django import template

register = template.Library()
 
@register.filter
def get_item(dictionary, key):
    """从字典中获取指定键的值"""
    return dictionary.get(str(key), 0)

@register.filter
def div(value, arg):
    """执行除法操作"""
    try:
        if arg == 0:
            return 0
        return float(value) / float(arg)
    except (ValueError, ZeroDivisionError):
        return 0
    
@register.filter
def mul(value, arg):
    """执行乘法操作"""
    try:
        return float(value) * float(arg)
    except ValueError:
        return 0 