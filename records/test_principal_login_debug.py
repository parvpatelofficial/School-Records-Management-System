import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'school_records.settings')
django.setup()

from django.contrib.auth import get_user_model
from core.models import Principal
import traceback

User = get_user_model()

try:
    print("Testing Principal login debug...")
    u, c = User.objects.get_or_create(username='test_principal_login')
    u.set_password('123')
    u.save()
    p, c = Principal.objects.get_or_create(user=u, defaults={'school_name':'Test School'})
    
    print(f"User profile check: {hasattr(u, 'principal_profile')}")
    
    from django.test.client import Client
    c = Client()
    
    # Try with WRONG password first
    response = c.post('/login/principal/', {'username': 'test_principal_login', 'password': 'wrong'}, follow=True)
    print(f"POST wrong password status: {response.status_code}")
    if b"Invalid username or password" in response.content:
        print("Success: Got invalid credential message")
    
    # Try with CORRECT password
    response = c.post('/login/principal/', {'username': 'test_principal_login', 'password': '123'}, follow=True)
    print(f"POST correct password status: {response.status_code}")
    print(f"Final URL: {response.request.get('PATH_INFO')}")
    
    if response.status_code == 200 and b"Principal Dashboard" in response.content:
        print("SUCCESS: Dashboard reached!")
    else:
        print("FAIL: Dashboard not reached")
        if b"This account is not a principal account" in response.content:
            print("ERROR: Profile missing")
            
except Exception:
    traceback.print_exc()
