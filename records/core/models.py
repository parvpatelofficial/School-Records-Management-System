from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError



class AcademicYear(models.Model):
    """Academic Year container (e.g. 2025-2026)."""
    name = models.CharField(max_length=20, unique=True, help_text="e.g. 2025-2026")
    is_active = models.BooleanField(default=False, help_text="Only one academic year should be active at a time.")
    is_locked = models.BooleanField(default=False, help_text="If locked, data becomes read-only.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-name']

    def __str__(self):
        status = []
        if self.is_active: status.append("Active")
        if self.is_locked: status.append("Locked")
        return f"{self.name} ({', '.join(status)})" if status else self.name

    def save(self, *args, **kwargs):
        if self.is_active:
            # Ensure only one is active
            AcademicYear.objects.filter(is_active=True).exclude(pk=self.pk).update(is_active=False)
        super().save(*args, **kwargs)


class Principal(models.Model):

    """School principal. One-to-one with User; created via principal registration."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='principal_profile',
    )
    school_name = models.CharField(max_length=200, blank=True)
    school_logo = models.ImageField(upload_to='school_logos/', blank=True, null=True)
    email = models.EmailField(blank=True, help_text='Principal email address')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.get_username()


class Teacher(models.Model):
    """Global Teacher account. Access is managed through the Principal's active Academic Year context."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='teacher_profiles',
    )

    created_by = models.ForeignKey(
        Principal,
        on_delete=models.CASCADE,
        related_name='teachers',
    )
    full_name = models.CharField(max_length=200, blank=True)
    photo = models.ImageField(upload_to='teacher_photos/', blank=True, null=True, help_text='Teacher profile photo')
    is_active = models.BooleanField(default=True, help_text='Principal can pause / unpause teacher access')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.get_username()


class Class(models.Model):
    """Class/section under a principal's school (e.g. Class 1, Class 2)."""
    
    class Section(models.TextChoices):
        A = 'A', 'A'
        B = 'B', 'B'
        C = 'C', 'C'
        D = 'D', 'D'
        E = 'E', 'E'
        F = 'F', 'F'
    
    class Stream(models.TextChoices):
        SCIENCE = 'SCIENCE', 'Science'
        COMMERCE = 'COMMERCE', 'Commerce'
        ARTS = 'ARTS', 'Arts'
    
    GRADE_CHOICES = [
        (1, 'Class 1'),
        (2, 'Class 2'),
        (3, 'Class 3'),
        (4, 'Class 4'),
        (5, 'Class 5'),
        (6, 'Class 6'),
        (7, 'Class 7'),
        (8, 'Class 8'),
        (9, 'Class 9'),
        (10, 'Class 10'),
        (11, 'Class 11'),
        (12, 'Class 12'),
    ]
    
    principal = models.ForeignKey(
        Principal,
        on_delete=models.CASCADE,
        related_name='classes',
    )
    academic_year = models.ForeignKey(
        AcademicYear,
        on_delete=models.CASCADE,
        related_name='classes',
        null=True, # Nullable for migration
    )
    grade = models.IntegerField(choices=GRADE_CHOICES, default=1)  # e.g. 1, 11, 12
    section = models.CharField(max_length=1, choices=Section.choices, default='A')  # e.g. "A", "B"
    stream = models.CharField(
        max_length=20,
        blank=True,
        default='',
        help_text='Applicable only for class 11 and 12.',
    )
    name = models.CharField(max_length=100, blank=True)  # Auto-generated from grade-section-stream

    class Meta:
        ordering = ['grade', 'section']

    def save(self, *args, **kwargs):
        # Auto-generate name
        if self.stream:
            self.name = f"{self.grade}{self.section}-{self.stream[0]}"
        else:
            self.name = f"{self.grade}{self.section}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Class {self.name}"


class Student(models.Model):
    """Student record. Belongs to a class and an academic year."""
    class Gender(models.TextChoices):
        BOY = 'BOY', 'Boy'
        GIRL = 'GIRL', 'Girl'

    class Stream(models.TextChoices):
        SCIENCE = 'SCIENCE', 'Science'
        COMMERCE = 'COMMERCE', 'Commerce'
        ARTS = 'ARTS', 'Arts'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='student_profiles',
        null=True,
        blank=True,
        help_text='Global user account shared across years'
    )
    academic_year = models.ForeignKey(
        AcademicYear,
        on_delete=models.CASCADE,
        related_name='students',
        null=True, 
    )
    student_class = models.ForeignKey(
        Class,
        on_delete=models.CASCADE,
        related_name='students',
    )
    name = models.CharField(max_length=200)
    roll_number = models.CharField(max_length=50, blank=True)
    gender = models.CharField(max_length=10, choices=Gender.choices, blank=True)
    stream = models.CharField(
        max_length=20,
        choices=Stream.choices,
        blank=True,
        help_text='Applicable for class 11 and 12 only.',
    )
    date_of_birth = models.DateField(null=True, blank=True)
    parent_name = models.CharField(max_length=200, blank=True)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    photo = models.ImageField(upload_to='student_photos/', blank=True, null=True, help_text='Student passport-size photo')
    admission_year = models.IntegerField(null=True, blank=True, help_text='Year of admission to the school')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['roll_number', 'name']

    def __str__(self):
        return self.name

    @property
    def principal(self):
        return self.student_class.principal


