from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.db.models import Count, Q
from django.core.paginator import Paginator
from django.utils import timezone
from datetime import timedelta, datetime
from .models import User, Book, Course, Category, BookRequest, AccessLog, VisitLog, BookAccess, BookAccessHistory


def home(request):
    latest_books = Book.objects.all().order_by('-created_at')[:12]
    popular_books = Book.objects.all().order_by('-views')[:6]
    teachers = User.objects.filter(role='teacher').order_by('?')[:4]
    categories = Category.objects.annotate(book_count=Count('book')).order_by('-book_count')[:6]
    
    total_books = Book.objects.count()
    total_students = User.objects.filter(role='student').count()
    total_teachers = User.objects.filter(role='teacher').count()
    total_categories = Category.objects.count()
    
    context = {
        'latest_books': latest_books,
        'popular_books': popular_books,
        'teachers': teachers,
        'categories': categories,
        'total_books': total_books,
        'total_students': total_students,
        'total_teachers': total_teachers,
        'total_categories': total_categories,
    }
    return render(request, 'home.html', context)


def login_page(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user:
            if user.status == 'blocked':
                messages.error(request, '❌ Шумо блок карда шудаед! Барои дастрасӣ ба администратор муроҷиат кунед.')
                return render(request, 'login.html', {'error': 'Шумо блок карда шудаед!'})
            
            if user.status == 'inactive':
                messages.error(request, '❌ Ҳисоби шумо ғайрифаъол аст! Барои дастрасӣ ба администратор муроҷиат кунед.')
                return render(request, 'login.html', {'error': 'Ҳисоби шумо ғайрифаъол аст!'})
            
            login(request, user)
            VisitLog.objects.create(user=user)
            
            if user.role == 'admin':
                return redirect('admin_page')
            else:
                # ИСЛОҲ: student_books (на student_book_list)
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
    return render(request, 'profile.html', {'user': request.user})


@login_required
def profile_edit(request):
    if request.user.role != 'admin':
        messages.error(request, '❌ Шумо ба ин саҳифа дастрасӣ надоред! Ин саҳифа танҳо барои админ аст.')
        return redirect('profile')
    
    user_id = request.GET.get('user_id')
    if not user_id:
        return redirect('admin_users')
    
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        messages.error(request, '❌ Корбар ёфт нашуд!')
        return redirect('admin_users')
    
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
        
        course_id = request.POST.get('course')
        if course_id and course_id.isdigit():
            user.course_id = int(course_id)
        
        if 'avatar' in request.FILES:
            if user.avatar:
                user.avatar.delete()
            user.avatar = request.FILES['avatar']
        
        new_password = request.POST.get('new_password')
        if new_password:
            user.set_password(new_password)
            update_session_auth_hash(request, user)
        
        user.save()
        messages.success(request, f'✅ Маълумоти корбари {user.username} бомуваффақият тағйир дода шуд!')
        return redirect('admin_users')
    
    courses = Course.objects.all()
    return render(request, 'profile_edit.html', {
        'edit_user': user,
        'courses': courses,
        'is_admin': True
    })


@login_required
def admin_page(request):
    if request.user.role != 'admin':
        return redirect('student_book_list')
    
    context = {
        'students_count': User.objects.filter(role='student').count(),
        'teachers_count': User.objects.filter(role='teacher').count(),
        'books_count': Book.objects.count(),
        'courses_count': Course.objects.count(),
        'categories_count': Category.objects.count(),
        'pending_requests_count': BookRequest.objects.filter(status='pending').count(),
    }
    return render(request, 'admin_page.html', context)


@login_required
def admin_users(request):
    if request.user.role != 'admin':
        return redirect('student_book_list')
    
    users = User.objects.all().order_by('-date_joined')
    courses = Course.objects.all()
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        role = request.POST.get('role', 'student')
        course_id = request.POST.get('course')
        
        phone = request.POST.get('phone', '')
        address = request.POST.get('address', '')
        bio = request.POST.get('bio', '')
        birthday = request.POST.get('birthday', '')
        specialty = request.POST.get('specialty', '')
        experience = request.POST.get('experience', 0)
        degree = request.POST.get('degree', '')
        student_id = request.POST.get('student_id', '')
        enrollment_year = request.POST.get('enrollment_year', 2024)
        
        if username and password:
            if not User.objects.filter(username=username).exists():
                user = User.objects.create_user(
                    username=username, 
                    password=password, 
                    role=role,
                    phone=phone,
                    address=address,
                    bio=bio,
                    birthday=birthday,
                    specialty=specialty,
                    experience=experience,
                    degree=degree,
                    student_id=student_id,
                    enrollment_year=enrollment_year
                )
                
                if course_id and course_id.isdigit():
                    user.course_id = int(course_id)
                
                if 'avatar' in request.FILES:
                    user.avatar = request.FILES['avatar']
                
                user.save()
                messages.success(request, f'Корбари {username} сохта шуд!')
            else:
                messages.error(request, f'Корбари {username} аллакай вуҷуд дорад!')
        else:
            messages.error(request, 'Номи корбарӣ ва парол ҳатмианд!')
        return redirect('admin_users')
    
    context = {
        'users': users,
        'courses': courses,
        'total_users': users.count(),
        'students_count': users.filter(role='student').count(),
        'teachers_count': users.filter(role='teacher').count(),
        'admins_count': users.filter(role='admin').count(),
    }
    return render(request, 'admin_users.html', context)


@login_required
def admin_books(request):
    if request.user.role != 'admin':
        return redirect('student_book_list')
    
    books = Book.objects.all().order_by('-id')
    categories = Category.objects.all()
    courses = Course.objects.all()
    
    if request.method == 'POST':
        title = request.POST.get('title')
        author = request.POST.get('author')
        category_id = request.POST.get('category')
        course_id = request.POST.get('course')
        year = request.POST.get('year', 2024)
        description = request.POST.get('description', '')
        pages = request.POST.get('pages', 0)
        language = request.POST.get('language', 'Тоҷикӣ')
        
        if title and author and category_id and course_id:
            book = Book.objects.create(
                title=title,
                author=author,
                category_id=int(category_id),
                course_id=int(course_id),
                year=int(year),
                description=description,
                pages=int(pages),
                language=language
            )
            
            if 'image' in request.FILES:
                book.image = request.FILES['image']
            
            if 'file' in request.FILES:
                book.file = request.FILES['file']
            
            book.save()
            messages.success(request, f'Китоби {title} илова шуд!')
        else:
            messages.error(request, 'Ҳамаи майдонҳоро пур кунед!')
        return redirect('admin_books')
    
    context = {
        'books': books,
        'categories': categories,
        'courses': courses,
        'total_books': books.count(),
    }
    return render(request, 'admin_books.html', context)


@login_required
def admin_courses(request):
    if request.user.role != 'admin':
        return redirect('student_book_list')
    
    courses = Course.objects.annotate(
        student_count=Count('user'),
        book_count=Count('book')
    ).order_by('year', 'name')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        year = request.POST.get('year', 1)
        description = request.POST.get('description', '')
        
        if name:
            course = Course.objects.create(name=name, year=int(year), description=description)
            if 'image' in request.FILES:
                course.image = request.FILES['image']
                course.save()
            messages.success(request, f'Курси {name} илова шуд!')
        else:
            messages.error(request, 'Номи курсро ворид кунед!')
        return redirect('admin_courses')
    
    context = {
        'courses': courses,
        'total_courses': courses.count(),
    }
    return render(request, 'admin_courses.html', context)


@login_required
def admin_categories(request):
    if request.user.role != 'admin':
        return redirect('student_book_list')
    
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
def edit_user(request, pk):
    if request.user.role != 'admin' and request.user.id != pk:
        messages.error(request, 'Шумо ба ин саҳифа дастрасӣ надоред!')
        return redirect('home')
    
    user = get_object_or_404(User, id=pk)
    courses = Course.objects.all()
    
    if request.method == 'POST':
        user.username = request.POST.get('username', user.username)
        user.role = request.POST.get('role', user.role)
        user.phone = request.POST.get('phone', '')
        user.address = request.POST.get('address', '')
        user.bio = request.POST.get('bio', '')
        user.birthday = request.POST.get('birthday', '')
        user.specialty = request.POST.get('specialty', '')
        user.experience = request.POST.get('experience', 0)
        user.degree = request.POST.get('degree', '')
        user.student_id = request.POST.get('student_id', '')
        user.enrollment_year = request.POST.get('enrollment_year', 2024)
        
        course_id = request.POST.get('course')
        if course_id and course_id.isdigit():
            user.course_id = int(course_id)
        
        if 'avatar' in request.FILES:
            user.avatar = request.FILES['avatar']
        
        user.save()
        messages.success(request, f'Маълумоти {user.username} тағйир дода шуд!')
        return redirect('admin_users' if request.user.role == 'admin' else 'profile')
    
    return render(request, 'edit_user.html', {'edit_user': user, 'courses': courses})


@login_required
def edit_course(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'Шумо ба ин саҳифа дастрасӣ надоред!')
        return redirect('student_book_list')
    
    course = get_object_or_404(Course, id=pk)
    
    if request.method == 'POST':
        course.name = request.POST.get('name', course.name)
        course.year = request.POST.get('year', course.year)
        course.description = request.POST.get('description', '')
        
        if 'image' in request.FILES:
            if course.image:
                course.image.delete()
            course.image = request.FILES['image']
        
        course.save()
        messages.success(request, f'✅ Курси "{course.name}" бомуваффақият тағйир дода шуд!')
        return redirect('admin_courses')
    
    context = {'course': course}
    return render(request, 'edit_course.html', context)


@login_required
def edit_category(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'Шумо ба ин саҳифа дастрасӣ надоред!')
        return redirect('student_book_list')
    
    category = get_object_or_404(Category, id=pk)
    
    if request.method == 'POST':
        category.name = request.POST.get('name', category.name)
        category.description = request.POST.get('description', '')
        
        if 'image' in request.FILES:
            if category.image:
                category.image.delete()
            category.image = request.FILES['image']
        
        category.save()
        messages.success(request, f'✅ Категорияи "{category.name}" бомуваффақият тағйир дода шуд!')
        return redirect('admin_categories')
    
    context = {'category': category}
    return render(request, 'edit_category.html', context)


@login_required
def edit_book(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'Шумо ба ин саҳифа дастрасӣ надоред!')
        return redirect('student_book_list')
    
    book = get_object_or_404(Book, id=pk)
    categories = Category.objects.all()
    courses = Course.objects.all()
    
    if request.method == 'POST':
        book.title = request.POST.get('title', book.title)
        book.author = request.POST.get('author', book.author)
        book.year = request.POST.get('year', book.year)
        book.pages = request.POST.get('pages', 0)
        book.language = request.POST.get('language', 'Тоҷикӣ')
        book.description = request.POST.get('description', '')
        
        category_id = request.POST.get('category')
        if category_id:
            book.category_id = int(category_id)
        
        course_id = request.POST.get('course')
        if course_id:
            book.course_id = int(course_id)
        
        if 'remove_image' in request.POST:
            if book.image:
                book.image.delete()
                book.image = None
        elif 'image' in request.FILES:
            if book.image:
                book.image.delete()
            book.image = request.FILES['image']
        
        if 'remove_file' in request.POST:
            if book.file:
                book.file.delete()
                book.file = None
        elif 'file' in request.FILES:
            if book.file:
                book.file.delete()
            book.file = request.FILES['file']
        
        book.save()
        messages.success(request, f'✅ Китоби "{book.title}" бомуваффақият тағйир дода шуд!')
        return redirect('admin_books')
    
    context = {
        'edit_book': book,
        'categories': categories,
        'courses': courses,
    }
    return render(request, 'edit_book.html', context)


@login_required
def delete_user(request, pk):
    if request.user.role != 'admin':
        return redirect('student_book_list')
    
    user = get_object_or_404(User, id=pk)
    if user == request.user:
        messages.error(request, 'Шумо наметавонед худатонро нест кунед!')
        return redirect('admin_users')
    
    username = user.username
    user.delete()
    messages.success(request, f'Корбари {username} нест карда шуд!')
    return redirect('admin_users')


@login_required
def delete_book(request, pk):
    if request.user.role != 'admin':
        return redirect('student_book_list')
    
    book = get_object_or_404(Book, id=pk)
    title = book.title
    book.delete()
    messages.success(request, f'Китоби {title} нест карда шуд!')
    return redirect('admin_books')


@login_required
def delete_course(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'Шумо ба ин саҳифа дастрасӣ надоред!')
        return redirect('student_book_list')
    
    course = get_object_or_404(Course, id=pk)
    
    if course.book_set.exists():
        messages.error(request, f'❌ Курси "{course.name}"-ро нест кардан мумкин нест, зеро китобҳо дорад!')
        return redirect('admin_courses')
    
    if course.user_set.exists():
        messages.error(request, f'❌ Курси "{course.name}"-ро нест кардан мумкин нест, зеро корбарон дорад!')
        return redirect('admin_courses')
    
    course_name = course.name
    course.delete()
    messages.success(request, f'✅ Курси "{course_name}" бомуваффақият нест карда шуд!')
    return redirect('admin_courses')


@login_required
def delete_category(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'Шумо ба ин саҳифа дастрасӣ надоред!')
        return redirect('student_book_list')
    
    category = get_object_or_404(Category, id=pk)
    
    if category.book_set.exists():
        messages.error(request, f'❌ Категорияи "{category.name}"-ро нест кардан мумкин нест, зеро китобҳо дорад!')
        return redirect('admin_categories')
    
    category_name = category.name
    category.delete()
    messages.success(request, f'✅ Категорияи "{category_name}" бомуваффақият нест карда шуд!')
    return redirect('admin_categories')


@login_required
def add_user(request):
    return redirect('admin_users')


@login_required
def add_book(request):
    if request.user.role != 'admin':
        return redirect('student_book_list')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        author = request.POST.get('author')
        category_id = request.POST.get('category')
        course_id = request.POST.get('course')
        year = request.POST.get('year', 2024)
        description = request.POST.get('description', '')
        pages = request.POST.get('pages', 0)
        language = request.POST.get('language', 'Тоҷикӣ')
        
        if title and author and category_id and course_id:
            try:
                book = Book.objects.create(
                    title=title,
                    author=author,
                    category_id=int(category_id),
                    course_id=int(course_id),
                    year=int(year),
                    description=description,
                    pages=int(pages),
                    language=language
                )
                
                if 'image' in request.FILES:
                    book.image = request.FILES['image']
                
                if 'file' in request.FILES:
                    book.file = request.FILES['file']
                
                book.save()
                messages.success(request, f'✅ Китоби "{title}" бомуваффақият илова шуд!')
            except Exception as e:
                messages.error(request, f'❌ Хатогӣ: {str(e)}')
        else:
            messages.error(request, '❌ Ном, муаллиф, категория ва курс ҳатмианд!')
        
        return redirect('admin_books')
    
    return redirect('admin_books')


@login_required
def add_course(request):
    if request.user.role != 'admin':
        return redirect('student_book_list')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        year = request.POST.get('year', 1)
        description = request.POST.get('description', '')
        
        if name and name.strip():
            try:
                course = Course.objects.create(name=name.strip(), year=int(year), description=description)
                messages.success(request, f'✅ Курси "{name}" илова шуд!')
            except Exception as e:
                messages.error(request, f'❌ Хатогӣ: {str(e)}')
        else:
            messages.error(request, '❌ Номи курсро ворид кунед!')
    
    return redirect('admin_courses')


@login_required
def add_category(request):
    if request.user.role != 'admin':
        return redirect('student_book_list')
    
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
def admin_give_access(request):
    if request.user.role != 'admin':
        messages.error(request, '❌ Шумо ба ин саҳифа дастрасӣ надоред!')
        return redirect('student_book_list')
    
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
        
        active_access = BookAccess.objects.filter(
            user=user,
            book=book,
            status='active',
            expires_at__gt=timezone.now()
        ).exists()
        
        if active_access:
            messages.warning(request, f'⚠️ Корбар {user.username} аллакай ба ин китоб дастрасӣ дорад!')
            return redirect('admin_give_access')
        
        if duration_unit == 'hours':
            expires_at = timezone.now() + timedelta(hours=duration_value)
        else:
            expires_at = timezone.now() + timedelta(days=duration_value)
        
        BookAccess.objects.create(
            user=user,
            book=book,
            access_type=access_type,
            duration_value=duration_value,
            duration_unit=duration_unit,
            expires_at=expires_at,
            admin_notes=admin_notes,
            used_by_admin=request.user,
            status='active'
        )
        
        if access_type == 'zal':
            messages.success(request, f'✅ Дастрасӣ ба китоби "{book.title}" барои {user.username} барои {duration_value} соат дода шуд!')
        else:
            messages.success(request, f'✅ Дастрасӣ ба китоби "{book.title}" барои {user.username} барои {duration_value} рӯз дода шуд!')
        
        return redirect('admin_give_access')
    
    users = User.objects.filter(role='student', status='active').order_by('username')
    books = Book.objects.all().order_by('title')
    
    hour_options = [
        {'value': 1, 'label': '1 соат'},
        {'value': 2, 'label': '2 соат'},
        {'value': 3, 'label': '3 соат'},
        {'value': 4, 'label': '4 соат'},
        {'value': 6, 'label': '6 соат'},
        {'value': 8, 'label': '8 соат'},
        {'value': 12, 'label': '12 соат'},
    ]
    
    day_options = [
        {'value': 1, 'label': '1 рӯз'},
        {'value': 2, 'label': '2 рӯз'},
        {'value': 3, 'label': '3 рӯз'},
        {'value': 5, 'label': '5 рӯз'},
        {'value': 7, 'label': '7 рӯз (1 ҳафта)'},
        {'value': 14, 'label': '14 рӯз (2 ҳафта)'},
        {'value': 30, 'label': '30 рӯз (1 моҳ)'},
    ]
    
    context = {
        'users': users,
        'books': books,
        'hour_options': hour_options,
        'day_options': day_options,
    }
    return render(request, 'admin_give_access.html', context)


@login_required
def student_book_list(request):
    if request.user.role == 'admin':
        return redirect('admin_page')
    
    if request.user.status == 'blocked':
        return render(request, 'blocked_page.html')
    
    books = Book.objects.all().order_by('-id')
    
    # Барои санҷиш дар терминал
    print(f"\n{'='*60}")
    print(f"👤 Корбар: {request.user.username}")
    print(f"📅 Вақти ҳозира: {timezone.now()}")
    
    # Ҳамаи дастрасиҳои фаъол
    active_accesses = BookAccess.objects.filter(
        user=request.user,
        status='active',
        expires_at__gt=timezone.now()
    ).select_related('book')
    
    print(f"📊 Шумораи дастрасиҳои фаъол: {active_accesses.count()}")
    
    for acc in active_accesses:
        print(f"\n📚 Китоб: {acc.book.title}")
        print(f"   🕐 Давомнокӣ: {acc.duration_value} {acc.duration_unit}")
        print(f"   ⏰ Мӯҳлат то: {acc.expires_at}")
        print(f"   ⏳ Вақти боқимонда: {acc.time_remaining()}")
    print(f"{'='*60}\n")
    
    active_books = {acc.book_id: acc for acc in active_accesses}
    
    for book in books:
        if book.id in active_books:
            book.has_access = True
            book.user_access = active_books[book.id]
            print(f"✅ Китоб: {book.title} - ДАСТРАС (вақт: {book.user_access.time_remaining()})")
        else:
            book.has_access = False
    
    search = request.GET.get('search', '')
    category_id = request.GET.get('category', '')
    
    if search:
        books = books.filter(Q(title__icontains=search) | Q(author__icontains=search))
    if category_id:
        books = books.filter(category_id=category_id)
    
    paginator = Paginator(books, 9)
    page_number = request.GET.get('page')
    page_books = paginator.get_page(page_number)
    
    categories = Category.objects.all()
    
    return render(request, 'student_books.html', {
        'books': page_books,
        'categories': categories,
        'search': search,
        'selected_category': int(category_id) if category_id else None,
    })


from django.db.models import F



@login_required
def read_book_with_access(request, book_id):
    book = get_object_or_404(Book, id=book_id)

    # 🔒 1. Агар user blocked бошад
    if request.user.status == 'blocked':
        return render(request, 'blocked_page.html')

    # 🧠 2. Агар admin бошад → full access
    if request.user.role == 'admin':
        Book.objects.filter(id=book.id).update(views=F('views') + 1)

        return render(request, 'read_book.html', {
            'book': book,
            'has_access': True,
            'time_remaining': None,
            'access_type': 'Админ',
            'expires_at': None
        })

    # 🔄 3. UPDATE expired access-ҳо (муҳим!)
    accesses = BookAccess.objects.filter(
        user=request.user,
        book=book
    )

    for access in accesses:
        access.expire()

    # 🔍 4. Ҷустуҷӯи access фаъол
    active_access = BookAccess.objects.filter(
        user=request.user,
        book=book,
        status='active',
        expires_at__gt=timezone.now()
    ).order_by('-expires_at').first()

    # ✅ 5. Агар access бошад
    if active_access:
        # 📊 History сабт мекунем
        BookAccessHistory.objects.create(
            user=request.user,
            book=book,
            access=active_access
        )

        # 👁 views++ (safe update)
        Book.objects.filter(id=book.id).update(views=F('views') + 1)

        return render(request, 'read_book.html', {
            'book': book,
            'has_access': True,
            'time_remaining': active_access.time_remaining(),
            'access_type': active_access.get_access_type_display(),
            'expires_at': active_access.expires_at
        })

    # ❌ 6. Агар access НЕСТ
    return render(request, 'book_no_access.html', {
        'book': book,
        'has_access': False
    })
    
def time_remaining(self):
    """Вақти боқимондаро нишон медиҳад"""
    from django.utils import timezone
    
    if not self.is_active():
        return "Вақт тамом"
    
    remaining = self.expires_at - timezone.now()
    days = remaining.days
    hours = remaining.seconds // 3600
    minutes = (remaining.seconds % 3600) // 60
    
    # Барои санҷиш
    print(f"   ⏳ time_remaining: days={days}, hours={hours}, minutes={minutes}")
    
    if days > 0:
        if hours > 0:
            return f"{days} рӯз {hours} соат"
        else:
            return f"{days} рӯз"
    elif hours > 0:
        return f"{hours} соат {minutes} дақиқа"
    else:
        return f"{minutes} дақиқа"

def is_active(self):
    return self.status == 'active' and self.expires_at > timezone.now()


@login_required
def admin_access_list(request):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    # Ҳамаи дастрасиҳо
    accesses = BookAccess.objects.all().order_by('-given_at')
    
    # Барои санҷиш
    print(f"Шумораи дастрасиҳо: {accesses.count()}")
    
    # Фильтр
    user_filter = request.GET.get('user', '')
    book_filter = request.GET.get('book', '')
    
    if user_filter:
        accesses = accesses.filter(user__username__icontains=user_filter)
    if book_filter:
        accesses = accesses.filter(book__title__icontains=book_filter)
    
    # Барои ҳар дастрасӣ, мӯҳлатро санҷед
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
        return redirect('student_book_list')
    
    book_request = get_object_or_404(BookRequest, id=request_id)
    
    if request.method == 'POST':
        book_request.status = 'expired'
        book_request.save()
        messages.success(request, f'❌ Дастрасии {book_request.user.username} ба китоби "{book_request.book.title}" бекор карда шуд!')
        return redirect('admin_access_list')
    
    return render(request, 'admin_revoke_access.html', {'request': book_request})


@login_required
def admin_block_students(request):
    if request.user.role != 'admin':
        messages.error(request, '❌ Шумо ба ин саҳифа дастрасӣ надоред!')
        return redirect('student_book_list')
    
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
            elif action == 'delete':
                if student == request.user:
                    messages.error(request, '❌ Шумо наметавонед худатонро нест кунед!')
                else:
                    student.delete()
                    messages.success(request, f'✅ Донишҷӯ {student.username} нест карда шуд!')
        except User.DoesNotExist:
            messages.error(request, '❌ Донишҷӯ ёфт нашуд!')
        
        return redirect('admin_block_students')
    
    context = {
        'students': students,
        'total_count': students.count(),
        'active_count': students.filter(status='active').count(),
        'blocked_count': students.filter(status='blocked').count(),
        'inactive_count': students.filter(status='inactive').count(),
        'search': search,
        'status_filter': status_filter,
    }
    return render(request, 'admin_block_students.html', context)


@login_required
def admin_students_list(request):
    if request.user.role != 'admin':
        messages.error(request, '❌ Шумо ба ин саҳифа дастрасӣ надоред!')
        return redirect('student_book_list')
    
    students = User.objects.filter(role='student').order_by('-date_joined')
    
    status_filter = request.GET.get('status', '')
    if status_filter:
        students = students.filter(status=status_filter)
    
    course_filter = request.GET.get('course', '')
    if course_filter:
        students = students.filter(course_id=course_filter)
    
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
    
    courses = Course.objects.all()
    
    context = {
        'students': page_students,
        'courses': courses,
        'total_count': students.count(),
        'active_count': students.filter(status='active').count(),
        'blocked_count': students.filter(status='blocked').count(),
        'inactive_count': students.filter(status='inactive').count(),
        'search': search,
        'status_filter': status_filter,
        'course_filter': int(course_filter) if course_filter else None,
    }
    return render(request, 'admin_students_list.html', context)


@login_required
def admin_statistics(request):
    if request.user.role != 'admin':
        return redirect('student_book_list')
    
    total_students = User.objects.filter(role='student').count()
    total_books = Book.objects.count()
    total_access = AccessLog.objects.count()
    total_visits = VisitLog.objects.count()
    
    last_30_days = timezone.now() - timedelta(days=30)
    recent_access = AccessLog.objects.filter(access_given_at__gte=last_30_days).count()
    recent_visits = VisitLog.objects.filter(login_at__gte=last_30_days).count()
    
    top_books = Book.objects.annotate(access_count=Count('accesslog')).order_by('-access_count')[:10]
    
    active_students = User.objects.filter(
        role='student',
        visitlog__login_at__gte=last_30_days
    ).distinct().count()
    
    daily_visits = []
    for i in range(7):
        day = timezone.now() - timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0)
        day_end = day.replace(hour=23, minute=59, second=59)
        count = VisitLog.objects.filter(login_at__range=[day_start, day_end]).count()
        daily_visits.append({'date': day.strftime('%d.%m'), 'count': count})
    
    weekly_access = []
    for i in range(7):
        day = timezone.now() - timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0)
        day_end = day.replace(hour=23, minute=59, second=59)
        count = AccessLog.objects.filter(access_given_at__range=[day_start, day_end]).count()
        weekly_access.append({'date': day.strftime('%d.%m'), 'count': count})
    
    context = {
        'total_students': total_students,
        'total_books': total_books,
        'total_access': total_access,
        'total_visits': total_visits,
        'recent_access': recent_access,
        'recent_visits': recent_visits,
        'active_students': active_students,
        'top_books': top_books,
        'daily_visits': daily_visits,
        'weekly_access': weekly_access,
    }
    return render(request, 'admin_statistics.html', context)


