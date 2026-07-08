#!/usr/bin/env python
"""
Debug script to test the manage_users view
"""
import os
import sys
import django

# Add the project directory to the Python path
project_dir = r"d:\Desktop\sem 7\222301705 Web Development using Python\library_management"
sys.path.insert(0, project_dir)

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'library_management.settings')
django.setup()

from django.urls import reverse
from django.test import Client
from django.contrib.auth.models import User, Group

print("=== Django Debug Script ===")

# Test URL resolution
try:
    url = reverse('manage_users')
    print(f"✓ URL reverse for 'manage_users': {url}")
except Exception as e:
    print(f"✗ URL reverse failed: {e}")

# Check if we have any users
user_count = User.objects.count()
print(f"Total users in database: {user_count}")

# Check groups
groups = Group.objects.all()
print(f"Available groups: {[g.name for g in groups]}")

# Check admin users
admin_group = Group.objects.filter(name='Admin').first()
if admin_group:
    admin_users = User.objects.filter(groups=admin_group)
    print(f"Admin users: {[u.username for u in admin_users]}")
else:
    print("No Admin group found")

# Test the view with a client
print("\n=== Testing View ===")
client = Client()

# Test without authentication
response = client.get('/members/manage/')
print(f"Response without auth: {response.status_code}")

# If we have an admin user, test with authentication
if admin_group and admin_group.user_set.exists():
    admin_user = admin_group.user_set.first()
    client.force_login(admin_user)
    response = client.get('/members/manage/')
    print(f"Response with admin auth: {response.status_code}")
    if response.status_code == 200:
        print("✓ View is working correctly")
    else:
        print(f"✗ View returned status {response.status_code}")
        if hasattr(response, 'content'):
            print(f"Response content: {response.content[:500]}")
else:
    print("No admin users found to test with")
