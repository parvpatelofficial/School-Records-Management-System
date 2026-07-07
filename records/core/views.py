from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.views.decorators.cache import never_cache
from django.http import HttpResponse
from django.template.loader import render_to_string
from weasyprint import HTML, CSS
import io
from datetime import datetime

from .decorators import principal_required, teacher_required, student_required
from .models import (
    Principal,
    Teacher,
    Class,
    Student,
    Marks,
    Subject,
    AttendanceSession,
    AttendanceRecord,
    Homework,
    StudentSubmission,
    Notification,
    AcademicYear,
)
from .forms import (
    LoginForm,
    PrincipalRegisterForm,
    CreateTeacherForm,
    ChangeTeacherPasswordForm,
    ChangePrincipalEmailForm,
    ChangePrincipalPasswordForm,
    ClassForm,
    StudentForm,
    MarksForm,
    SubjectForm,
    PrincipalSchoolSettingsForm,
    HomeworkForm,
    StudentSubmissionForm,
    TeacherNotificationForm,
    PrincipalNotificationForm,
    AcademicYearForm,
)

User = get_user_model()


def get_active_year():
    """Helper to return the currently active academic year."""
    return AcademicYear.objects.filter(is_active=True).first()


def landing_page(request):
    return render(request, 'core/landing.html')


def principal_register(request):
    form = PrincipalRegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = User.objects.create_user(
            username=form.cleaned_data['username'],
            email=form.cleaned_data['email'],
            password=form.cleaned_data['password'],
        )
        Principal.objects.create(user=user)
        login(request, user)
        messages.success(request, 'Account created. Welcome to your dashboard.')
        return redirect('core:principal_dashboard')
    return render(request, 'core/register.html', {
        'form': form,
        'title': 'Create Principal Account',
        'submit_label': 'Register',
    })


@never_cache
def principal_login(request):
    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data['username'],
            password=form.cleaned_data['password'],
        )
        if user is None:
            messages.error(request, 'Invalid username or password.')
            return render(request, 'core/login.html', {
                'form': form,
                'title': 'Principal Login',
                'submit_label': 'Login',
                'portal_name': 'Principal Portal',
                'portal_description': 'Login to manage school settings, classes, students, and teachers',
            })
        if not hasattr(user, 'principal_profile'):
            messages.error(request, 'This account is not a principal account.')
            return render(request, 'core/login.html', {
                'form': form,
                'title': 'Principal Login',
                'submit_label': 'Login',
                'portal_name': 'Principal Portal',
                'portal_description': 'Login to manage school settings, classes, students, and teachers',
            })
        login(request, user)
        # Principal access is global, but they manage the active year
        return redirect('core:principal_dashboard')
    return render(request, 'core/login.html', {
        'form': form,
        'title': 'Principal Login',
        'submit_label': 'Login',
        'portal_name': 'Principal Portal',
        'portal_description': 'Login to manage school settings, classes, students, and teachers',
    })


@never_cache
def teacher_login(request):
    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data['username'],
            password=form.cleaned_data['password'],
        )
        if user is None:
            messages.error(request, 'Invalid username or password.')
            return render(request, 'core/login.html', {
                'form': form,
                'title': 'Teacher Login',
                'submit_label': 'Login',
            })
        # CHECK: Make sure an academic year is active for them to work
        active_year = get_active_year()
        if not active_year:
            messages.error(request, 'No academic year is currently active. Please contact the Principal.')
            return redirect('core:landing')
        
        teacher_profile = Teacher.objects.filter(user=user).first()
        if not teacher_profile:
            messages.error(request, 'You do not have a registered teacher account.')
            return render(request, 'core/login.html', {
                'form': form,
                'title': 'Teacher Login',
                'submit_label': 'Login',
                'portal_name': 'Teacher Portal',
                'portal_description': 'Login to manage your classes, attendance, and marks.',
            })
        
        if not teacher_profile.is_active:
            messages.error(request, 'Your teacher account has been paused by the principal.')
            return redirect('core:teacher_login')

        login(request, user)
        return redirect('core:teacher_dashboard')
    return render(request, 'core/login.html', {
        'form': form,
        'title': 'Teacher Login',
        'submit_label': 'Login',
        'portal_name': 'Teacher Portal',
        'portal_description': 'Login to manage your classes, attendance, and marks.',
    })

@never_cache
def student_login(request):
    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data['username'],
            password=form.cleaned_data['password'],
        )
        if user is None:
            messages.error(request, 'Invalid username or password.')
            return render(request, 'core/login.html', {
                'form': form,
                'title': 'Student Login',
                'submit_label': 'Login',
                'portal_name': 'Student Portal',
                'portal_description': 'Login to view your marks, attendance, and homework.',
            })
        if not user.student_profiles.exists():
            messages.error(request, 'This account is not a student account.')
            return render(request, 'core/login.html', {
                'form': form,
                'title': 'Student Login',
                'submit_label': 'Login',
                'portal_name': 'Student Portal',
                'portal_description': 'Login to view your marks, attendance, and homework.',
            })
        login(request, user)
        return redirect('core:student_dashboard')
    return render(request, 'core/login.html', {
        'form': form,
        'title': 'Student Login',
        'submit_label': 'Login',
        'portal_name': 'Student Portal',
        'portal_description': 'Login to view your marks, attendance, and homework.',
    })


@principal_required
def principal_academic_year_list(request):
    principal = request.user.principal_profile
    years = AcademicYear.objects.all()
    return render(request, 'core/principal_academic_year_list.html', {
        'years': years,
        'principal': principal,
    })


@principal_required
def principal_academic_year_create(request):
    principal = request.user.principal_profile
    if request.method == 'POST':
        name = request.POST.get('name')
        if name:
            AcademicYear.objects.create(name=name, is_active=False)
            messages.success(request, f'Academic Year "{name}" created.')
        return redirect('core:principal_academic_year_list')
    return render(request, 'core/principal_academic_year_form.html', {
        'principal': principal,
        'title': 'Create Academic Year',
    })


@principal_required
def principal_academic_year_activate(request, year_id):
    year = get_object_or_404(AcademicYear, pk=year_id)
    year.is_active = True
    year.save() # save() handles deactivating others
    messages.success(request, f'Academic Year "{year.name}" is now active.')
    return redirect('core:principal_academic_year_list')


@principal_required
def principal_academic_year_lock(request, year_id):
    year = get_object_or_404(AcademicYear, pk=year_id)
    year.is_locked = not year.is_locked
    year.save()
    status = 'locked' if year.is_locked else 'unlocked'
    messages.success(request, f'Academic Year "{year.name}" has been {status}.')
    return redirect('core:principal_academic_year_list')


# ---------- Principal dashboard and actions ----------

@principal_required
def principal_dashboard(request):
    principal = request.user.principal_profile
    active_year = get_active_year()
    
    if not active_year:
        messages.warning(request, "No academic year is active. Please create or activate one.")
        return redirect('core:principal_academic_year_list')

    classes = principal.classes.filter(academic_year=active_year)
    students = Student.objects.filter(
        student_class__principal=principal, 
        academic_year=active_year
    ).select_related('student_class')
    teachers = principal.teachers.all()
    
    return render(request, 'core/principal_dashboard.html', {
        'principal': principal,
        'active_year': active_year,
        'classes': classes,
        'students': students,
        'teachers': teachers,
    })


@principal_required
def principal_school_settings(request):
    principal = request.user.principal_profile
    form = PrincipalSchoolSettingsForm(request.POST or None, request.FILES or None, instance=principal)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'School settings saved.')
        return redirect('core:principal_dashboard')
    return render(request, 'core/principal_school_settings.html', {
        'form': form,
        'principal': principal,
    })


