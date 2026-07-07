from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from .models import Teacher, Student, AcademicYear


def _get_active_year():
    return AcademicYear.objects.filter(is_active=True).first()


def principal_required(view_func):
    """Restrict view to logged-in users who have a Principal profile."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('core:principal_login')
        if not hasattr(request.user, 'principal_profile'):
            messages.error(request, 'Access denied. Principal account required.')
            return redirect('core:landing')
        return view_func(request, *args, **kwargs)
    return _wrapped


def teacher_required(view_func):
    """Restrict view to logged-in users who have a Teacher profile for the active year."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('core:teacher_login')
        teacher = Teacher.objects.filter(user=request.user).first()
        if not teacher:
            messages.error(request, 'Access denied. No teacher account found.')
            return redirect('core:teacher_login')
        if not teacher.is_active:
            messages.error(request, 'Your account is paused by the principal.')
            return redirect('core:landing')
        return view_func(request, *args, **kwargs)
    return _wrapped


def student_required(view_func):
    """Restrict view to logged-in users who have a Student profile."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('core:student_login')
        if not request.user.student_profiles.exists():
            messages.error(request, 'Access denied. Student account required.')
            return redirect('core:landing')
        return view_func(request, *args, **kwargs)
    return _wrapped