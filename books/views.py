from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.db.models import Count, Q, F
from django.core.paginator import Paginator
from django.utils import timezone
from datetime import timedelta, datetime
from django.http import FileResponse, Http404
from .models import User, Book, Faculty, Specialization, Category, BookRequest, AccessLog, VisitLog, BookAccess, BookAccessHistory

# ============================================
# САҲИФАҲОИ АСОСӢ
# ============================================

def home(request):
    latest_books = Book.objects.all().order_by('-created_at')[:12]
    popular_books = Book.objects.all().order_by('-views')[:6]
    teachers = User.objects.filter(role='teacher').order_by('?')[:4]
    categories = Category.objects.annotate(book_count=Count('book')).order_by('-book_count')[:6]
    random_books = Book.objects.all().order_by('?')[:4]
    
    context = {
        'random_books': random_books,
        'popular_books': popular_books,
        'teachers': teachers,
        'categories': categories,
        'total_books': Book.objects.count(),
        'total_students': User.objects.filter(role='student').count(),
        'total_teachers': User.objects.filter(role='teacher').count(),
        'total_categories': Category.objects.count(),
        'latest_books': latest_books,
    }
    return render(request, 'home.html', context)


def login_page(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user:
            if user.status == 'blocked':
                messages.error(request, '❌ Шумо блок карда шудаед!')
                return render(request, 'login.html')
            if user.status == 'inactive':
                messages.error(request, '❌ Ҳисоби шумо ғайрифаъол аст!')
                return render(request, 'login.html')
            
            login(request, user)
            VisitLog.objects.create(user=user)
            
            if user.role == 'admin':
                return redirect('admin_page')
            else:
                return redirect('student_books')
        else:
            messages.error(request, 'Номи корбарӣ ё парол нодуруст аст')
    
    return render(request, 'login.html')


def logout_page(request):
    if request.user.is_authenticated:
        last_visit = VisitLog.objects.filter(user=request.user, logout_at__isnull=True).last()
        if last_visit:
            last_visit.logout_at = timezone.now()
            duration = (last_visit.logout_at - last_visit.login_at).total_seconds()
            last_visit.session_duration = int(duration)
            last_visit.save()
    logout(request)
    return redirect('home')


@login_required
def profile_page(request):
    user_id = request.GET.get('user_id')
    if user_id and request.user.role == 'admin':
        # Агар админ бошад ва user_id дода шуда бошад
        user = get_object_or_404(User, id=user_id)
    else:
        user = request.user
    return render(request, 'profile.html', {'user': user})

@login_required
def profile_edit(request):
    if request.user.role != 'admin':
        messages.error(request, '❌ Шумо ба ин саҳифа дастрасӣ надоред!')
        return redirect('profile')
    
    user_id = request.GET.get('user_id')
    if not user_id:
        return redirect('admin_users')
    
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        user.first_name = request.POST.get('first_name', '')
        user.last_name = request.POST.get('last_name', '')
        user.email = request.POST.get('email', '')
        user.phone = request.POST.get('phone', '')
        user.address = request.POST.get('address', '')
        user.bio = request.POST.get('bio', '')
        user.birthday = request.POST.get('birthday', '')
        user.specialty = request.POST.get('specialty', '')
        user.experience = request.POST.get('experience', 0)
        user.degree = request.POST.get('degree', '')
        user.student_id = request.POST.get('student_id', '')
        user.enrollment_year = request.POST.get('enrollment_year', 2024)
        
        specialization_id = request.POST.get('specialization')
        if specialization_id:
            user.specialization_id = int(specialization_id)
        
        course_year = request.POST.get('course_year')
        if course_year:
            user.course_year = int(course_year)
        
        if 'avatar' in request.FILES:
            if user.avatar:
                user.avatar.delete()
            user.avatar = request.FILES['avatar']
        
        new_password = request.POST.get('new_password')
        if new_password:
            user.set_password(new_password)
            update_session_auth_hash(request, user)
        
        user.save()
        messages.success(request, f'✅ Маълумоти корбари {user.username} тағйир дода шуд!')
        return redirect('admin_users')
    
    specializations = Specialization.objects.all().select_related('faculty')
    return render(request, 'profile_edit.html', {
        'edit_user': user,
        'specializations': specializations,
        'is_admin': True
    })


def blocked_page(request):
    return render(request, 'blocked_page.html')


# ============================================
# САҲИФАҲОИ АДМИН
# ============================================

@login_required
def admin_page(request):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    context = {
        'students_count': User.objects.filter(role='student').count(),
        'teachers_count': User.objects.filter(role='teacher').count(),
        'books_count': Book.objects.count(),
        'faculties_count': Faculty.objects.count(),
        'specializations_count': Specialization.objects.count(),
        'categories_count': Category.objects.count(),
        'pending_requests_count': BookRequest.objects.filter(status='pending').count(),
        'books_with_file': Book.objects.exclude(file='').count(),
        'active_students': User.objects.filter(role='student', status='active').count(),
        'blocked_students': User.objects.filter(role='student', status='blocked').count(),
        'active_access_count': BookAccess.objects.filter(status='active', expires_at__gt=timezone.now()).count(),
    }
    return render(request, 'admin_page.html', context)


# ============================================
# ФАКУЛТЕТҲО
# ============================================

@login_required
def admin_faculties(request):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '')
        image = request.FILES.get('image')
        
        if name:
            faculty = Faculty.objects.create(name=name, description=description)
            if image:
                faculty.image = image
                faculty.save()
            messages.success(request, f'✅ Факултет "{name}" илова шуд!')
        else:
            messages.error(request, '❌ Номи факултетро ворид кунед!')
        return redirect('admin_faculties')
    
    faculties = Faculty.objects.annotate(
        specializations_count=Count('specializations')
    ).order_by('name')
    
    context = {
        'faculties': faculties,
        'total_faculties': faculties.count(),
    }
    return render(request, 'admin_faculties.html', context)