@principal_required
def principal_upload_notification(request):
    principal = request.user.principal_profile
    active_year = get_active_year()
    if active_year and active_year.is_locked:
        messages.error(request, f"Academic Year {active_year.name} is locked. Modifications are not allowed.")
        return redirect('core:principal_dashboard')

    form = PrincipalNotificationForm(request.POST or None)
    form.fields['student_class'].queryset = principal.classes.filter(academic_year=active_year)
    form.fields['student_class'].empty_label = "Broadcast to All Classes"
    
    if request.method == 'POST' and form.is_valid():
        notification = form.save(commit=False)
        notification.sender_principal = principal
        notification.academic_year = active_year
        notification.save()
        messages.success(request, 'Announcement sent successfully.')
        return redirect('core:principal_dashboard')
    return render(request, 'core/principal_notification_form.html', {
        'form': form,
        'title': 'Compose Announcement',
    })


@require_http_methods(['GET', 'POST'])
@principal_required
def principal_create_teacher(request):
    principal = request.user.principal_profile
    
    step = request.GET.get('step', '1')
    teacher_data = request.session.get('teacher_data', {})
    
    if step == '1':
        # Step 1: Enter teacher name
        if request.method == 'POST':
            full_name = request.POST.get('full_name', '').strip()
            if not full_name:
                messages.error(request, 'Please enter teacher full name.')
                return render(request, 'core/principal_create_teacher.html', {
                    'step': '1',
                    'form_data': {'full_name': full_name},
                })
            request.session['teacher_data'] = {'full_name': full_name}
            return redirect(f"{request.path}?step=2")
        
        return render(request, 'core/principal_create_teacher.html', {
            'step': '1',
            'form_data': teacher_data,
        })
    
    elif step == '2':
        # Step 2: Confirm teacher details
        full_name = teacher_data.get('full_name', '')
        if not full_name:
            return redirect(f"{request.path}?step=1")
        
        if request.method == 'POST':
            action = request.POST.get('action')
            if action == 'confirm':
                return redirect(f"{request.path}?step=3")
            elif action == 'back':
                del request.session['teacher_data']
                return redirect(f"{request.path}?step=1")
        
        return render(request, 'core/principal_create_teacher.html', {
            'step': '2',
            'form_data': teacher_data,
            'full_name': full_name,
        })
    
    elif step == '3':
        # Step 3: Create username and password
        full_name = teacher_data.get('full_name', '')
        if not full_name:
            return redirect(f"{request.path}?step=1")
        
        active_year = get_active_year()
        if active_year and active_year.is_locked:
            messages.error(request, f"Academic Year {active_year.name} is locked. Modifications are not allowed.")
            return redirect('core:principal_dashboard')

        form = CreateTeacherForm(request.POST or None, request.FILES or None)
        if request.method == 'POST' and form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
            )
            teacher = Teacher.objects.create(
                user=user,
                created_by=principal,
                full_name=full_name,
            )
            if form.cleaned_data.get('photo'):
                teacher.photo = form.cleaned_data['photo']
                teacher.save()
            del request.session['teacher_data']
            messages.success(request, f'Global Teacher account "{form.cleaned_data["username"]}" created successfully.')
            return redirect('core:principal_dashboard')
        
        return render(request, 'core/principal_create_teacher.html', {
            'step': '3',
            'form': form,
            'form_data': teacher_data,
            'full_name': full_name,
        })


@principal_required
def principal_change_teacher_password(request, teacher_id):
    principal = request.user.principal_profile
    teacher = get_object_or_404(Teacher, pk=teacher_id, created_by=principal)
    form = ChangeTeacherPasswordForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        teacher.user.set_password(form.cleaned_data['new_password'])
        teacher.user.save()
        messages.success(request, f'Password updated for teacher "{teacher.user.username}".')
        return redirect('core:principal_dashboard')
    return render(request, 'core/principal_change_teacher_password.html', {
        'teacher': teacher,
        'form': form,
    })


@principal_required
def principal_change_email(request):
    principal = request.user.principal_profile
    form = ChangePrincipalEmailForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        principal.email = form.cleaned_data['new_email']
        principal.save()
        messages.success(request, 'Your email address has been updated successfully.')
        return redirect('core:principal_dashboard')
    return render(request, 'core/principal_change_email.html', {
        'form': form,
        'current_email': principal.email,
    })


