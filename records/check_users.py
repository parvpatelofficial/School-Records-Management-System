import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'school_records.settings')
django.setup()

from django.contrib.auth import authenticate, get_user_model
User = get_user_model()

username = 'parv1234'
# We don't know the password, but we can check if the user exists and has a principal profile
u = User.objects.filter(username=username).first()
if u:
    print(f"User {username} exists.")
    print(f"Has principal profile: {hasattr(u, 'principal_profile')}")
    if hasattr(u, 'principal_profile'):
        print(f"Principal school: {u.principal_profile.school_name}")
else:
    print(f"User {username} does NOT exist.")

# List all users
print("\nAll Users:")
for user in User.objects.all():
    print(f"- {user.username} (Is Principal: {hasattr(user, 'principal_profile')}, Is Teacher: {hasattr(user, 'teacher_profile')}, Is Student: {hasattr(user, 'student_profile')})")