@login_required
def edit_faculty(request, pk):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    faculty = get_object_or_404(Faculty, id=pk)
    
    if request.method == 'POST':
        faculty.name = request.POST.get('name', faculty.name)
        faculty.description = request.POST.get('description', '')
        
        if 'remove_image' in request.POST:
            if faculty.image:
                faculty.image.delete()
                faculty.image = None
        elif 'image' in request.FILES:
            if faculty.image:
                faculty.image.delete()
            faculty.image = request.FILES['image']
        
        faculty.save()
        messages.success(request, f'✅ Факултет "{faculty.name}" тағйир дода шуд!')
        return redirect('admin_faculties')
    
    return render(request, 'edit_faculty.html', {'faculty': faculty})


@login_required
def delete_faculty(request, pk):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    faculty = get_object_or_404(Faculty, id=pk)
    
    if faculty.specializations.exists():
        messages.error(request, f'❌ Факултетро нест кардан мумкин нест, зеро ихтисосҳо дорад!')
        return redirect('admin_faculties')
    
    faculty.delete()
    messages.success(request, f'✅ Факултет нест карда шуд!')
    return redirect('admin_faculties')




@login_required
def admin_specializations(request):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        faculty_id = request.POST.get('faculty_id')
        code = request.POST.get('code', '')
        description = request.POST.get('description', '')
        
        if name and faculty_id:
            faculty = get_object_or_404(Faculty, id=faculty_id)
            specialization = Specialization.objects.create(
                name=name, faculty=faculty, code=code, description=description
            )
            messages.success(request, f'✅ Ихтисос "{name}" илова шуд!')
        else:
            messages.error(request, '❌ Номи ихтисос ва факултетро ворид кунед!')
        return redirect('admin_specializations')
    
    specializations = Specialization.objects.select_related('faculty').annotate(
        books_count=Count('book')
    ).order_by('faculty__name', 'name')
    
    faculties = Faculty.objects.all().order_by('name')
    
    context = {
        'specializations': specializations,
        'faculties': faculties,
        'total_specializations': specializations.count(),
    }
    return render(request, 'admin_specializations.html', context)


@login_required
def edit_specialization(request, pk):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    specialization = get_object_or_404(Specialization, id=pk)
    
    if request.method == 'POST':
        specialization.name = request.POST.get('name', specialization.name)
        specialization.faculty_id = request.POST.get('faculty_id')
        specialization.code = request.POST.get('code', '')
        specialization.description = request.POST.get('description', '')
        specialization.save()
        messages.success(request, f'✅ Ихтисос "{specialization.name}" тағйир дода шуд!')
        return redirect('admin_specializations')
    
    faculties = Faculty.objects.all().order_by('name')
    return render(request, 'edit_specialization.html', {
        'specialization': specialization,
        'faculties': faculties
    })


@login_required
def delete_specialization(request, pk):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    specialization = get_object_or_404(Specialization, id=pk)
    
    if specialization.book_set.exists():
        messages.error(request, f'❌ Ихтисосро нест кардан мумкин нест, зеро китобҳо дорад!')
        return redirect('admin_specializations')
    
    specialization.delete()
    messages.success(request, f'✅ Ихтисос нест карда шуд!')
    return redirect('admin_specializations')


# ============================================
# КАТЕГОРИЯҲО
# ============================================

@login_required
def admin_categories(request):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    categories = Category.objects.annotate(book_count=Count('book')).order_by('name')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        
        if name:
            category = Category.objects.create(name=name, description=description)
            if 'image' in request.FILES:
                category.image = request.FILES['image']
                category.save()
            messages.success(request, f'Категорияи {name} илова шуд!')
        else:
            messages.error(request, 'Номи категорияро ворид кунед!')
        return redirect('admin_categories')
    
    context = {
        'categories': categories,
        'total_categories': categories.count(),
    }
    return render(request, 'admin_categories.html', context)


@login_required
def edit_category(request, pk):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    category = get_object_or_404(Category, id=pk)
    
    if request.method == 'POST':
        category.name = request.POST.get('name', category.name)
        category.description = request.POST.get('description', '')
        
        if 'remove_image' in request.POST:
            if category.image:
                category.image.delete()
                category.image = None
        elif 'image' in request.FILES:
            if category.image:
                category.image.delete()
            category.image = request.FILES['image']
        
        category.save()
        messages.success(request, f'✅ Категорияи "{category.name}" тағйир дода шуд!')
        return redirect('admin_categories')
    
    return render(request, 'edit_category.html', {'category': category})


@login_required
def delete_category(request, pk):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    category = get_object_or_404(Category, id=pk)
    
    if category.book_set.exists():
        messages.error(request, f'❌ Категорияро нест кардан мумкин нест, зеро китобҳо дорад!')
        return redirect('admin_categories')
    
    category.delete()
    messages.success(request, f'✅ Категория нест карда шуд!')
    return redirect('admin_categories')


# ============================================
# КОРБАРОН
# ============================================

