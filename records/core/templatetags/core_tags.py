from django import template

register = template.Library()

@register.filter
def dict_key(d, key):
    """Helper to get value from dictionary using a key."""
    if d and key in d:
        return d[key]
    return None

@register.filter
def dict_key_nested(d, key):
    """Helper for nested dictionary lookup."""
    return dict_key(d, key)
