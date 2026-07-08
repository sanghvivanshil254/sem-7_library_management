from django import template
from django.contrib.auth.models import User

register = template.Library()

@register.filter
def is_admin(user):
    return user.groups.filter(name='Admin').exists()

@register.filter
def is_receptionist(user):
    return user.groups.filter(name='Receptionist').exists()