@login_required
def admin_users(request):
    """Идоракунии корбарон - барои админ"""
    if request.user.role != 'admin':
        messages.error(request, 'Шумо ба ин саҳифа дастрасӣ надоред!')
        return redirect('student_books')
    
    # ============================================
    # ИЛОВАИ КОРБАРИ НАВ (POST)
    # ============================================
    if request.method == 'POST' and 'add_user' in request.POST:
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        email = request.POST.get('email', '')
        role = request.POST.get('role', 'student')
        specialization_id = request.POST.get('specialization_id')
        course_year = request.POST.get('course_year')
        phone = request.POST.get('phone', '')
        address = request.POST.get('address', '')
        bio = request.POST.get('bio', '')
        birthday = request.POST.get('birthday', '')
        specialty = request.POST.get('specialty', '')
        experience = request.POST.get('experience', 0)
        degree = request.POST.get('degree', '')
        student_id = request.POST.get('student_id', '')
        enrollment_year = request.POST.get('enrollment_year', 2024)
        avatar = request.FILES.get('avatar')
        status = request.POST.get('status', 'active')
        
        # Валидатсия
        errors = []
        if not username:
            errors.append('Номи корбарӣ')
        if not password:
            errors.append('Парол')
        
        if errors:
            messages.error(request, f'Лутфан майдонҳои зеринро пур кунед: {", ".join(errors)}')
        elif User.objects.filter(username=username).exists():
            messages.error(request, f'Корбари "{username}" аллакай мавҷуд аст!')
        else:
            try:
                from django.contrib.auth.hashers import make_password
                
                # Эҷоди корбар
                user = User.objects.create(
                    username=username,
                    password=make_password(password),
                    first_name=first_name,
                    last_name=last_name,
                    email=email,
                    role=role,
                    status=status,
                    phone=phone,
                    address=address,
                    bio=bio,
                    birthday=birthday,
                )
                
                # Барои донишҷӯ
                if role == 'student':
                    if specialization_id:
                        user.specialization_id = int(specialization_id)
                    if course_year:
                        user.course_year = int(course_year)
                    user.student_id = student_id
                    user.enrollment_year = int(enrollment_year) if enrollment_year else 2024
                
                # Барои омӯзгор
                if role == 'teacher':
                    user.specialty = specialty
                    user.experience = int(experience) if experience else 0
                    user.degree = degree
                
                # Аватар
                if avatar:
                    user.avatar = avatar
                
                user.save()
                messages.success(request, f'✅ Корбари "{username}" бомуваффақият илова шуд!')
                
            except Exception as e:
                messages.error(request, f'❌ Хатогӣ ҳангоми иловаи корбар: {str(e)}')
        
        return redirect('admin_users')
    
    # ============================================
    # ФИЛТРҲО ВА НАМОИШИ КОРБАРОН (GET)
    # ============================================
    
    # Гирифтани параметрҳои фильтр
    search = request.GET.get('search', '')
    role_filter = request.GET.get('role', '')
    status_filter = request.GET.get('status', '')
    faculty_filter = request.GET.get('faculty', '')
    
    # Фильтр кардани корбарон
    users = User.objects.all().select_related('specialization__faculty')
    
    if search:
        users = users.filter(
            Q(username__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(email__icontains=search) |
            Q(phone__icontains=search) |
            Q(student_id__icontains=search)
        )
    
    if role_filter:
        users = users.filter(role=role_filter)
    
    if status_filter:
        users = users.filter(status=status_filter)
    
    if faculty_filter and faculty_filter.isdigit():
        users = users.filter(specialization__faculty_id=int(faculty_filter))
    
    # Pagination
    paginator = Paginator(users, 15)
    page_number = request.GET.get('page')
    page_users = paginator.get_page(page_number)
    
    # Статистика
    admins_count = User.objects.filter(role='admin').count()
    teachers_count = User.objects.filter(role='teacher').count()
    students_count = User.objects.filter(role='student').count()
    total_users = User.objects.count()
    
    # Рӯйхати ихтисосҳо барои форма
    specializations = Specialization.objects.select_related('faculty').all().order_by('faculty__name', 'name')
    
    # Барои ҳар ихтисос, матни нишондиҳандаро тайёр мекунем
    for spec in specializations:
        if spec.code:
            spec.display_name = f"{spec.code} - {spec.name} ({spec.faculty.name})"
        else:
            spec.display_name = f"{spec.name} ({spec.faculty.name})"
    
    # Рӯйхати факултетҳо барои фильтр
    faculties = Faculty.objects.all().order_by('name')
    
    context = {
        'users': page_users,
        'total_users': total_users,
        'admins_count': admins_count,
        'teachers_count': teachers_count,
        'students_count': students_count,
        'specializations': specializations,
        'faculties': faculties,
        'search': search,
        'role_filter': role_filter,
        'status_filter': status_filter,
        'faculty_filter': faculty_filter,
    }
    return render(request, 'admin_users.html', context)


@login_required
def edit_user(request, pk):
    """Таҳрири корбар"""
    if request.user.role != 'admin' and request.user.id != pk:
        messages.error(request, '❌ Шумо ба ин саҳифа дастрасӣ надоред!')
        return redirect('home')
    
    user = get_object_or_404(User, id=pk)
    specializations = Specialization.objects.select_related('faculty').all().order_by('faculty__name', 'name')
    
    # Барои ҳар ихтисос, матни нишондиҳандаро тайёр мекунем
    for spec in specializations:
        if spec.code:
            spec.display_name = f"{spec.code} - {spec.name} ({spec.faculty.name})"
        else:
            spec.display_name = f"{spec.name} ({spec.faculty.name})"
    
    if request.method == 'POST':
        # Маълумоти асосӣ
        user.username = request.POST.get('username', user.username)
        user.first_name = request.POST.get('first_name', '')
        user.last_name = request.POST.get('last_name', '')
        user.email = request.POST.get('email', '')
        user.role = request.POST.get('role', user.role)
        user.status = request.POST.get('status', user.status)
        user.phone = request.POST.get('phone', '')
        user.address = request.POST.get('address', '')
        user.bio = request.POST.get('bio', '')
        user.birthday = request.POST.get('birthday', '')
        
        # Барои омӯзгор
        if user.role == 'teacher':
            user.specialty = request.POST.get('specialty', '')
            user.experience = int(request.POST.get('experience', 0))
            user.degree = request.POST.get('degree', '')
        
        # Барои донишҷӯ
        if user.role == 'student':
            specialization_id = request.POST.get('specialization_id')
            if specialization_id:
                user.specialization_id = int(specialization_id)
            else:
                user.specialization = None
            
            course_year = request.POST.get('course_year')
            if course_year:
                user.course_year = int(course_year)
            else:
                user.course_year = None
            
            user.student_id = request.POST.get('student_id', '')
            user.enrollment_year = int(request.POST.get('enrollment_year', 2024))
        
        # Аватар
        if 'remove_avatar' in request.POST:
            if user.avatar:
                user.avatar.delete()
                user.avatar = None
        elif 'avatar' in request.FILES:
            if user.avatar:
                user.avatar.delete()
            user.avatar = request.FILES['avatar']
        
        # Пароли нав
        new_password = request.POST.get('new_password')
        if new_password:
            from django.contrib.auth.hashers import make_password
            user.password = make_password(new_password)
            update_session_auth_hash(request, user)
        
        user.save()
        messages.success(request, f'✅ Маълумоти корбари {user.username} бомуваффақият тағйир дода шуд!')
        return redirect('admin_users' if request.user.role == 'admin' else 'profile')
    
    context = {
        'edit_user': user,
        'specializations': specializations,
    }
    return render(request, 'edit_user.html', context)


@login_required
def delete_user(request, pk):
    """Нест кардани корбар"""
    if request.user.role != 'admin':
        messages.error(request, 'Шумо ба ин саҳифа дастрасӣ надоред!')
        return redirect('student_books')
    
    user = get_object_or_404(User, id=pk)
    
    # Пешгирӣ аз нест кардани худи админ
    if request.user.id == user.id:
        messages.error(request, 'Шумо наметавонед худатонро нест кунед!')
        return redirect('admin_users')
    
    if request.method == 'POST':
        username = user.username
        user.delete()
        messages.success(request, f'✅ Корбари "{username}" бомуваффақият нест карда шуд!')
        return redirect('admin_users')
    
    return render(request, 'confirm_delete_user.html', {'user': user})


# ============================================
# КИТОБҲО
# ============================================

@login_required
def admin_books(request):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    books = Book.objects.all().order_by('-id')
    categories = Category.objects.all()
    specializations = Specialization.objects.all().select_related('faculty')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        author = request.POST.get('author')
        category_id = request.POST.get('category')
        specialization_id = request.POST.get('specialization')
        year = request.POST.get('year', 2024)
        description = request.POST.get('description', '')
        pages = request.POST.get('pages', 0)
        language = request.POST.get('language', 'Тоҷикӣ')
        
        if title and author and category_id:
            try:
                book = Book.objects.create(
                    title=title, author=author,
                    category_id=int(category_id),
                    year=int(year), description=description,
                    pages=int(pages), language=language
                )
                if specialization_id:
                    book.specialization_id = int(specialization_id)
                if 'image' in request.FILES:
                    book.image = request.FILES['image']
                if 'file' in request.FILES:
                    book.file = request.FILES['file']
                book.save()
                messages.success(request, f'✅ Китоби "{title}" илова шуд!')
            except Exception as e:
                messages.error(request, f'❌ Хатогӣ: {str(e)}')
        else:
            messages.error(request, '❌ Ном, муаллиф ва категория ҳатмианд!')
        return redirect('admin_books')
    
    search = request.GET.get('search', '')
    category_filter = request.GET.get('category', '')
    specialization_filter = request.GET.get('specialization', '')
    year_filter = request.GET.get('year', '')
    
    if search:
        books = books.filter(Q(title__icontains=search) | Q(author__icontains=search))
    if category_filter and category_filter.isdigit():
        books = books.filter(category_id=int(category_filter))
    if specialization_filter and specialization_filter.isdigit():
        books = books.filter(specialization_id=int(specialization_filter))
    if year_filter and year_filter.isdigit():
        books = books.filter(year=int(year_filter))
    
    years = Book.objects.values_list('year', flat=True).distinct().order_by('-year')
    
    paginator = Paginator(books, 10)
    page_number = request.GET.get('page')
    page_books = paginator.get_page(page_number)
    
    context = {
        'books': page_books,
        'categories': categories,
        'specializations': specializations,
        'total_books': books.count(),
        'books_with_file': Book.objects.exclude(file='').count(),
        'years': years,
        'search': search,
        'category_filter': category_filter,
        'specialization_filter': specialization_filter,
        'year_filter': year_filter,
    }
    return render(request, 'admin_books.html', context)


@login_required
def edit_book(request, pk):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    book = get_object_or_404(Book, id=pk)
    categories = Category.objects.all()
    specializations = Specialization.objects.all().select_related('faculty')
    
    if request.method == 'POST':
        book.title = request.POST.get('title', book.title)
        book.author = request.POST.get('author', book.author)
        book.year = request.POST.get('year', book.year)
        book.pages = request.POST.get('pages', 0)
        book.language = request.POST.get('language', 'Тоҷикӣ')
        book.description = request.POST.get('description', '')
        
        if request.POST.get('category'):
            book.category_id = int(request.POST.get('category'))
        if request.POST.get('specialization'):
            book.specialization_id = int(request.POST.get('specialization'))
        
        if 'remove_image' in request.POST and book.image:
            book.image.delete()
            book.image = None
        elif 'image' in request.FILES:
            if book.image:
                book.image.delete()
            book.image = request.FILES['image']
        
        if 'remove_file' in request.POST and book.file:
            book.file.delete()
            book.file = None
        elif 'file' in request.FILES:
            if book.file:
                book.file.delete()
            book.file = request.FILES['file']
        
        book.save()
        messages.success(request, f'✅ Китоби "{book.title}" тағйир дода шуд!')
        return redirect('admin_books')
    
    context = {
        'edit_book': book,
        'categories': categories,
        'specializations': specializations,
    }
    return render(request, 'edit_book.html', context)


@login_required
def delete_book(request, pk):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    book = get_object_or_404(Book, id=pk)
    title = book.title
    book.delete()
    messages.success(request, f'Китоби {title} нест карда шуд!')
    return redirect('admin_books')


# ============================================
# ДАСТРАСӢ
# ============================================

@login_required
def admin_give_access(request):
    if request.user.role != 'admin':
        messages.error(request, '❌ Шумо ба ин саҳифа дастрасӣ надоред!')
        return redirect('student_books')
    
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        book_id = request.POST.get('book_id')
        access_type = request.POST.get('access_type', 'home')
        
        if access_type == 'zal':
            duration_value = int(request.POST.get('duration_hours', 2))
            duration_unit = 'hours'
        else:
            duration_value = int(request.POST.get('duration_days', 2))
            duration_unit = 'days'
        
        admin_notes = request.POST.get('admin_notes', '')
        
        user = get_object_or_404(User, id=user_id)
        book = get_object_or_404(Book, id=book_id)
        
        if BookAccess.objects.filter(user=user, book=book, status='active', expires_at__gt=timezone.now()).exists():
            messages.warning(request, f'⚠️ Корбар {user.username} аллакай ба ин китоб дастрасӣ дорад!')
            return redirect('admin_give_access')
        
        if duration_unit == 'hours':
            expires_at = timezone.now() + timedelta(hours=duration_value)
        else:
            expires_at = timezone.now() + timedelta(days=duration_value)
        
        BookAccess.objects.create(
            user=user, book=book, access_type=access_type,
            duration_value=duration_value, duration_unit=duration_unit,
            expires_at=expires_at, admin_notes=admin_notes,
            used_by_admin=request.user, status='active'
        )
        
        messages.success(request, f'✅ Дастрасӣ ба китоби "{book.title}" барои {user.username} дода шуд!')
        return redirect('admin_give_access')
    
    search_user = request.GET.get('search_user', '')
    search_book = request.GET.get('search_book', '')
    
    users = User.objects.filter(role='student', status='active')
    if search_user:
        users = users.filter(Q(username__icontains=search_user) | Q(first_name__icontains=search_user))
    
    books = Book.objects.all()
    if search_book:
        books = books.filter(Q(title__icontains=search_book) | Q(author__icontains=search_book))
    
    return render(request, 'admin_give_access.html', {
        'users': users.order_by('username'),
        'books': books.order_by('title'),
        'hour_options': [{'value': i, 'label': f'{i} соат'} for i in [1, 2, 3, 4, 6, 8, 12]],
        'day_options': [{'value': i, 'label': f'{i} рӯз'} for i in [1, 2, 3, 5, 7, 14, 30]],
        'search_user': search_user, 'search_book': search_book,
    })

@login_required
def admin_access_list(request):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    accesses = BookAccess.objects.all().order_by('-given_at')
    
    user_filter = request.GET.get('user', '')
    book_filter = request.GET.get('book', '')
    
    if user_filter:
        accesses = accesses.filter(user__username__icontains=user_filter)
    if book_filter:
        accesses = accesses.filter(book__title__icontains=book_filter)
    
    for acc in accesses:
        if acc.status == 'active' and acc.expires_at < timezone.now():
            acc.status = 'expired'
            acc.save()
    
    context = {
        'requests': accesses,
        'user_filter': user_filter,
        'book_filter': book_filter,
        'total_count': accesses.count(),
        'active_count': accesses.filter(status='active', expires_at__gt=timezone.now()).count(),
        'expired_count': accesses.filter(status='expired').count(),
    }
    return render(request, 'admin_access_list.html', context)


@login_required
def revoke_access(request, request_id):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    access = get_object_or_404(BookAccess, id=request_id)
    
    if request.method == 'POST':
        access.status = 'expired'
        access.save()
        messages.success(request, f'❌ Дастрасӣ бекор карда шуд!')
        return redirect('admin_access_list')
    
    return render(request, 'admin_revoke_access.html', {'access': access})


@login_required
def admin_access_history(request):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    accesses = BookAccess.objects.all().order_by('-given_at')
    
    user_filter = request.GET.get('user', '')
    book_filter = request.GET.get('book', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    if user_filter:
        accesses = accesses.filter(user__username__icontains=user_filter)
    if book_filter:
        accesses = accesses.filter(book__title__icontains=book_filter)
    if date_from:
        try:
            from_date = datetime.strptime(date_from, '%Y-%m-%d')
            accesses = accesses.filter(given_at__gte=from_date)
        except:
            pass
    if date_to:
        try:
            to_date = datetime.strptime(date_to, '%Y-%m-%d')
            accesses = accesses.filter(given_at__lte=to_date)
        except:
            pass
    
    paginator = Paginator(accesses, 20)
    page_number = request.GET.get('page')
    page_accesses = paginator.get_page(page_number)
    
    context = {
        'accesses': page_accesses,
        'user_filter': user_filter,
        'book_filter': book_filter,
        'date_from': date_from,
        'date_to': date_to,
        'total_count': accesses.count(),
        'active_count': accesses.filter(status='active', expires_at__gt=timezone.now()).count(),
        'expired_count': accesses.filter(status='expired').count(),
    }
    return render(request, 'admin_access_history.html', context)


@login_required
def admin_visit_history(request):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    visit_logs = VisitLog.objects.all().order_by('-login_at')
    
    student_filter = request.GET.get('student', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    if student_filter:
        visit_logs = visit_logs.filter(user__username__icontains=student_filter)
    if date_from:
        try:
            from_date = datetime.strptime(date_from, '%Y-%m-%d')
            visit_logs = visit_logs.filter(login_at__gte=from_date)
        except:
            pass
    if date_to:
        try:
            to_date = datetime.strptime(date_to, '%Y-%m-%d')
            visit_logs = visit_logs.filter(login_at__lte=to_date)
        except:
            pass
    
    paginator = Paginator(visit_logs, 20)
    page_number = request.GET.get('page')
    page_logs = paginator.get_page(page_number)
    
    today = timezone.now().date()
    today_visits = visit_logs.filter(login_at__date=today).count()
    active_sessions = VisitLog.objects.filter(logout_at__isnull=True).count()
    
    context = {
        'visit_logs': page_logs,
        'total_visits': visit_logs.count(),
        'today_visits': today_visits,
        'active_sessions': active_sessions,
        'student_filter': student_filter,
        'date_from': date_from,
        'date_to': date_to,
    }
    return render(request, 'admin_visit_history.html', context)


@login_required
def admin_statistics(request):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    # Гирифтани параметрҳои филтр
    faculty_filter = request.GET.get('faculty', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    # Филтр аз рӯи факултет
    students = User.objects.filter(role='student')
    if faculty_filter:
        students = students.filter(specialization__faculty_id=faculty_filter)
    
    # Табдил додани санаҳо
    from_date = None
    to_date = None
    if date_from:
        try:
            from_date = datetime.strptime(date_from, '%Y-%m-%d')
        except:
            pass
    if date_to:
        try:
            to_date = datetime.strptime(date_to, '%Y-%m-%d')
        except:
            pass
    
    # Статистикаи асосӣ
    total_students = students.count()
    total_teachers = User.objects.filter(role='teacher').count()
    total_books = Book.objects.count()
    total_access = AccessLog.objects.count()
    total_visits = VisitLog.objects.count()
    total_read = BookAccessHistory.objects.count()
    
    # Дар 30 рӯзи охир
    last_30_days = timezone.now() - timedelta(days=30)
    recent_access = AccessLog.objects.filter(access_given_at__gte=last_30_days).count()
    recent_visits = VisitLog.objects.filter(login_at__gte=last_30_days).count()
    recent_read = BookAccessHistory.objects.filter(accessed_at__gte=last_30_days).count()
    
    # Донишҷӯёни фаъол
    active_students = students.filter(visitlog__login_at__gte=last_30_days).distinct().count()
    
    # Китобҳои бештар хондашуда
    top_books = Book.objects.annotate(
        read_count=Count('access_history')
    ).order_by('-read_count')[:10]
    
    # Китобҳои камтар хондашуда
    bottom_books = Book.objects.annotate(
        read_count=Count('access_history')
    ).filter(read_count=0)[:10]
    
    # Рафтуомади рӯзона (охирин 7 рӯз) - бо филтри факултет
    daily_visits = []
    weekly_access = []
    weekly_read = []
    
    for i in range(7):
        day = timezone.now() - timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0)
        day_end = day.replace(hour=23, minute=59, second=59)
        
        # Филтр бо факултет
        if faculty_filter:
            visit_count = VisitLog.objects.filter(
                login_at__range=[day_start, day_end],
                user__specialization__faculty_id=faculty_filter
            ).count()
            
            access_count = AccessLog.objects.filter(
                access_given_at__range=[day_start, day_end],
                user__specialization__faculty_id=faculty_filter
            ).count()
            
            read_count = BookAccessHistory.objects.filter(
                accessed_at__range=[day_start, day_end],
                user__specialization__faculty_id=faculty_filter
            ).count()
        else:
            visit_count = VisitLog.objects.filter(login_at__range=[day_start, day_end]).count()
            access_count = AccessLog.objects.filter(access_given_at__range=[day_start, day_end]).count()
            read_count = BookAccessHistory.objects.filter(accessed_at__range=[day_start, day_end]).count()
        
        daily_visits.append({'date': day.strftime('%d.%m'), 'count': visit_count})
        weekly_access.append({'date': day.strftime('%d.%m'), 'count': access_count})
        weekly_read.append({'date': day.strftime('%d.%m'), 'count': read_count})
    
    # Рӯйхати факултетҳо барои филтр
    faculties = Faculty.objects.all().order_by('name')
    selected_faculty = None
    if faculty_filter:
        try:
            selected_faculty = Faculty.objects.get(id=faculty_filter)
        except:
            pass
    
    context = {
        'total_students': total_students,
        'total_teachers': total_teachers,
        'total_books': total_books,
        'total_access': total_access,
        'total_visits': total_visits,
        'total_read': total_read,
        'recent_access': recent_access,
        'recent_visits': recent_visits,
        'recent_read': recent_read,
        'active_students': active_students,
        'top_books': top_books,
        'bottom_books': bottom_books,
        'daily_visits': daily_visits,
        'weekly_access': weekly_access,
        'weekly_read': weekly_read,
        'faculties': faculties,
        'faculty_filter': faculty_filter,
        'selected_faculty': selected_faculty,
        'date_from': date_from,
        'date_to': date_to,
    }
    return render(request, 'admin_statistics.html', context)

@login_required
def admin_block_students(request):
    if request.user.role != 'admin':
        messages.error(request, '❌ Шумо ба ин саҳифа дастрасӣ надоред!')
        return redirect('student_books')
    
    students = User.objects.filter(role='student').order_by('-date_joined')
    
    status_filter = request.GET.get('status', '')
    if status_filter:
        students = students.filter(status=status_filter)
    
    search = request.GET.get('search', '')
    if search:
        students = students.filter(
            Q(username__icontains=search) | 
            Q(first_name__icontains=search) | 
            Q(last_name__icontains=search) |
            Q(student_id__icontains=search)
        )
    
    if request.method == 'POST':
        student_id = request.POST.get('student_id')
        action = request.POST.get('action')
        
        try:
            student = User.objects.get(id=student_id, role='student')
            if action == 'block':
                student.status = 'blocked'
                student.save()
                messages.success(request, f'✅ Донишҷӯ {student.username} блок карда шуд!')
            elif action == 'unblock':
                student.status = 'active'
                student.save()
                messages.success(request, f'✅ Донишҷӯ {student.username} аз блок озод карда шуд!')
        except User.DoesNotExist:
            messages.error(request, '❌ Донишҷӯ ёфт нашуд!')
        
        return redirect('admin_block_students')
    
    context = {
        'students': students,
        'total_count': students.count(),
        'active_count': students.filter(status='active').count(),
        'blocked_count': students.filter(status='blocked').count(),
        'search': search,
        'status_filter': status_filter,
    }
    return render(request, 'admin_block_students.html', context)


@login_required
def admin_students_list(request):
    if request.user.role != 'admin':
        messages.error(request, '❌ Шумо ба ин саҳифа дастрасӣ надоред!')
        return redirect('student_books')
    
    students = User.objects.filter(role='student').order_by('-date_joined')
    
    status_filter = request.GET.get('status', '')
    if status_filter:
        students = students.filter(status=status_filter)
    
    search = request.GET.get('search', '')
    if search:
        students = students.filter(
            Q(username__icontains=search) | 
            Q(first_name__icontains=search) | 
            Q(last_name__icontains=search) |
            Q(email__icontains=search) |
            Q(phone__icontains=search) |
            Q(student_id__icontains=search)
        )
    
    paginator = Paginator(students, 20)
    page_number = request.GET.get('page')
    page_students = paginator.get_page(page_number)
    
    context = {
        'students': page_students,
        'total_count': students.count(),
        'active_count': students.filter(status='active').count(),
        'blocked_count': students.filter(status='blocked').count(),
        'search': search,
        'status_filter': status_filter,
    }
    return render(request, 'admin_students_list.html', context)


@login_required
def unblock_user(request, user_id):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    user = get_object_or_404(User, id=user_id, role='student')
    
    if user.status == 'blocked':
        user.status = 'active'
        user.save()
        messages.success(request, f'✅ Корбари {user.username} аз блок озод карда шуд!')
    else:
        messages.info(request, f'ℹ️ Корбари {user.username} блок нест!')
    
    return redirect('admin_block_students')


# ============================================
# САҲИФАҲОИ ДОНИШҶӮ
# ============================================

@login_required
def student_book_list(request):
    if request.user.role == 'admin':
        return redirect('admin_page')
    
    if request.user.status == 'blocked':
        return render(request, 'blocked_page.html')
    
    active_accesses = BookAccess.objects.filter(
        user=request.user, status='active', expires_at__gt=timezone.now()
    ).select_related('book', 'book__category')
    
    if not active_accesses.exists():
        books = Book.objects.none()
    else:
        accessible_book_ids = [acc.book_id for acc in active_accesses]
        books = Book.objects.filter(id__in=accessible_book_ids).order_by('-id')
        access_dict = {acc.book_id: acc for acc in active_accesses}
        for book in books:
            book.has_access = True
            book.user_access = access_dict.get(book.id)
    
    search = request.GET.get('search', '')
    category_id = request.GET.get('category', '')
    
    if search:
        books = books.filter(Q(title__icontains=search) | Q(author__icontains=search))
    if category_id and category_id.isdigit():
        books = books.filter(category_id=int(category_id))
    
    paginator = Paginator(books, 9)
    page_number = request.GET.get('page')
    page_books = paginator.get_page(page_number)
    
    return render(request, 'student_books.html', {
        'books': page_books,
        'categories': Category.objects.all(),
        'search': search,
        'selected_category': int(category_id) if category_id and category_id.isdigit() else None,
    })


@login_required
def all_books(request):
    books = Book.objects.all().order_by('-id')
    
    if request.user.role != 'admin':
        active_accesses = BookAccess.objects.filter(
            user=request.user, status='active', expires_at__gt=timezone.now()
        ).select_related('book')
        active_book_ids = [acc.book_id for acc in active_accesses]
        for book in books:
            book.has_access = book.id in active_book_ids
            if book.has_access:
                book.user_access = next((acc for acc in active_accesses if acc.book_id == book.id), None)
    else:
        for book in books:
            book.has_access = True
    
    search = request.GET.get('search', '')
    category_id = request.GET.get('category', '')
    
    if search:
        books = books.filter(Q(title__icontains=search) | Q(author__icontains=search))
    if category_id:
        books = books.filter(category_id=category_id)
    
    paginator = Paginator(books, 12)
    page_number = request.GET.get('page')
    page_books = paginator.get_page(page_number)
    
    context = {
        'books': page_books,
        'categories': Category.objects.all(),
        'search': search,
        'selected_category': int(category_id) if category_id else None,
        'total_books': books.count(),
    }
    return render(request, 'all_books.html', context)


@login_required
def book_detail(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    
    if request.user.role == 'admin':
        book.has_access = True
    else:
        active_access = BookAccess.objects.filter(
            user=request.user, book=book, status='active', expires_at__gt=timezone.now()
        ).first()
        book.has_access = active_access is not None
        book.user_access = active_access
    
    related_books = Book.objects.filter(category=book.category).exclude(id=book.id)[:4]
    
    return render(request, 'book_detail.html', {'book': book, 'related_books': related_books})


@login_required
def read_book_with_access(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    
    if request.user.status == 'blocked':
        return render(request, 'blocked_page.html')
    
    if request.user.role == 'admin':
        Book.objects.filter(id=book.id).update(views=F('views') + 1)
        return render(request, 'read_book.html', {
            'book': book, 'has_access': True,
            'time_remaining': None, 'access_type': 'Админ', 'expires_at': None
        })
    
    for access in BookAccess.objects.filter(user=request.user, book=book):
        access.expire()
    
    active_access = BookAccess.objects.filter(
        user=request.user, book=book, status='active', expires_at__gt=timezone.now()
    ).order_by('-expires_at').first()
    
    if active_access:
        BookAccessHistory.objects.create(user=request.user, book=book, access=active_access)
        Book.objects.filter(id=book.id).update(views=F('views') + 1)
        return render(request, 'read_book.html', {
            'book': book, 'has_access': True,
            'time_remaining': active_access.time_remaining(),
            'access_type': active_access.get_access_type_display(),
            'expires_at': active_access.expires_at
        })
    
    return render(request, 'book_no_access.html', {'book': book, 'has_access': False})


@login_required
def serve_book_pdf(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    
    if request.user.role != 'admin':
        access = BookAccess.objects.filter(
            user=request.user, book=book, status='active', expires_at__gt=timezone.now()
        ).exists()
        if not access:
            raise Http404("Access denied")
    
    if not book.file:
        raise Http404("Файл ёфт нашуд")
    
    response = FileResponse(book.file.open(), content_type='application/pdf')
    response['Content-Disposition'] = 'inline; filename="book.pdf"'
    return response


@login_required
def my_access(request):
    if request.user.role == 'admin':
        return redirect('admin_access_list')
    
    accesses = BookAccess.objects.filter(user=request.user).order_by('-given_at')
    
    active_accesses = [a for a in accesses if a.is_active()]
    expired_accesses = [a for a in accesses if not a.is_active()]
    
    return render(request, 'my_access.html', {
        'active_accesses': active_accesses,
        'expired_accesses': expired_accesses,
        'active_count': len(active_accesses),
        'expired_count': len(expired_accesses),
        'total_count': len(accesses),
    })


# ============================================
# ФУНКСИЯҲОИ ИЛОВАГӢ (add_*)
# ============================================

@login_required
def add_user(request):
    return redirect('admin_users')


@login_required
def add_book(request):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        author = request.POST.get('author')
        category_id = request.POST.get('category')
        specialization_id = request.POST.get('specialization')
        year = request.POST.get('year', 2024)
        description = request.POST.get('description', '')
        pages = request.POST.get('pages', 0)
        language = request.POST.get('language', 'Тоҷикӣ')
        
        if title and author and category_id:
            try:
                book = Book.objects.create(
                    title=title, author=author,
                    category_id=int(category_id),
                    year=int(year), description=description,
                    pages=int(pages), language=language
                )
                if specialization_id:
                    book.specialization_id = int(specialization_id)
                if 'image' in request.FILES:
                    book.image = request.FILES['image']
                if 'file' in request.FILES:
                    book.file = request.FILES['file']
                book.save()
                messages.success(request, f'✅ Китоби "{title}" илова шуд!')
            except Exception as e:
                messages.error(request, f'❌ Хатогӣ: {str(e)}')
        else:
            messages.error(request, '❌ Ном, муаллиф ва категория ҳатмианд!')
        
        return redirect('admin_books')
    
    return redirect('admin_books')


@login_required
def add_category(request):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        
        if name and name.strip():
            try:
                category = Category.objects.create(name=name.strip(), description=description)
                messages.success(request, f'✅ Категорияи "{name}" илова шуд!')
            except Exception as e:
                messages.error(request, f'❌ Хатогӣ: {str(e)}')
        else:
            messages.error(request, '❌ Номи категорияро ворид кунед!')
    
    return redirect('admin_categories')


@login_required
def teacher_detail(request, pk):
    """Саҳифаи муфассали омӯзгор барои ҳамаи корбарон"""
    teacher = get_object_or_404(User, id=pk, role='teacher')
    
    # Омори иловагӣ
    from django.db.models import Count, Q
    from .models import BookAccess, BookAccessHistory
    
    # Шумораи китобҳои хондашуда (агар лозим бошад)
    books_read_count = BookAccessHistory.objects.filter(user=teacher).count()
    
    # Шумораи дастрасиҳои додашуда (агар лозим бошад)
    accesses_given = BookAccess.objects.filter(used_by_admin=teacher).count()
    
    context = {
        'teacher': teacher,
        'books_read_count': books_read_count,
        'accesses_given': accesses_given,
    }
    return render(request, 'teacher_detail.html', context)