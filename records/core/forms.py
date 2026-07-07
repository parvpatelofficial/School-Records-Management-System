from django import forms
from django.contrib.auth import get_user_model
from .models import Class, Student, Marks, Subject, Principal, Homework, StudentSubmission, Notification, AcademicYear

User = get_user_model()


class AcademicYearForm(forms.ModelForm):
    class Meta:
        model = AcademicYear
        fields = ('name', 'is_active')
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. 2025-2026'}),
        }


class LoginForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'placeholder': 'Username',
            'autocomplete': 'username',
        }),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Password',
            'autocomplete': 'current-password',
        }),
    )


class PrincipalRegisterForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'placeholder': 'Email',
            'autocomplete': 'email',
        }),
    )
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'placeholder': 'Username',
            'autocomplete': 'username',
        }),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Password',
            'autocomplete': 'new-password',
        }),
    )

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username and User.objects.filter(username=username).exists():
            raise forms.ValidationError('This username is already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and User.objects.filter(email=email).exists():
            raise forms.ValidationError('This email is already registered.')
        return email


class CreateTeacherForm(forms.Form):
    """Principal creates teacher credentials. Teacher cannot self-register."""
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'placeholder': 'Username'}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'placeholder': 'Email'}),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Password'}),
    )
    full_name = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Full name (optional)'}),
    )
    photo = forms.ImageField(
        required=True,
        label='Teacher Photo',
        help_text='Upload a clear passport-size photo of the teacher. (Required)',
    )

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username and User.objects.filter(username=username).exists():
            raise forms.ValidationError('This username is already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and User.objects.filter(email=email).exists():
            raise forms.ValidationError('This email is already registered.')
        return email


class ChangeTeacherPasswordForm(forms.Form):
    new_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'New password'}),
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Confirm new password'}),
    )

    def clean(self):
        data = super().clean()
        p1 = data.get('new_password')
        p2 = data.get('confirm_password')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError('Passwords do not match.')
        return data


class ChangePrincipalEmailForm(forms.Form):
    new_email = forms.EmailField(
        widget=forms.EmailInput(attrs={'placeholder': 'New email address'}),
    )
    confirm_email = forms.EmailField(
        widget=forms.EmailInput(attrs={'placeholder': 'Confirm new email address'}),
    )

    def clean(self):
        data = super().clean()
        e1 = data.get('new_email')
        e2 = data.get('confirm_email')
        if e1 and e2 and e1 != e2:
            raise forms.ValidationError('Email addresses do not match.')
        return data

    def clean_new_email(self):
        email = self.cleaned_data.get('new_email')
        if email and Principal.objects.filter(email=email).exclude(pk=self.instance.pk if hasattr(self, 'instance') else None).exists():
            raise forms.ValidationError('This email is already registered by another principal.')
        return email


class ChangePrincipalPasswordForm(forms.Form):
    current_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Current password'}),
    )
    new_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'New password'}),
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Confirm new password'}),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_current_password(self):
        current_password = self.cleaned_data.get('current_password')
        if not self.user.check_password(current_password):
            raise forms.ValidationError('Current password is incorrect.')
        return current_password

    def clean(self):
        data = super().clean()
        new_password = data.get('new_password')
        confirm_password = data.get('confirm_password')
        if new_password and confirm_password and new_password != confirm_password:
            raise forms.ValidationError('New passwords do not match.')
        return data