@principal_required
def principal_change_password(request):
    principal = request.user.principal_profile
    form = ChangePrincipalPasswordForm(request.user, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        request.user.set_password(form.cleaned_data['new_password'])
        request.user.save()
        messages.success(request, 'Your password has been changed successfully. Please login again.')
        return redirect('core:principal_login')
    return render(request, 'core/principal_change_password.html', {
        'form': form,
    })


@principal_required
def principal_toggle_teacher_activity(request, teacher_id):
    principal = request.user.principal_profile
    teacher = get_object_or_404(Teacher, pk=teacher_id, created_by=principal)
    teacher.is_active = not teacher.is_active
    teacher.save()
    status = 'activated' if teacher.is_active else 'paused'
    messages.success(request, f'Teacher "{teacher.user.username}" has been {status}.')
    return redirect('core:principal_dashboard')


@principal_required
def principal_attendance_select(request):
    """Principal selects class and date to take/mark attendance."""
    principal = request.user.principal_profile
    classes = principal.classes.all()
    
    if request.method == 'POST':
        class_id = request.POST.get('class_id')
        date = request.POST.get('date')
        if class_id and date:
            return redirect('core:principal_attendance_mark', class_id=class_id, date=date)
        else:
            messages.error(request, 'Please select a class and date.')
    
    return render(request, 'core/principal_attendance_select.html', {
        'principal': principal,
        'classes': classes,
    })


@principal_required
def principal_attendance_mark(request, class_id, date):
    """Principal marks attendance for a class on a specific date."""
    principal = request.user.principal_profile
    student_class = get_object_or_404(Class, pk=class_id, principal=principal)
    students = student_class.students.all().order_by('roll_number', 'name')

    session, _ = AttendanceSession.objects.get_or_create(
        student_class=student_class,
        date=date,
        defaults={'taken_by': None},
    )

    if request.method == 'POST':
        # Principal can create/update attendance records
        AttendanceRecord.objects.filter(session=session).delete()
        bulk = []
        for s in students:
            present_val = request.POST.get(f'att_{s.id}', 'P')
            bulk.append(AttendanceRecord(session=session, student=s, present=(present_val == 'P')))
        AttendanceRecord.objects.bulk_create(bulk)
        # Principal marking attendance: leave taken_by as None or principal reference
        session.taken_by = None
        session.locked = False
        session.save()
        messages.success(request, 'Attendance recorded successfully.')
        return redirect('core:principal_attendance_history')

    existing_present_ids = [r.student_id for r in session.records.all() if r.present]
    existing_absent_ids = [r.student_id for r in session.records.all() if not r.present]
    return render(request, 'core/principal_attendance_mark.html', {
        'principal': principal,
        'student_class': student_class,
        'date': date,
        'students': students,
        'existing_present_ids': existing_present_ids,
        'existing_absent_ids': existing_absent_ids,
        'session': session,
    })


@principal_required
def principal_student_list(request):
    principal = request.user.principal_profile
    active_year = get_active_year()
    class_id = request.GET.get('class')
    gender = request.GET.get('gender')
    
    students = Student.objects.filter(
        student_class__principal=principal,
        academic_year=active_year
    ).select_related('student_class')
    
    if class_id:
        students = students.filter(student_class_id=class_id)
    if gender:
        students = students.filter(gender=gender)
    students = students.order_by('student_class__grade', 'student_class__section', 'roll_number', 'name')
    
    classes = principal.classes.filter(academic_year=active_year)
    
    return render(request, 'core/principal_student_list.html', {
        'students': students,
        'classes': classes,
        'selected_class_id': class_id,
        'selected_gender': gender,
    })


@principal_required
def principal_class_add(request):
    principal = request.user.principal_profile
    
    active_year = get_active_year()
    if active_year and active_year.is_locked:
        messages.error(request, f"Academic Year {active_year.name} is locked. Modifications are not allowed.")
        return redirect('core:principal_dashboard')

    form = ClassForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        obj = form.save(commit=False)
        obj.principal = principal
        obj.academic_year = active_year
        obj.save()
        messages.success(request, f'Class "{obj.name}" added to {active_year.name}.')
        return redirect('core:principal_dashboard')
    return render(request, 'core/principal_class_form.html', {
        'form': form,
        'title': 'Add Class',
    })


@principal_required
def principal_student_add(request):
    principal = request.user.principal_profile
    
    active_year = get_active_year()
    if active_year and active_year.is_locked:
        messages.error(request, f"Academic Year {active_year.name} is locked. Modifications are not allowed.")
        return redirect('core:principal_dashboard')

    classes = principal.classes.filter(academic_year=active_year)
    form = StudentForm(request.POST or None, request.FILES or None)
    if request.method == 'POST':
        form = StudentForm(request.POST, request.FILES)
        class_id = request.POST.get('student_class')
        student_class = get_object_or_404(Class, pk=class_id, principal=principal) if class_id else None
        if student_class and form.is_valid():
            roll_number = form.cleaned_data.get('roll_number')
            if roll_number and Student.objects.filter(student_class=student_class, roll_number=roll_number).exists():
                form.add_error('roll_number', f'Roll number {roll_number} is already taken in {student_class.name}.')
            else:
                student = form.save(commit=False)
                student.student_class = student_class
                student.academic_year = active_year
                
                import re
                match = re.search(r'\d{4}', active_year.name) if active_year else None
                student.admission_year = int(match.group()) if match else None
                
                student.save()
                messages.success(request, f'Student "{student.name}" added.')
                return redirect('core:principal_student_list')
        if not student_class:
            form.add_error(None, 'Please select a class.')
    return render(request, 'core/principal_student_form.html', {
        'form': form,
        'classes': classes,
        'title': 'Add Student',
    })



@principal_required
def principal_student_edit(request, student_id):
    principal = request.user.principal_profile
    student = get_object_or_404(Student, pk=student_id, student_class__principal=principal)
    # Photo not required when editing (existing students may not have one)
    form = StudentForm(request.POST or None, request.FILES or None, instance=student)
    form.fields['photo'].required = False
    if request.method == 'POST' and form.is_valid():
        roll_number = form.cleaned_data.get('roll_number')
        if roll_number and Student.objects.filter(student_class=student.student_class, roll_number=roll_number).exclude(pk=student.pk).exists():
            form.add_error('roll_number', f'Roll number {roll_number} is already taken in {student.student_class.name}.')
        else:
            form.save()
            messages.success(request, 'Student updated.')
            return redirect('core:principal_student_list')
    return render(request, 'core/principal_student_form.html', {
        'form': form,
        'student': student,
        'classes': principal.classes.all(),
        'title': 'Edit Student',
    })


@principal_required
def principal_student_marks(request, student_id):
    principal = request.user.principal_profile
    student = get_object_or_404(Student, pk=student_id, student_class__principal=principal)
    student_class = student.student_class
    marks_qs = student.marks.all().order_by('subject', 'exam_type')
    subject_names = list(
        Subject.objects.filter(student_class=student_class, principal=principal).values_list('name', flat=True)
    )
    if not subject_names:
        subject_names = sorted(set(marks_qs.values_list('subject', flat=True)))

    exam_types = list(Marks.ExamType.choices)
    marks_map = {(m.subject, m.exam_type): m.marks_obtained for m in marks_qs}
    rows = [{'subject': sname, 'values': [marks_map.get((sname, code)) for code, _ in exam_types]} for sname in subject_names]
    return render(request, 'core/principal_student_marks.html', {
        'student': student,
        'exam_types': exam_types,
        'rows': rows,
    })


@principal_required
def principal_marks_edit(request, student_id):
    principal = request.user.principal_profile
    student = get_object_or_404(Student, pk=student_id, student_class__principal=principal)
    student_class = student.student_class
    exam_types = list(Marks.ExamType.choices)

    subject_names = list(
        Subject.objects.filter(student_class=student_class, principal=principal).values_list('name', flat=True)
    )
    if not subject_names:
        subject_names = sorted(set(student.marks.values_list('subject', flat=True)))

    if request.method == 'POST':
        # Optional: add a new subject to this class
        new_subject_name = (request.POST.get('new_subject_name') or '').strip()
        if new_subject_name:
            Subject.objects.get_or_create(
                principal=principal,
                student_class=student_class,
                name=new_subject_name,
                defaults={'created_by': None},
            )
            if new_subject_name not in subject_names:
                subject_names.append(new_subject_name)

        # Save/update marks for each subject & exam
        for idx, sname in enumerate(subject_names):
            for code, _ in exam_types:
                raw = (request.POST.get(f'm_{idx}_{code}') or '').strip()
                if raw == '':
                    continue
                try:
                    val = float(raw)
                except ValueError:
                    messages.error(request, f'Invalid marks for {sname} ({dict(exam_types).get(code, code)}).')
                    return redirect('core:principal_marks_edit', student_id=student.id)
                obj, _ = Marks.objects.update_or_create(
                    student=student,
                    subject=sname,
                    exam_type=code,
                    defaults={
                        'marks_obtained': val,
                        'locked': True,
                    },
                )
                if obj.created_by_id is None:
                    # principal-entered marks remain without teacher attribution
                    pass

        messages.success(request, 'Marks saved.')
        return redirect('core:principal_student_marks', student_id=student.id)

    marks_qs = student.marks.all()
    marks_map = {(m.subject, m.exam_type): m.marks_obtained for m in marks_qs}
    rows = []
    for i, sname in enumerate(subject_names):
        cells = []
        for code, label in exam_types:
            cells.append({
                'code': code,
                'label': label,
                'value': marks_map.get((sname, code)),
            })
        rows.append({'index': i, 'subject': sname, 'cells': cells})

    return render(request, 'core/principal_marks_edit.html', {
        'student': student,
        'student_class': student_class,
        'exam_types': exam_types,
        'rows': rows,
    })


@principal_required
def principal_marks_add(request, student_id):
    principal = request.user.principal_profile
    student = get_object_or_404(Student, pk=student_id, student_class__principal=principal)
    form = MarksForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        mark = form.save(commit=False)
        mark.student = student
        mark.save()
        messages.success(request, 'Marks added.')
        return redirect('core:principal_student_marks', student_id=student.id)
    return render(request, 'core/principal_marks_form.html', {
        'student': student,
        'form': form,
        'title': 'Add Marks',
    })


# ---------- Principal Report Card & Attendance Views ----------

@principal_required
def principal_reportcard_select_class(request):
    """Principal selects a class to view report cards."""
    principal = request.user.principal_profile
    classes = principal.classes.all()
    if request.method == 'POST':
        class_id = request.POST.get('class_id')
        student_class = get_object_or_404(Class, pk=class_id, principal=principal)
        return redirect('core:principal_reportcard_select_student', class_id=student_class.id)
    return render(request, 'core/principal_reportcard_select_class.html', {
        'principal': principal,
        'classes': classes,
    })


@principal_required
def principal_reportcard_select_student(request, class_id):
    """Principal selects a student to view their report card."""
    principal = request.user.principal_profile
    student_class = get_object_or_404(Class, pk=class_id, principal=principal)
    students = student_class.students.all().order_by('roll_number', 'name')
    return render(request, 'core/principal_reportcard_select_student.html', {
        'principal': principal,
        'student_class': student_class,
        'students': students,
    })


@principal_required
def principal_reportcard_view(request, class_id, student_id):
    """Principal views a student's complete report card."""
    principal = request.user.principal_profile
    student_class = get_object_or_404(Class, pk=class_id, principal=principal)
    student = get_object_or_404(Student, pk=student_id, student_class=student_class)

    # Get marks for this student
    marks_qs = Marks.objects.filter(student=student).order_by('subject', 'exam_type')

    # Get subject names
    subject_names = list(
        Subject.objects.filter(student_class=student_class, principal=principal).values_list('name', flat=True)
    )
    if not subject_names:
        subject_names = sorted(set(marks_qs.values_list('subject', flat=True)))

    exam_types = list(Marks.ExamType.choices)  # [(code, label), ...]

    # Build marks map
    marks_map = {}
    for m in marks_qs:
        marks_map[(m.subject, m.exam_type)] = m.marks_obtained

    # Calculate exam averages
    exam_avgs = {}
    for et, _ in exam_types:
        vals = []
        for sname in subject_names:
            v = marks_map.get((sname, et))
            if v is not None:
                vals.append(float(v))
        exam_avgs[et] = sum(vals) / len(vals) if vals else None

    # Overall percentage
    overall_vals = [v for v in exam_avgs.values() if v is not None]
    overall_percentage = sum(overall_vals) / len(overall_vals) if overall_vals else 0.0

    # Attendance summary
    sessions = AttendanceSession.objects.filter(student_class=student_class)
    total_sessions = sessions.count()
    present_count = AttendanceRecord.objects.filter(session__in=sessions, student=student, present=True).count() if total_sessions else 0
    attendance_percentage = (present_count / total_sessions * 100) if total_sessions else 0

    # Build rows for template
    rows = []
    for sname in subject_names:
        rows.append({
            'subject': sname,
            'values': [marks_map.get((sname, code)) for code, _ in exam_types],
        })

    exam_avg_rows = [{'code': code, 'label': label, 'avg': exam_avgs.get(code)} for code, label in exam_types]

    return render(request, 'core/principal_reportcard_view.html', {
        'principal': principal,
        'student_class': student_class,
        'student': student,
        'exam_types': exam_types,
        'rows': rows,
        'exam_avg_rows': exam_avg_rows,
        'overall_percentage': round(overall_percentage, 2),
        'total_sessions': total_sessions,
        'present_count': present_count,
        'attendance_percentage': round(attendance_percentage, 2),
    })


@principal_required
def principal_attendance_today(request):
    """Principal views today's attendance for all classes."""
    from django.utils import timezone
    
    principal = request.user.principal_profile
    today = timezone.now().date()
    
    # Get all classes for this principal
    classes = principal.classes.all().prefetch_related('students', 'attendance_sessions')
    
    # Build attendance data for each class
    class_attendance = []
    marked_count = 0
    for student_class in classes:
        session = AttendanceSession.objects.filter(
            student_class=student_class,
            date=today
        ).first()
        
        if session:
            present_count = AttendanceRecord.objects.filter(session=session, present=True).count()
            absent_count = AttendanceRecord.objects.filter(session=session, present=False).count()
            total_count = session.records.count()
            marked_count += 1
        else:
            present_count = 0
            absent_count = 0
            total_count = student_class.students.count()
        
        class_attendance.append({
            'class': student_class,
            'present': present_count,
            'absent': absent_count,
            'total': total_count,
            'session': session,
            'percentage': round((present_count / total_count * 100) if total_count else 0, 1),
        })
    
    pending_count = len(class_attendance) - marked_count
    return render(request, 'core/principal_attendance_today.html', {
        'principal': principal,
        'today': today,
        'class_attendance': class_attendance,
        'marked_count': marked_count,
        'pending_count': pending_count,
    })


# ---------- Teacher dashboard (future expandable) ----------

@teacher_required
def teacher_dashboard(request):
    teacher = request.user.teacher_profiles.first()
    active_year = get_active_year()
    
    return render(request, 'core/teacher_dashboard.html', {
        'teacher': teacher,
        'active_year': active_year,
    })


def _teacher_principal(teacher: Teacher) -> Principal:
    return teacher.created_by


@teacher_required
@require_http_methods(['GET'])
def teacher_class_add(request):
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    classes = principal.classes.all().order_by('grade', 'section')
    return render(request, 'core/teacher_class_form.html', {
        'teacher': teacher,
        'classes': classes,
        'title': 'Available Classes',
    })


@teacher_required
@require_http_methods(['GET', 'POST'])
def teacher_add_subject(request):
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    classes = principal.classes.all().order_by('grade', 'section')
    
    if request.method == 'POST':
        subject_name = (request.POST.get('name') or '').strip()
        class_ids = request.POST.getlist('class_ids')
        
        if not subject_name:
            messages.error(request, 'Please enter a subject name.')
        elif not class_ids:
            messages.error(request, 'Please select at least one class.')
        else:
            created_count = 0
            for cid in class_ids:
                try:
                    student_class = Class.objects.get(id=cid, principal=principal)
                    Subject.objects.get_or_create(
                        name=subject_name,
                        student_class=student_class,
                        principal=principal,
                        defaults={'created_by': teacher}
                    )
                    created_count += 1
                except Class.DoesNotExist:
                    continue
            
            if created_count > 0:
                messages.success(request, f'Subject "{subject_name}" linked to {created_count} classes.')
                return redirect('core:teacher_dashboard')
            else:
                messages.error(request, 'Could not link subject to the selected classes.')

    return render(request, 'core/teacher_add_subject.html', {
        'teacher': teacher,
        'classes': classes,
    })


@teacher_required
@require_http_methods(['GET', 'POST'])
def teacher_add_student(request):
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    form = StudentForm(request.POST or None, request.FILES or None)
    classes = principal.classes.all().order_by('grade', 'section')

    if request.method == 'POST':
        class_id = request.POST.get('class_id')
        try:
            student_class = Class.objects.get(id=class_id, principal=principal)
        except Class.DoesNotExist:
            form.add_error(None, 'Please select a valid class.')
            student_class = None
        
        if student_class and form.is_valid():
            roll_number = form.cleaned_data.get('roll_number')
            if roll_number and Student.objects.filter(student_class=student_class, roll_number=roll_number).exists():
                form.add_error('roll_number', f'Roll number {roll_number} is already taken in {student_class.name}.')
            else:
                student = form.save(commit=False)
                student.student_class = student_class
                
                active_year = get_active_year()
                student.academic_year = active_year
                
                import re
                match = re.search(r'\d{4}', active_year.name) if active_year else None
                student.admission_year = int(match.group()) if match else None

                # Stream is applicable only for class 11/12
                if not (student_class.name.startswith('11') or student_class.name.startswith('12')):
                    student.stream = ''
                student.save()
                messages.success(request, f'Student "{student.name}" added to Class {student_class.name}.')
                return redirect('core:teacher_student_list')

    return render(request, 'core/teacher_add_student.html', {
        'form': form,
        'teacher': teacher,
        'classes': classes,
    })


@teacher_required
def teacher_student_list(request):
    active_year = get_active_year()
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    class_id = request.GET.get('class')
    gender = request.GET.get('gender')

    students = Student.objects.filter(
        student_class__principal=principal,
        academic_year=active_year
    ).select_related('student_class')
    
    if class_id:
        students = students.filter(student_class_id=class_id)
    if gender:
        students = students.filter(gender=gender)
    students = students.order_by('student_class__grade', 'student_class__section', 'roll_number', 'name')

    classes = principal.classes.filter(academic_year=active_year).order_by('grade', 'section')
    
    # Ensure class_id is an int for template comparison
    selected_class_id = int(class_id) if class_id and class_id.isdigit() else None
    
    return render(request, 'core/teacher_student_list.html', {
        'teacher': teacher,
        'students': students,
        'classes': classes,
        'selected_class_id': selected_class_id,
        'selected_gender': gender,
    })


# -------- Teacher marks flow (cannot edit after commit) --------

@teacher_required
def teacher_marks_select_class(request):
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    classes = principal.classes.all()
    if request.method == 'POST':
        class_id = request.POST.get('class_id')
        student_class = get_object_or_404(Class, pk=class_id, principal=principal)
        return redirect('core:teacher_marks_select_exam', class_id=student_class.id)
    return render(request, 'core/teacher_marks_select_class.html', {
        'teacher': teacher,
        'classes': classes,
    })


@teacher_required
def teacher_marks_select_exam(request, class_id):
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    student_class = get_object_or_404(Class, pk=class_id, principal=principal)
    return render(request, 'core/teacher_marks_select_exam.html', {
        'teacher': teacher,
        'student_class': student_class,
        'exam_types': Marks.ExamType.choices,
    })


@teacher_required
def teacher_marks_select_student(request, class_id, exam_type):
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    student_class = get_object_or_404(Class, pk=class_id, principal=principal)
    students = student_class.students.all().order_by('roll_number', 'name')
    return render(request, 'core/teacher_marks_select_student.html', {
        'teacher': teacher,
        'student_class': student_class,
        'exam_type': exam_type,
        'exam_type_label': dict(Marks.ExamType.choices).get(exam_type, exam_type),
        'students': students,
    })


@teacher_required
@require_http_methods(['GET', 'POST'])
def teacher_marks_entry(request, class_id, exam_type, student_id):
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    student_class = get_object_or_404(Class, pk=class_id, principal=principal)
    student = get_object_or_404(Student, pk=student_id, student_class=student_class)

    subjects = Subject.objects.filter(student_class=student_class, principal=principal).order_by('name')
    if not subjects.exists():
        messages.warning(request, 'No subjects found for this class. Add subjects first.')
        return redirect('core:teacher_add_subject')

    existing = Marks.objects.filter(student=student, exam_type=exam_type)
    existing_by_subject = {m.subject: m for m in existing}

    if request.method == 'POST':
        # If any marks already exist for this exam, teacher cannot edit them.
        if existing.exists():
            messages.error(request, 'Marks already saved for this student and exam. Teachers cannot edit marks once committed.')
            return redirect('core:teacher_marks_select_student', class_id=student_class.id, exam_type=exam_type)

        created_count = 0
        for subj in subjects:
            raw = (request.POST.get(f'mark_{subj.id}') or '').strip()
            if raw == '':
                continue
            try:
                val = float(raw)
            except ValueError:
                messages.error(request, f'Invalid marks for {subj.name}.')
                return redirect('core:teacher_marks_entry', class_id=student_class.id, exam_type=exam_type, student_id=student.id)
            Marks.objects.create(
                student=student,
                subject=subj.name,
                exam_type=exam_type,
                marks_obtained=val,
                created_by=teacher,
                locked=True,
            )
            created_count += 1

        messages.success(request, f'Marks committed ({created_count} subjects).')
        return redirect('core:teacher_marks_select_student', class_id=student_class.id, exam_type=exam_type)

    return render(request, 'core/teacher_marks_entry.html', {
        'teacher': teacher,
        'student_class': student_class,
        'student': student,
        'exam_type': exam_type,
        'exam_type_label': dict(Marks.ExamType.choices).get(exam_type, exam_type),
        'subjects': subjects,
        'existing_by_subject': existing_by_subject,
    })


# -------- Teacher report card & history --------

@teacher_required
def teacher_reportcard_select_class(request):
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    classes = principal.classes.all()
    if request.method == 'POST':
        class_id = request.POST.get('class_id')
        student_class = get_object_or_404(Class, pk=class_id, principal=principal)
        return redirect('core:teacher_reportcard_select_student', class_id=student_class.id)
    return render(request, 'core/teacher_reportcard_select_class.html', {
        'teacher': teacher,
        'classes': classes,
    })


@teacher_required
def teacher_reportcard_select_student(request, class_id):
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    student_class = get_object_or_404(Class, pk=class_id, principal=principal)
    students = student_class.students.all().order_by('roll_number', 'name')
    return render(request, 'core/teacher_reportcard_select_student.html', {
        'teacher': teacher,
        'student_class': student_class,
        'students': students,
    })


@teacher_required
def teacher_reportcard_view(request, class_id, student_id):
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    student_class = get_object_or_404(Class, pk=class_id, principal=principal)
    student = get_object_or_404(Student, pk=student_id, student_class=student_class)

    year = request.GET.get('year')
    marks_qs = Marks.objects.filter(student=student)
    if year:
        try:
            year_int = int(year)
            marks_qs = marks_qs.filter(created_at__year=year_int)
        except ValueError:
            year_int = None
    else:
        year_int = None

    marks_qs = marks_qs.order_by('subject', 'exam_type')

    # Subjects for this class
    subject_names = list(
        Subject.objects.filter(student_class=student_class, principal=principal).values_list('name', flat=True)
    )
    if not subject_names:
        subject_names = sorted(set(marks_qs.values_list('subject', flat=True)))

    exam_types = list(Marks.ExamType.choices)  # [(code, label), ...]

    marks_map = {}
    for m in marks_qs:
        marks_map[(m.subject, m.exam_type)] = m.marks_obtained

    # Exam averages (percentage)
    exam_avgs = {}
    for et, _ in exam_types:
        vals = []
        for sname in subject_names:
            v = marks_map.get((sname, et))
            if v is not None:
                vals.append(float(v))
        exam_avgs[et] = sum(vals) / len(vals) if vals else None

    overall_vals = [v for v in exam_avgs.values() if v is not None]
    overall_percentage = sum(overall_vals) / len(overall_vals) if overall_vals else 0.0

    # Attendance summary (optional)
    sessions = AttendanceSession.objects.filter(student_class=student_class)
    if year_int:
        sessions = sessions.filter(date__year=year_int)
    total_sessions = sessions.count()
    present_count = AttendanceRecord.objects.filter(session__in=sessions, student=student, present=True).count() if total_sessions else 0

    rows = []
    for sname in subject_names:
        rows.append({
            'subject': sname,
            'values': [marks_map.get((sname, code)) for code, _ in exam_types],
        })

    exam_avg_rows = [{'code': code, 'label': label, 'avg': exam_avgs.get(code)} for code, label in exam_types]

    return render(request, 'core/teacher_reportcard_view.html', {
        'teacher': teacher,
        'principal': principal,
        'student_class': student_class,
        'student': student,
        'year': year_int,
        'exam_types': exam_types,
        'rows': rows,
        'exam_avg_rows': exam_avg_rows,
        'overall_percentage': overall_percentage,
        'total_sessions': total_sessions,
        'present_count': present_count,
    })


@teacher_required
def teacher_reportcard_history(request):
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    classes = principal.classes.all()
    year = request.GET.get('year')
    class_id = request.GET.get('class')
    selected_class = None
    students = None
    year_int = None

    if year:
        try:
            year_int = int(year)
        except ValueError:
            year_int = None

    if class_id:
        selected_class = get_object_or_404(Class, pk=class_id, principal=principal)
        students = selected_class.students.all().order_by('roll_number', 'name')
        
        # Filter by admission year if provided
        if year_int:
            students = students.filter(admission_year=year_int)

    return render(request, 'core/teacher_reportcard_history.html', {
        'teacher': teacher,
        'classes': classes,
        'selected_class': selected_class,
        'students': students,
        'year': year_int,
    })


# -------- Teacher attendance & history --------

@teacher_required
def teacher_attendance_select(request):
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    classes = principal.classes.all()
    if request.method == 'POST':
        class_id = request.POST.get('class_id')
        date = request.POST.get('date')
        student_class = get_object_or_404(Class, pk=class_id, principal=principal)
        return redirect('core:teacher_attendance_mark', class_id=student_class.id, date=date)
    return render(request, 'core/teacher_attendance_select.html', {
        'teacher': teacher,
        'classes': classes,
    })


@teacher_required
@require_http_methods(['GET', 'POST'])
def teacher_attendance_mark(request, class_id, date):
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    student_class = get_object_or_404(Class, pk=class_id, principal=principal)
    students = student_class.students.all().order_by('roll_number', 'name')

    session, _ = AttendanceSession.objects.get_or_create(
        student_class=student_class,
        date=date,
        defaults={'taken_by': teacher},
    )

    # Check if attendance is locked
    is_locked = session.locked

    if request.method == 'POST':
        # Prevent editing if attendance is already locked
        if is_locked:
            messages.error(request, 'This attendance record is locked and cannot be edited. Only principal can modify locked records.')
            return redirect('core:teacher_attendance_history')

        # Replace existing records for that session
        AttendanceRecord.objects.filter(session=session).delete()
        bulk = []
        for s in students:
            present_val = request.POST.get(f'att_{s.id}', 'P')
            bulk.append(AttendanceRecord(session=session, student=s, present=(present_val == 'P')))
        AttendanceRecord.objects.bulk_create(bulk)
        session.taken_by = teacher
        session.locked = True  # Lock the record after teacher saves
        session.save()
        messages.success(request, 'Attendance committed and locked. Only principal can modify this record now.')
        return redirect('core:teacher_attendance_history')

    existing_present_ids = [r.student_id for r in session.records.all() if r.present]
    existing_absent_ids = [r.student_id for r in session.records.all() if not r.present]
    return render(request, 'core/teacher_attendance_mark.html', {
        'teacher': teacher,
        'student_class': student_class,
        'date': date,
        'students': students,
        'existing_present_ids': existing_present_ids,
        'existing_absent_ids': existing_absent_ids,
        'is_locked': is_locked,
        'session': session,
    })


@teacher_required
def teacher_attendance_history(request):
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    classes = principal.classes.all()
    class_id = request.GET.get('class')
    date = request.GET.get('date')
    sessions = AttendanceSession.objects.filter(student_class__principal=principal)
    if class_id:
        sessions = sessions.filter(student_class_id=class_id)
    if date:
        sessions = sessions.filter(date=date)
    sessions = sessions.select_related('student_class').order_by('-date')
    return render(request, 'core/teacher_attendance_history.html', {
        'teacher': teacher,
        'classes': classes,
        'sessions': sessions,
        'selected_class_id': class_id,
        'selected_date': date,
    })


@principal_required
def principal_attendance_history(request):
    principal = request.user.principal_profile
    classes = principal.classes.all()
    class_id = request.GET.get('class')
    date = request.GET.get('date')
    sessions = AttendanceSession.objects.filter(student_class__principal=principal)
    if class_id:
        sessions = sessions.filter(student_class_id=class_id)
    if date:
        sessions = sessions.filter(date=date)
    sessions = sessions.select_related('student_class').order_by('-date')
    return render(request, 'core/principal_attendance_history.html', {
        'principal': principal,
        'classes': classes,
        'sessions': sessions,
        'selected_class_id': class_id,
        'selected_date': date,
    })


@principal_required
@require_http_methods(['GET', 'POST'])
def principal_attendance_edit(request, class_id, date):
    principal = request.user.principal_profile
    student_class = get_object_or_404(Class, pk=class_id, principal=principal)
    students = student_class.students.all().order_by('roll_number', 'name')

    session = get_object_or_404(AttendanceSession, student_class=student_class, date=date)

    if request.method == 'POST':
        # Principal can unlock and edit locked records
        AttendanceRecord.objects.filter(session=session).delete()
        bulk = []
        for s in students:
            present_val = request.POST.get(f'att_{s.id}', 'P')
            bulk.append(AttendanceRecord(session=session, student=s, present=(present_val == 'P')))
        AttendanceRecord.objects.bulk_create(bulk)
        session.locked = False  # Principal can unlock records if needed
        session.save()
        messages.success(request, 'Attendance updated successfully.')
        return redirect('core:principal_attendance_history')

    existing_present_ids = [r.student_id for r in session.records.all() if r.present]
    existing_absent_ids = [r.student_id for r in session.records.all() if not r.present]
    return render(request, 'core/principal_attendance_edit.html', {
        'principal': principal,
        'student_class': student_class,
        'date': date,
        'students': students,
        'existing_present_ids': existing_present_ids,
        'existing_absent_ids': existing_absent_ids,
        'session': session,
        'is_locked': session.locked,
    })


@principal_required
@require_http_methods(['POST'])
def principal_attendance_toggle_lock(request, session_id):
    principal = request.user.principal_profile
    session = get_object_or_404(AttendanceSession, pk=session_id, student_class__principal=principal)
    
    session.locked = not session.locked
    session.save()
    
    status = "locked" if session.locked else "unlocked"
    messages.success(request, f'Attendance session on {session.date} has been {status}.')
    
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect('core:principal_attendance_history')


@principal_required
def principal_average_results(request):
    principal = request.user.principal_profile
    classes = principal.classes.all().order_by('grade', 'section')
    class_id = request.GET.get('class')
    
    # Calculate average for each class
    class_stats = []
    for cls in classes:
        students_in_class = cls.students.all()
        if students_in_class.exists():
            # Get all marks for students in this class
            marks = Marks.objects.filter(student__student_class=cls).values_list('marks_obtained', flat=True)
            marks = [m for m in marks if m is not None]  # Filter out None values
            
            if marks:
                avg = sum(marks) / len(marks)
                num_students = students_in_class.count()
                class_stats.append({
                    'class': cls,
                    'average': round(avg, 2),
                    'num_students': num_students,
                    'num_marks_records': len(marks),
                })
    
    # If class filter is selected, show detailed view for that class
    selected_class = None
    student_stats = []
    if class_id:
        selected_class = get_object_or_404(Class, pk=class_id, principal=principal)
        students = selected_class.students.all().order_by('roll_number', 'name')
        
        for student in students:
            marks = student.marks.all().values_list('marks_obtained', flat=True)
            marks = [m for m in marks if m is not None]
            
            if marks:
                avg = sum(marks) / len(marks)
                student_stats.append({
                    'student': student,
                    'average': round(avg, 2),
                    'num_marks': len(marks),
                })
    
    return render(request, 'core/principal_average_results.html', {
        'principal': principal,
        'classes': classes,
        'class_stats': class_stats,
        'selected_class': selected_class,
        'student_stats': student_stats,
        'selected_class_id': class_id,
    })


# ============ STUDENT VIEWS ============

@student_required
def student_dashboard(request):
    from django.db.models import Q
    from django.utils import timezone
    
    student = request.user.student_profiles.filter(academic_year=get_active_year()).first() or request.user.student_profiles.first()
    student_class = student.student_class
    
    # Get all marks for this student
    marks_by_exam = {}
    all_marks = student.marks.all()
    for mark in all_marks:
        if mark.exam_type not in marks_by_exam:
            marks_by_exam[mark.exam_type] = []
        marks_by_exam[mark.exam_type].append({
            'subject': mark.subject,
            'marks': mark.marks_obtained,
            'exam_type_display': mark.get_exam_type_display(),
        })
    
    # Get attendance records
    attendance_sessions = AttendanceSession.objects.filter(student_class=student_class)
    attendance_records = AttendanceRecord.objects.filter(student=student, session__in=attendance_sessions).select_related('session')
    
    present_count = attendance_records.filter(present=True).count()
    absent_count = attendance_records.filter(present=False).count()
    total_days = attendance_records.count()
    
    # Organize attendance by date
    attendance_list = []
    for record in attendance_records.order_by('-session__date'):
        attendance_list.append({
            'date': record.session.date,
            'status': 'Present' if record.present else 'Absent',
            'status_class': 'present' if record.present else 'absent',
        })
    
    # Fetch notifications
    student_notifications = Notification.objects.filter(
        Q(target__in=[Notification.Target.STUDENTS, Notification.Target.BOTH]),
        Q(academic_year=student.academic_year),
        Q(student_class=student.student_class) | Q(student_class__isnull=True)
    ).order_by('-created_at')
    latest_notification = student_notifications.first()
    
    return render(request, 'core/student_dashboard.html', {
        'student': student,
        'student_class': student_class,
        'marks_by_exam': marks_by_exam,
        'present_count': present_count,
        'absent_count': absent_count,
        'total_days': total_days,
        'attendance_list': attendance_list,
        'latest_notification': latest_notification,
    })




@teacher_required
@require_http_methods(['GET', 'POST'])
def teacher_create_student_account(request):
    from .forms import StudentAccountCreationForm
    
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    
    # Get parameters
    class_id = request.GET.get('class_id', None)
    student_id = request.GET.get('student_id', None)
    step = request.GET.get('step', '1')
    
    if step == '1' or not class_id:
        # Step 1: Select Class
        classes = principal.classes.all().order_by('grade', 'section')
        return render(request, 'core/teacher_create_student_account.html', {
            'step': 1,
            'classes': classes,
        })
    
    selected_class = get_object_or_404(Class, pk=class_id, principal=principal)
    
    if step == '2' or not student_id:
        # Step 2: Select Student
        students = Student.objects.filter(
            student_class=selected_class,
            user__isnull=True
        ).order_by('roll_number', 'name')
        
        return render(request, 'core/teacher_create_student_account.html', {
            'step': 2,
            'selected_class': selected_class,
            'students': students,
            'class_id': class_id,
        })
    
    selected_student = get_object_or_404(Student, pk=student_id, student_class=selected_class, user__isnull=True)
    
    # Step 3: Create Credentials (omit 'student' field)
    class TeacherStudentAccountCredentialsForm(StudentAccountCreationForm):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            # Remove the student field for this step
            self.fields.pop('student', None)

    form = TeacherStudentAccountCredentialsForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        username = form.cleaned_data.get('username')
        password = form.cleaned_data.get('password')

        # Create user account
        user = User.objects.create_user(
            username=username,
            password=password,
            first_name=selected_student.name.split()[0] if selected_student.name else '',
        )
        selected_student.user = user
        selected_student.save()

        messages.success(request, f'Student account created for {selected_student.name}! Username: {username}')
        return redirect('core:teacher_dashboard')

    return render(request, 'core/teacher_create_student_account.html', {
        'step': 3,
        'form': form,
        'selected_class': selected_class,
        'selected_student': selected_student,
        'class_id': class_id,
        'student_id': student_id,
    })


@principal_required
@require_http_methods(['GET', 'POST'])
def principal_create_student_account(request):
    from .forms import StudentAccountCreationForm
    
    principal = request.user.principal_profile
    
    form = StudentAccountCreationForm(request.POST or None)
    # Only show students without accounts
    form.fields['student'].queryset = Student.objects.filter(
        student_class__principal=principal,
        user__isnull=True
    ).order_by('student_class__name', 'roll_number', 'name')
    
    if request.method == 'POST' and form.is_valid():
        student = form.cleaned_data.get('student')
        username = form.cleaned_data.get('username')
        password = form.cleaned_data.get('password')
        
        # Create user account
        user = User.objects.create_user(
            username=username,
            password=password,
            first_name=student.name.split()[0] if student.name else '',
        )
        student.user = user
        student.save()
        
        messages.success(request, f'Student account created! Username: {username}')
        return redirect('core:principal_dashboard')
    
    return render(request, 'core/principal_create_student_account.html', {'form': form})

@teacher_required
def teacher_student_accounts(request):
    """Show all student accounts for this school."""
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    
    # Get all students in this principal's school, ordered by class and name
    students = Student.objects.filter(
        student_class__principal=principal
    ).select_related('student_class', 'user').order_by('student_class__name', 'roll_number', 'name')
    
    # Organize by class
    classes_dict = {}
    for student in students:
        class_name = student.student_class.name
        if class_name not in classes_dict:
            classes_dict[class_name] = []
        classes_dict[class_name].append({
            'student': student,
            'has_account': student.user is not None,
            'username': student.user.username if student.user else '—',
        })
    
    return render(request, 'core/teacher_student_accounts.html', {
        'teacher': teacher,
        'classes_dict': classes_dict,
    })


@principal_required
def principal_student_accounts(request):
    """Show all student accounts in the school."""
    principal = request.user.principal_profile
    
    # Get all students in this principal's school, ordered by class and name
    students = Student.objects.filter(
        student_class__principal=principal
    ).select_related('student_class', 'user').order_by('student_class__name', 'roll_number', 'name')
    
    # Organize by class
    classes_dict = {}
    for student in students:
        class_name = student.student_class.name
        if class_name not in classes_dict:
            classes_dict[class_name] = []
        classes_dict[class_name].append({
            'student': student,
            'has_account': student.user is not None,
            'username': student.user.username if student.user else '—',
        })
    
    return render(request, 'core/principal_student_accounts.html', {
        'principal': principal,
        'classes_dict': classes_dict,
    })


@principal_required
@require_http_methods(['GET', 'POST'])
def principal_change_student_password(request, student_id):
    """Principal can change student password."""
    principal = request.user.principal_profile
    student = get_object_or_404(Student, id=student_id, student_class__principal=principal)
    
    if not student.user:
        messages.error(request, 'This student does not have a login account yet.')
        return redirect('core:principal_student_accounts')
    
    if request.method == 'POST':
        new_password = request.POST.get('new_password', '').strip()
        confirm_password = request.POST.get('confirm_password', '').strip()
        
        if not new_password:
            messages.error(request, 'Password cannot be empty.')
        elif new_password != confirm_password:
            messages.error(request, 'Passwords do not match.')
        elif len(new_password) < 4:
            messages.error(request, 'Password must be at least 4 characters.')
        else:
            student.user.set_password(new_password)
            student.user.save()
            messages.success(request, f'Password changed for {student.name}. New password: {new_password}')
            return redirect('core:principal_student_accounts')
    
    return render(request, 'core/principal_change_student_password.html', {
        'principal': principal,
        'student': student,
    })

def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('core:landing')


# ---- Teacher Homework Views ----
@teacher_required
def teacher_homework_upload(request):
    """Teacher uploads homework for students."""
    active_year = get_active_year()
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    
    form = HomeworkForm(
        request.POST or None, 
        request.FILES or None,
        principal=principal,
        academic_year=active_year
    )
    
    if request.method == 'POST' and form.is_valid():
        homework = form.save(commit=False)
        homework.teacher = teacher
        # Prioritize the class's academic year for better data consistency
        homework.academic_year = homework.student_class.academic_year or active_year
        homework.save()
        messages.success(request, 'Homework uploaded successfully.')
        return redirect('core:teacher_dashboard')
    
    return render(request, 'core/teacher_homework_upload.html', {'form': form})


@teacher_required
def teacher_homework_check(request):
    """Teacher checks student homework submissions, grouped by homework assignment."""
    active_year = get_active_year()
    teacher = request.user.teacher_profiles.first()
    
    # Get homeworks for this teacher in the active year, with their submissions
    homeworks = Homework.objects.filter(
        teacher=teacher,
        academic_year=active_year
    ).prefetch_related('submissions', 'submissions__student').order_by('-created_at')
    
    # For each homework, find students who haven't submitted
    for hw in homeworks:
        # Get all students in the class for that session
        all_students = hw.student_class.students.all()
        # Find which of these students have already submitted
        submitted_student_ids = hw.submissions.values_list('student_id', flat=True)
        # Final pending list: all students minus those who submitted
        hw.pending_students = all_students.exclude(id__in=submitted_student_ids).order_by('roll_number', 'name')
    
    return render(request, 'core/teacher_homework_check.html', {
        'homeworks': homeworks,
        'active_year': active_year
    })


@teacher_required
def teacher_submission_complete(request, submission_id):
    """Mark a homework submission as complete."""
    teacher = request.user.teacher_profiles.first()
    submission = get_object_or_404(StudentSubmission, id=submission_id, homework__teacher=teacher)
    submission.is_completed = True
    submission.save()
    messages.success(request, 'Submission marked as complete.')
    return redirect('core:teacher_homework_check')


@teacher_required
def teacher_homework_delete(request, homework_id):
    """Delete a homework assignment and all its submissions."""
    teacher = request.user.teacher_profiles.first()
    homework = get_object_or_404(Homework, id=homework_id, teacher=teacher)
    
    homework.delete()
    messages.success(request, 'Homework assignment and all student submissions deleted successfully.')
    return redirect('core:teacher_homework_check')


@teacher_required
def teacher_upload_notification(request):
    """Teacher uploads a notification."""
    teacher = request.user.teacher_profiles.first()
    principal = _teacher_principal(teacher)
    active_year = get_active_year()
    
    form = TeacherNotificationForm(request.POST or None)
    form.fields['student_class'].queryset = principal.classes.filter(academic_year=active_year)
    form.fields['student_class'].empty_label = "Broadcast to All Classes"
    
    if request.method == 'POST' and form.is_valid():
        notification = form.save(commit=False)
        notification.sender_teacher = teacher
        notification.target = Notification.Target.STUDENTS
        notification.academic_year = active_year
        notification.save()
        messages.success(request, 'Announcement sent successfully.')
        return redirect('core:teacher_dashboard')
        
    return render(request, 'core/teacher_notification_form.html', {
        'form': form,
        'title': 'Compose Announcement',
    })


@teacher_required
def teacher_notifications(request):
    """View notifications for teachers (sent by principal)."""
    teacher = request.user.teacher_profiles.first()
    notifications = Notification.objects.filter(
        target__in=[Notification.Target.TEACHERS, Notification.Target.BOTH],
        sender_principal__isnull=False,
        academic_year=get_active_year()
    ).order_by('-created_at')
    return render(request, 'core/teacher_notifications.html', {
        'teacher': teacher,
        'notifications': notifications,
    })


@student_required
def student_notifications(request):
    """View notifications for students (sent by principal or teachers)."""
    active_year = get_active_year()
    student = request.user.student_profiles.filter(academic_year=active_year).first() or request.user.student_profiles.first()
    
    from django.db.models import Q
    # Students see notifications targeted to them or both, 
    # either broad (no class set) or targeted to their specific class.
    notifications = Notification.objects.filter(
        Q(student_class=student.student_class) | Q(student_class__isnull=True),
        target__in=[Notification.Target.STUDENTS, Notification.Target.BOTH],
        academic_year=active_year
    ).order_by('-created_at')
    
    return render(request, 'core/student_notifications.html', {
        'student': student,
        'notifications': notifications,
    })


@student_required
def student_homework_list(request):
    """View homework assigned to student's class for the current academic year."""
    active_year = get_active_year()
    # Try to get student for active year, fallback to most recent if not found
    student = request.user.student_profiles.filter(academic_year=active_year).first() or \
              request.user.student_profiles.first()
              
    if not student:
        messages.error(request, 'No student record found for your account.')
        return redirect('core:logout')
        
    homeworks = Homework.objects.filter(
        student_class=student.student_class
    ).order_by('-created_at')
    
    homework_data = []
    for hw in homeworks:
        submission = student.homework_submissions.filter(homework=hw).first()
        homework_data.append({
            'homework': hw,
            'submission': submission,
        })
        
    return render(request, 'core/student_homework_list.html', {
        'student': student,
        'homework_data': homework_data
    })


@student_required
def student_homework_submit(request, homework_id):
    """Student submits homework."""
    student = request.user.student_profiles.filter(academic_year=get_active_year()).first() or request.user.student_profiles.first()
    homework = get_object_or_404(Homework, id=homework_id, student_class=student.student_class)
    form = StudentSubmissionForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        submission = form.save(commit=False)
        submission.student = student
        submission.homework = homework
        submission.save()
        messages.success(request, 'Homework submitted successfully.')
        return redirect('core:student_homework_list')
    return render(request, 'core/student_homework_submit.html', {'form': form, 'homework': homework})


# ---- Past Year Records ----

@principal_required
def principal_past_year_records(request):
    """Principal views data for past academic years."""
    principal = request.user.principal_profile
    active_year = get_active_year()
    all_years = AcademicYear.objects.all().order_by('-name')
    past_years = all_years.exclude(pk=active_year.pk) if active_year else all_years

    selected_year_id = request.GET.get('year')
    selected_year = None
    students = []
    teachers = []

    if selected_year_id:
        selected_year = get_object_or_404(AcademicYear, pk=selected_year_id)
        students = Student.objects.filter(
            academic_year=selected_year,
            student_class__principal=principal
        ).select_related('student_class').prefetch_related('marks').order_by('student_class__grade', 'student_class__section', 'roll_number', 'name')
        teachers = Teacher.objects.filter(
            created_by=principal
        )

    return render(request, 'core/principal_past_year_records.html', {
        'principal': principal,
        'past_years': past_years,
        'selected_year': selected_year,
        'students': students,
        'teachers': teachers,
        'exam_types_dummy': Marks.ExamType.choices,
    })


@principal_required
def principal_past_year_export_pdf(request, year_id):
    """Export past year records as PDF."""
    principal = request.user.principal_profile
    year = get_object_or_404(AcademicYear, pk=year_id)
    
    students = Student.objects.filter(
        academic_year=year,
        student_class__principal=principal
    ).select_related('student_class').prefetch_related('marks').order_by('student_class__grade', 'student_class__section', 'roll_number', 'name')
    teachers = Teacher.objects.filter(created_by=principal)

    html_string = render_to_string('core/pdf_past_year_records.html', {
        'principal': principal,
        'year': year,
        'students': students,
        'teachers': teachers,
        'generated_at': datetime.now(),
    })

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Records_{year.name}.pdf"'
    HTML(string=html_string).write_pdf(response)
    return response


@principal_required
def principal_past_year_student_report_card(request, student_id):
    """Export a specific student's report card from a past year."""
    principal = request.user.principal_profile
    student = get_object_or_404(Student, pk=student_id, student_class__principal=principal)
    year = student.academic_year
    
    # Get marks for this student
    marks_qs = Marks.objects.filter(student=student).order_by('subject', 'exam_type')
    
    # Get unique subject names from marks
    subject_names = sorted(list(set(marks_qs.values_list('subject', flat=True))))
    exam_types = list(Marks.ExamType.choices)
    
    # Build marks map
    marks_map = {}
    for m in marks_qs:
        marks_map[(m.subject, m.exam_type)] = m.marks_obtained
        
    # Calculate exam averages
    exam_avgs = {}
    for et, _ in exam_types:
        vals = [float(marks_map[(s, et)]) for s in subject_names if (s, et) in marks_map and marks_map[(s, et)] is not None]
        exam_avgs[et] = sum(vals) / len(vals) if vals else None
        
    overall_vals = [v for v in exam_avgs.values() if v is not None]
    overall_avg = sum(overall_vals) / len(overall_vals) if overall_vals else None

    html_string = render_to_string('core/pdf_student_report_card.html', {
        'principal': principal,
        'student': student,
        'year': year,
        'subject_names': subject_names,
        'exam_types': exam_types,
        'marks_map': marks_map,
        'exam_avgs': exam_avgs,
        'overall_avg': overall_avg,
        'generated_at': datetime.now(),
    })

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="ReportCard_{student.name}_{year.name}.pdf"'
    HTML(string=html_string).write_pdf(response)
    return response
