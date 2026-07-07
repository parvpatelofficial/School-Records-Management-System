import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'school_records.settings')
django.setup()

from django.contrib.auth import get_user_model
from core.models import Principal
import traceback

User = get_user_model()

try:
    print("Testing Principal login...")
    u, c = User.objects.get_or_create(username='test_principal_login')
    u.set_password('123')
    u.save()
    p, c = Principal.objects.get_or_create(user=u, defaults={'school_name':'Test School'})
    
    from django.test.client import Client
    c = Client()
    
    response = c.post('/login/principal/', {'username': 'test_principal_login', 'password': '123'}, follow=True)
    print("POST /login/principal/ status with follow:", response.status_code)
    print("Final URL:", response.request.get('PATH_INFO'))
    
    if response.status_code == 200:
        if b"Invalid username or password" in response.content:
            print("ERROR: Invalid credentials")
        elif b"Principal Dashboard" in response.content:
            print("SUCCESS: Dashboard reached!")
        else:
            print("Other content found.")
    else:
        print(f"Error status: {response.status_code}")
        
except Exception:
    traceback.print_exc()