class ClassForm(forms.ModelForm):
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
    
    SECTION_CHOICES = [
        ('A', 'A'),
        ('B', 'B'),
        ('C', 'C'),
        ('D', 'D'),
        ('E', 'E'),
        ('F', 'F'),
    ]
    
    STREAM_CHOICES = [
        ('SCIENCE', 'Science'),
        ('COMMERCE', 'Commerce'),
        ('ARTS', 'Arts'),
    ]
    
    grade = forms.ChoiceField(
        choices=GRADE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Class'
    )
    section = forms.ChoiceField(
        choices=SECTION_CHOICES,
        widget=forms.RadioSelect(),
        label='Section',
        initial='A'
    )
    stream = forms.ChoiceField(
        choices=STREAM_CHOICES,
        widget=forms.RadioSelect(),
        label='Stream (Class 11-12 only)',
        required=False,
    )
    
    class Meta:
        model = Class
        fields = ('grade', 'section', 'stream')


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = (
            'name', 'roll_number', 'gender', 'stream', 'date_of_birth',
            'parent_name', 'address', 'phone', 'photo',
        )
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Student name'}),
            'roll_number': forms.TextInput(attrs={'placeholder': 'Roll number'}),
            'gender': forms.Select(),
            'stream': forms.RadioSelect(),
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'parent_name': forms.TextInput(attrs={'placeholder': 'Parent/Guardian name'}),
            'address': forms.Textarea(attrs={'placeholder': 'Address', 'rows': 2}),
            'phone': forms.TextInput(attrs={'placeholder': 'Phone'}),
            'photo': forms.ClearableFileInput(attrs={'accept': 'image/*'}),
        }

    def __init__(self, *args, **kwargs):
        academic_year = kwargs.pop('academic_year', None)
        principal = kwargs.pop('principal', None)
        super().__init__(*args, **kwargs)
        if academic_year and principal:
            self.fields['student_class'].queryset = Class.objects.filter(
                academic_year=academic_year, 
                principal=principal
            )
        self.fields['photo'].required = True


class MarksForm(forms.ModelForm):
    class Meta:
        model = Marks
        fields = ('subject', 'marks_obtained', 'exam_type')
        widgets = {
            'subject': forms.TextInput(attrs={'placeholder': 'Subject'}),
            'marks_obtained': forms.NumberInput(attrs={'placeholder': 'Marks', 'step': '0.01'}),
            'exam_type': forms.Select(),
        }


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ('name', 'student_class')
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Subject name'}),
            'student_class': forms.Select(),
        }


class PrincipalSchoolSettingsForm(forms.ModelForm):
    class Meta:
        model = Principal
        fields = ('school_name', 'school_logo')
        widgets = {
            'school_name': forms.TextInput(attrs={'placeholder': 'School name'}),
        }

class StudentAccountCreationForm(forms.Form):
    """Form for teacher/principal to create student login account."""
    student = forms.ModelChoiceField(
        queryset=Student.objects.filter(user__isnull=True),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Select Student (without account)',
    )
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'placeholder': 'Username for student',
            'autocomplete': 'off',
        }),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Password for student',
            'autocomplete': 'new-password',
        }),
    )
    
    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username and User.objects.filter(username=username).exists():
            raise forms.ValidationError('This username is already taken.')
        return username


class HomeworkForm(forms.ModelForm):
    class Meta:
        model = Homework
        fields = ('title', 'description', 'file', 'student_class')
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'Homework Title'}),
            'description': forms.Textarea(attrs={'placeholder': 'Description (Optional)', 'rows': 3}),
            'student_class': forms.Select(),
        }

    def __init__(self, *args, **kwargs):
        principal = kwargs.pop('principal', None)
        academic_year = kwargs.pop('academic_year', None)
        super().__init__(*args, **kwargs)
        if principal and academic_year:
            self.fields['student_class'].queryset = Class.objects.filter(
                principal=principal,
                academic_year=academic_year
            ).order_by('grade', 'section')


class StudentSubmissionForm(forms.ModelForm):
    class Meta:
        model = StudentSubmission
        fields = ('file', 'comment')
        widgets = {
            'comment': forms.Textarea(attrs={'placeholder': 'Add a comment (Optional)', 'rows': 2}),
        }


class TeacherNotificationForm(forms.ModelForm):
    class Meta:
        model = Notification
        fields = ('title', 'message', 'student_class')
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'Notification Title'}),
            'message': forms.Textarea(attrs={'placeholder': 'Notification message', 'rows': 4}),
            'student_class': forms.Select(),
        }


class PrincipalNotificationForm(forms.ModelForm):
    class Meta:
        model = Notification
        fields = ('title', 'message', 'target', 'student_class')
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'Notification Title'}),
            'message': forms.Textarea(attrs={'placeholder': 'Notification message', 'rows': 4}),
            'target': forms.Select(),
            'student_class': forms.Select(),
        }