@login_required
def admin_access_history(request):
    if request.user.role != 'admin':
        return redirect('student_books')
    
    accesses = BookAccess.objects.all().order_by('-given_at')
    
    print(f"\n{'='*60}")
    print(f"📊 ТАЪРИХИ ДАСТРАСӢ")
    print(f"Шумораи дастрасиҳо: {accesses.count()}")
    for acc in accesses:
        print(f"  ID: {acc.id} | {acc.user.username} | {acc.book.title} | {acc.given_at} | {acc.expires_at}")
    print(f"{'='*60}\n")
    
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
        return redirect('student_book_list')
    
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


def blocked_page(request):
    return render(request, 'blocked_page.html')


@login_required
def unblock_user(request, user_id):
    if request.user.role != 'admin':
        return redirect('student_book_list')
    
    user = get_object_or_404(User, id=user_id, role='student')
    
    if user.status == 'blocked':
        user.status = 'active'
        user.save()
        messages.success(request, f'✅ Корбари {user.username} аз блок озод карда шуд!')
    else:
        messages.info(request, f'ℹ️ Корбари {user.username} блок нест!')
    
    return redirect('admin_block_students')


def check_and_block_users():
    expired_accesses = BookAccess.objects.filter(
        status='active',
        expires_at__lt=timezone.now()
    )
    
    for access in expired_accesses:
        access.status = 'expired'
        access.save()
        
        has_active = BookAccess.objects.filter(
            user=access.user,
            status='active',
            expires_at__gt=timezone.now()
        ).exists()
        
        if not has_active:
            access.user.status = 'blocked'
            access.user.save()
    
    return True


from django.http import FileResponse, Http404

@login_required
def serve_book_pdf(request, book_id):
    book = get_object_or_404(Book, id=book_id)

    # 🔒 Access check (ҳамон логика)
    if request.user.role != 'admin':
        access = BookAccess.objects.filter(
            user=request.user,
            book=book,
            status='active',
            expires_at__gt=timezone.now()
        ).exists()

        if not access:
            raise Http404("Access denied")

    if not book.file:
        raise Http404("Файл ёфт нашуд")

    response = FileResponse(book.file.open(), content_type='application/pdf')

    # ❌ download-ро хомӯш мекунем
    response['Content-Disposition'] = 'inline; filename="book.pdf"'

    return response