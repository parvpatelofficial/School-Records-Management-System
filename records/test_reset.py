import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'school_records.settings')
django.setup()

from django.contrib.auth import authenticate
from django.test.client import Client

print("Testing reset password for parv1234...")
user = authenticate(username='parv1234', password='parv1234')
print(f"Auth Success? {user is not None}")
if user:
    print(f"Has Profile: {hasattr(user, 'principal_profile')}")
