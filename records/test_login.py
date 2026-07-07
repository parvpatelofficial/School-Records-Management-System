import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'school_records.settings')
django.setup()

from django.contrib.auth import get_user_model
from core.models import Principal, Teacher
import traceback

User = get_user_model()

try:
    print("Testing user creation and teacher profile association...")
    u, c = User.objects.get_or_create(username='test_principal_final')
    if c:
        u.set_password('123')
        u.save()
    p, c = Principal.objects.get_or_create(user=u, defaults={'school_name':'Test School'})
    
    u2, c = User.objects.get_or_create(username='test_teacher_final')
    if c:
        u2.set_password('123')
        u2.save()
    t, c = Teacher.objects.get_or_create(user=u2, defaults={'created_by':p, 'full_name':'John Doe'})
    
    print("Has teacher profile:", hasattr(u2, 'teacher_profile'))
    
    from django.test.client import Client
    c = Client()
    login_success = c.login(username='test_teacher_final', password='123')
    print("Login success? ", login_success)
    
    response = c.get('/login/teacher/')
    print("GET /login/teacher/ status:", response.status_code)
    
    response = c.post('/login/teacher/', {'username': 'test_teacher_final', 'password': '123'}, follow=True)
    print("POST /login/teacher/ status with follow:", response.status_code)
    print("Chain:", response.redirect_chain)
    
    if response.status_code == 200:
        print("Final url:", response.request.get('PATH_INFO'))
        if b"Invalid username or password" in response.content:
            print("ERROR: Invalid credentials")
        elif b"This account is not a teacher account" in response.content:
            print("ERROR: Not a teacher account")
        elif b"Teacher Dashboard" in response.content:
            print("SUCCESS: Dashboard reached!")
        else:
            print("Other content rendered.")
except Exception as e:
    traceback.print_exc()

finally:
    pass
