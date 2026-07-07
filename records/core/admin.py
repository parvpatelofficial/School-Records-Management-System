from django.contrib import admin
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


@admin.register(Principal)
class PrincipalAdmin(admin.ModelAdmin):
    list_display = ('user', 'school_name', 'created_at')


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ('user', 'full_name', 'created_by', 'created_at')


@admin.register(Class)
class ClassAdmin(admin.ModelAdmin):
    list_display = ('name', 'principal')
    list_filter = ('principal',)


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('name', 'roll_number', 'gender', 'stream', 'student_class', 'updated_at')
    list_filter = ('student_class',)
    search_fields = ('name', 'roll_number')


@admin.register(Marks)
class MarksAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'exam_type', 'marks_obtained', 'locked', 'created_by', 'updated_at')
    list_filter = ('exam_type', 'subject', 'locked')


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'student_class', 'principal', 'created_by', 'created_at')
    list_filter = ('principal', 'student_class')
    search_fields = ('name',)


class AttendanceRecordInline(admin.TabularInline):
    model = AttendanceRecord
    extra = 0


@admin.register(AttendanceSession)
class AttendanceSessionAdmin(admin.ModelAdmin):
    list_display = ('student_class', 'date', 'taken_by', 'created_at')
    list_filter = ('student_class', 'date')
    inlines = (AttendanceRecordInline,)


@admin.register(Homework)
class HomeworkAdmin(admin.ModelAdmin):
    list_display = ('title', 'student_class', 'teacher', 'created_at')
    list_filter = ('student_class', 'teacher')
    search_fields = ('title',)


@admin.register(StudentSubmission)
class StudentSubmissionAdmin(admin.ModelAdmin):
    list_display = ('student', 'homework', 'submitted_at', 'is_completed')
    list_filter = ('homework', 'is_completed')
    search_fields = ('student__name', 'homework__title')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'target', 'sender_principal', 'sender_teacher', 'created_at')
    list_filter = ('target', 'created_at')
    search_fields = ('title', 'message')


@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'is_locked', 'created_at')
    list_filter = ('is_active', 'is_locked')
    search_fields = ('name',)
