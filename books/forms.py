from django import forms
from .models import User, Book, Category, Faculty, Specialization

class UserForm(forms.ModelForm):
    password = forms.CharField(
        label='Парол',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        required=False
    )
    
    class Meta:
        model = User
        fields = [
            'username', 'role', 'status', 'specialization', 'course_year',
            'avatar', 'phone', 'address', 'bio', 'birthday',
            'specialty', 'experience', 'degree', 
            'student_id', 'enrollment_year'
        ]
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'specialization': forms.Select(attrs={'class': 'form-control'}),
            'course_year': forms.Select(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'birthday': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '2000-01-01'
            }),
            'specialty': forms.TextInput(attrs={'class': 'form-control'}),
            'experience': forms.NumberInput(attrs={'class': 'form-control'}),
            'degree': forms.TextInput(attrs={'class': 'form-control'}),
            'student_id': forms.TextInput(attrs={'class': 'form-control'}),
            'enrollment_year': forms.NumberInput(attrs={'class': 'form-control'}),
            'avatar': forms.FileInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['specialization'].required = False
        self.fields['course_year'].required = False
        self.fields['birthday'].required = False
        self.fields['avatar'].required = False
        
        # Интихоби солҳои курс
        self.fields['course_year'].choices = [
            ('', 'Интихоб кунед'),
            (1, 'Курси 1'),
            (2, 'Курси 2'),
            (3, 'Курси 3'),
            (4, 'Курси 4'),
        ]


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ['title', 'author', 'category', 'specialization', 'description', 'year', 'pages', 'language']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'author': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'specialization': forms.Select(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'year': forms.NumberInput(attrs={'class': 'form-control'}),
            'pages': forms.NumberInput(attrs={'class': 'form-control'}),
            'language': forms.TextInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['description'].required = False
        self.fields['specialization'].required = False
        self.fields['language'].required = False


class FacultyForm(forms.ModelForm):
    """Форма барои идоракунии факултетҳо"""
    class Meta:
        model = Faculty
        fields = ['name', 'description', 'image']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
        }


class SpecializationForm(forms.ModelForm):
    """Форма барои идоракунии ихтисосҳо"""
    class Meta:
        model = Specialization
        fields = ['name', 'faculty', 'code', 'description', 'image']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'faculty': forms.Select(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Масалан: 230101'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description', 'image']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
        }


# ============================================
# ФОРМАҲОИ ИЛОВАГӢ
# ============================================

class BookAccessForm(forms.Form):
    """Форма барои додани дастрасӣ ба китоб"""
    user = forms.ModelChoiceField(
        queryset=User.objects.filter(role='student', status='active'),
        label='Донишҷӯ',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    book = forms.ModelChoiceField(
        queryset=Book.objects.all(),
        label='Китоб',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    access_type = forms.ChoiceField(
        choices=[('home', 'Дар хона'), ('zal', 'Дар толор')],
        label='Навъи дастрасӣ',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    duration_hours = forms.IntegerField(
        label='Давомнокӣ (соат)',
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    duration_days = forms.IntegerField(
        label='Давомнокӣ (рӯз)',
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    admin_notes = forms.CharField(
        label='Эзоҳи админ',
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        access_type = cleaned_data.get('access_type')
        duration_hours = cleaned_data.get('duration_hours')
        duration_days = cleaned_data.get('duration_days')
        
        if access_type == 'zal' and not duration_hours:
            self.add_error('duration_hours', 'Лутфан давомнокиро ворид кунед!')
        elif access_type == 'home' and not duration_days:
            self.add_error('duration_days', 'Лутфан давомнокиро ворид кунед!')
        
        return cleaned_data


class UserSearchForm(forms.Form):
    """Форма барои ҷустуҷӯи корбарон"""
    search = forms.CharField(
        label='Ҷустуҷӯ',
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ном, насаб, номи корбарӣ...'})
    )
    role = forms.ChoiceField(
        label='Нақш',
        required=False,
        choices=[('', 'Ҳама'), ('admin', 'Админ'), ('teacher', 'Омӯзгор'), ('student', 'Донишҷӯ')],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    status = forms.ChoiceField(
        label='Ҳолат',
        required=False,
        choices=[('', 'Ҳама'), ('active', 'Фаъол'), ('inactive', 'Ғайрифаъол'), ('blocked', 'Блокшуда')],
        widget=forms.Select(attrs={'class': 'form-control'})
    )


class BookSearchForm(forms.Form):
    """Форма барои ҷустуҷӯи китобҳо"""
    search = forms.CharField(
        label='Ҷустуҷӯ',
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ном ё муаллиф...'})
    )
    category = forms.ModelChoiceField(
        label='Категория',
        required=False,
        queryset=Category.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    specialization = forms.ModelChoiceField(
        label='Ихтисос',
        required=False,
        queryset=Specialization.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    year = forms.ChoiceField(
        label='Сол',
        required=False,
        choices=[],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        years = Book.objects.values_list('year', flat=True).distinct().order_by('-year')
        self.fields['year'].choices = [('', 'Ҳама')] + [(y, y) for y in years]