class Marks(models.Model):
    """Marks per student per subject per exam (4 exams). Teacher cannot edit after commit."""
    class ExamType(models.TextChoices):
        UNIT_TEST_1 = 'UT1', 'Unit Test 1'
        MID_TERM = 'MID', 'Mid Term Exam'
        UNIT_TEST_2 = 'UT2', 'Unit Test 2'
        FINAL = 'FIN', 'Final Exam'

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='marks',
    )
    subject = models.CharField(max_length=100)
    marks_obtained = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
    )
    exam_type = models.CharField(
        max_length=10,
        choices=ExamType.choices,
        default=ExamType.UNIT_TEST_1,
    )
    created_by = models.ForeignKey(
        'Teacher',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='marks_created',
    )
    locked = models.BooleanField(default=False)
    # Nullable so existing rows can be migrated without prompts.
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)

    class Meta:
        ordering = ['subject']
        unique_together = [('student', 'subject', 'exam_type')]

    def __str__(self):
        return f"{self.student.name} - {self.subject}: {self.marks_obtained}"


class Subject(models.Model):
    """Subject applicable to a particular class (created by teacher/principal)."""
    principal = models.ForeignKey(
        Principal,
        on_delete=models.CASCADE,
        related_name='subjects',
    )
    student_class = models.ForeignKey(
        Class,
        on_delete=models.CASCADE,
        related_name='subjects',
    )
    name = models.CharField(max_length=120)
    created_by = models.ForeignKey(
        Teacher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='subjects_created',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        unique_together = [('student_class', 'name')]

    def __str__(self):
        return f"{self.student_class}: {self.name}"


class AttendanceSession(models.Model):
    """Attendance taken for a class on a date."""
    student_class = models.ForeignKey(
        Class,
        on_delete=models.CASCADE,
        related_name='attendance_sessions',
    )
    date = models.DateField()
    taken_by = models.ForeignKey(
        Teacher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='attendance_sessions',
    )
    locked = models.BooleanField(default=False, help_text='If locked, only principal can modify')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']
        unique_together = [('student_class', 'date')]

    def __str__(self):
        return f"{self.student_class} - {self.date}"


class AttendanceRecord(models.Model):
    """Presence/absence per student in an attendance session."""
    session = models.ForeignKey(
        AttendanceSession,
        on_delete=models.CASCADE,
        related_name='records',
    )
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='attendance_records',
    )
    present = models.BooleanField(default=True)

    class Meta:
        unique_together = [('session', 'student')]

    def __str__(self):
        return f"{self.student} - {'P' if self.present else 'A'}"


class Homework(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='homeworks/', help_text='Upload PDF or Image of homework')
    student_class = models.ForeignKey(Class, on_delete=models.CASCADE, related_name='homeworks')
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name='homeworks_given')
    academic_year = models.ForeignKey(
        AcademicYear,
        on_delete=models.CASCADE,
        related_name='homeworks',
        null=True, # Nullable for migration
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class StudentSubmission(models.Model):
    homework = models.ForeignKey(Homework, on_delete=models.CASCADE, related_name='submissions')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='homework_submissions')
    file = models.FileField(upload_to='submissions/', help_text='Upload PDF or Image of your work')
    submitted_at = models.DateTimeField(auto_now_add=True)
    comment = models.TextField(blank=True)
    is_completed = models.BooleanField(default=False)

    class Meta:
        unique_together = ('homework', 'student')
        ordering = ['-submitted_at']

    def __str__(self):
        return f"{self.student.name} - {self.homework.title}"


class Notification(models.Model):
    class Target(models.TextChoices):
        TEACHERS = 'TEACHERS', 'Teachers'
        STUDENTS = 'STUDENTS', 'Students'
        BOTH = 'BOTH', 'Both Teachers & Students'

    title = models.CharField(max_length=255)
    message = models.TextField()
    target = models.CharField(max_length=20, choices=Target.choices)
    sender_principal = models.ForeignKey(Principal, on_delete=models.CASCADE, related_name='sent_notifications', null=True, blank=True)
    sender_teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name='sent_notifications', null=True, blank=True)
    student_class = models.ForeignKey(
        Class,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications_targeted',
    )
    academic_year = models.ForeignKey(
        AcademicYear,
        on_delete=models.CASCADE,
        related_name='notifications',
        null=True, # Nullable for migration
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

