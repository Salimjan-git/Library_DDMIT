from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from datetime import timedelta

class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name="Ном")
    description = models.TextField(blank=True, verbose_name="Тавсиф")
    image = models.ImageField(upload_to='categories/', null=True, blank=True, verbose_name="Акс")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категорияҳо"


class Faculty(models.Model):
    """Модели факултет"""
    name = models.CharField(max_length=200, verbose_name="Номи факултет", unique=True)
    description = models.TextField(blank=True, verbose_name="Тавсиф")
    image = models.ImageField(upload_to='faculties/', null=True, blank=True, verbose_name="Акс")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = "Факултет"
        verbose_name_plural = "Факултетҳо"
        ordering = ['name']


class Specialization(models.Model):
    """Модели ихтисос (ба факултет вобаста аст)"""
    name = models.CharField(max_length=200, verbose_name="Номи ихтисос")
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE, related_name='specializations', verbose_name="Факултет")
    code = models.CharField(max_length=20, blank=True, verbose_name="Рамзи ихтисос")
    description = models.TextField(blank=True, verbose_name="Тавсиф")
    image = models.ImageField(upload_to='specializations/', null=True, blank=True, verbose_name="Акс")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.name} ({self.faculty.name})"
    
    class Meta:
        verbose_name = "Ихтисос"
        verbose_name_plural = "Ихтисосҳо"
        ordering = ['faculty__name', 'name']
        unique_together = ['name', 'faculty']


class Book(models.Model):
    title = models.CharField(max_length=200, verbose_name="Ном")
    author = models.CharField(max_length=100, verbose_name="Муаллиф")
    category = models.ForeignKey(Category, on_delete=models.CASCADE, verbose_name="Категория")
    specialization = models.ForeignKey(Specialization, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Ихтисос")
    year = models.IntegerField(default=2024, verbose_name="Соли нашр")
    pages = models.IntegerField(default=0, verbose_name="Саҳифа")
    language = models.CharField(max_length=50, default="Тоҷикӣ", verbose_name="Забон")
    description = models.TextField(blank=True, verbose_name="Тавсиф")
    image = models.ImageField(upload_to='books/images/', null=True, blank=True, verbose_name="Акс")
    file = models.FileField(upload_to='books/files/', verbose_name="Файли китоб")
    views = models.IntegerField(default=0, verbose_name="Диданҳо")
    
    publisher = models.CharField(max_length=200, blank=True, verbose_name="Ношир")
    isbn = models.CharField(max_length=20, blank=True, verbose_name="ISBN")
    added_by = models.ForeignKey('User', on_delete=models.SET_NULL, null=True, related_name='added_books', verbose_name="Илова кард")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.title
    
    def is_accessible_by(self, user):
        if user.role == 'admin':
            return True
        
        active_request = self.bookrequest_set.filter(
            user=user,
            status='approved',
            access_until__gt=timezone.now()
        ).exists()
        
        return active_request
    
    class Meta:
        verbose_name = "Китоб"
        verbose_name_plural = "Китобҳо"


class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Админ'),
        ('teacher', 'Омӯзгор'),
        ('student', 'Донишҷӯ'),
    )
    
    STATUS_CHOICES = (
        ('active', 'Фаъол'),
        ('inactive', 'Ғайрифаъол'),
        ('blocked', 'Блокшуда'),
    )
    
    YEAR_CHOICES = (
        (1, 'Курси 1'),
        (2, 'Курси 2'),
        (3, 'Курси 3'),
        (4, 'Курси 4'),
    )
    
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='student', verbose_name="Нақш")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active', verbose_name="Ҳолат")
    
    # Барои донишҷӯён
    course_year = models.IntegerField(choices=YEAR_CHOICES, null=True, blank=True, verbose_name="Соли курс")
    specialization = models.ForeignKey(Specialization, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Ихтисос")
    
    # Маълумоти шахсӣ
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True, verbose_name="Аватар")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Телефон")
    address = models.TextField(blank=True, verbose_name="Суроға")
    bio = models.TextField(blank=True, verbose_name="Маълумот дар бораи худ")
    birthday = models.CharField(max_length=10, blank=True, verbose_name="Санаи таваллуд")
    
    # Барои омӯзгорон
    specialty = models.CharField(max_length=200, blank=True, verbose_name="Ихтисос")
    experience = models.IntegerField(default=0, verbose_name="Солҳои таҷриба")
    degree = models.CharField(max_length=100, blank=True, verbose_name="Дараҷа")
    
    # Барои донишҷӯён
    student_id = models.CharField(max_length=20, blank=True, verbose_name="ID-и донишҷӯ")
    enrollment_year = models.IntegerField(default=2024, verbose_name="Соли дохилшавӣ")
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.username} - {self.get_role_display()}"
    
    def get_avatar(self):
        if self.avatar:
            return self.avatar.url
        return f"https://ui-avatars.com/api/?name={self.username}&size=128&background=667eea&color=fff"
    
    def is_blocked(self):
        return self.status == 'blocked'
    
    @property
    def faculty_name(self):
        if self.specialization:
            return self.specialization.faculty.name
        return "-"
    
    class Meta:
        verbose_name = "Корбар"
        verbose_name_plural = "Корбарон"


class BookRequest(models.Model):
    REQUEST_TYPE_CHOICES = (
        ('self', 'Худ (дар хона)'),
        ('zal', 'Дар толор'),
    )
    
    STATUS_CHOICES = (
        ('pending', 'Дар интизорӣ'),
        ('approved', 'Тасдиқ шуд'),
        ('rejected', 'Рад шуд'),
        ('expired', 'Мӯҳлаташ гузашт'),
        ('completed', 'Анҷом ёфт'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Корбар", related_name='requests')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, verbose_name="Китоб", related_name='requests')
    request_type = models.CharField(max_length=10, choices=REQUEST_TYPE_CHOICES, default='self', verbose_name="Навъи дархост")
    duration_hours = models.IntegerField(default=2, verbose_name="Давомнокӣ (соат)")
    
    requested_at = models.DateTimeField(auto_now_add=True, verbose_name="Дархост шуд")
    approved_at = models.DateTimeField(null=True, blank=True, verbose_name="Тасдиқ шуд")
    access_until = models.DateTimeField(null=True, blank=True, verbose_name="Дастрас то")
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name="Анҷом ёфт")
    viewed_at = models.DateTimeField(null=True, blank=True, verbose_name="Дида шуд")
    
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending', verbose_name="Ҳолат")
    reason = models.TextField(blank=True, verbose_name="Сабаб")
    admin_notes = models.TextField(blank=True, verbose_name="Эзоҳи админ")
    
    class Meta:
        verbose_name = "Дархости дастрасӣ"
        verbose_name_plural = "Дархостҳои дастрасӣ"
        ordering = ['-requested_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.book.title} ({self.get_status_display()})"
    
    def approve(self, hours=None):
        if hours:
            self.duration_hours = hours
        self.status = 'approved'
        self.approved_at = timezone.now()
        self.access_until = timezone.now() + timedelta(hours=self.duration_hours)
        self.save()
    
    def reject(self, reason=""):
        self.status = 'rejected'
        self.reason = reason
        self.save()
    
    def complete(self):
        self.status = 'completed'
        self.completed_at = timezone.now()
        self.save()
    
    def expire(self):
        if self.status == 'approved' and self.access_until and self.access_until < timezone.now():
            self.status = 'expired'
            self.save()
            return True
        return False
    
    def is_active(self):
        return self.status == 'approved' and self.access_until and self.access_until > timezone.now()
    
    def time_remaining(self):
        if not self.is_active():
            return "Вақт тамом"
        remaining = self.access_until - timezone.now()
        hours = remaining.seconds // 3600
        minutes = (remaining.seconds % 3600) // 60
        if remaining.days > 0:
            return f"{remaining.days} рӯз {hours} соат"
        elif hours > 0:
            return f"{hours} соат {minutes} дақиқа"
        else:
            return f"{minutes} дақиқа"
    
    def get_duration_display(self):
        if self.duration_hours < 24:
            return f"{self.duration_hours} соат"
        else:
            days = self.duration_hours // 24
            return f"{days} рӯз"


class ReadingHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Корбар", related_name='reading_history')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, verbose_name="Китоб", related_name='reading_history')
    request = models.ForeignKey(BookRequest, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Дархост")
    started_at = models.DateTimeField(auto_now_add=True, verbose_name="Оғоз")
    last_read_at = models.DateTimeField(auto_now=True, verbose_name="Охирин хондан")
    pages_read = models.IntegerField(default=0, verbose_name="Саҳифаҳои хондашуда")
    completed = models.BooleanField(default=False, verbose_name="Хонда шуд")
    
    class Meta:
        verbose_name = "Таърихи хондан"
        verbose_name_plural = "Таърихи хондан"
        ordering = ['-last_read_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.book.title}"
    
    
class AccessLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Корбар")
    book = models.ForeignKey(Book, on_delete=models.CASCADE, verbose_name="Китоб")
    access_given_at = models.DateTimeField(auto_now_add=True, verbose_name="Дастрасӣ дода шуд")
    access_until = models.DateTimeField(verbose_name="Дастрасӣ то")
    accessed_at = models.DateTimeField(null=True, blank=True, verbose_name="Хонда шуд")
    pages_read = models.IntegerField(default=0, verbose_name="Саҳифаҳои хондашуда")
    
    class Meta:
        verbose_name = "Таърихи дастрасӣ"
        verbose_name_plural = "Таърихи дастрасӣ"
        ordering = ['-access_given_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.book.title} ({self.access_given_at.date()})"


class VisitLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Корбар")
    login_at = models.DateTimeField(auto_now_add=True, verbose_name="Ворид шуд")
    logout_at = models.DateTimeField(null=True, blank=True, verbose_name="Баромад")
    session_duration = models.IntegerField(default=0, verbose_name="Давомнокӣ (сония)")
    
    class Meta:
        verbose_name = "Таърихи рафтуомад"
        verbose_name_plural = "Таърихи рафтуомад"
        ordering = ['-login_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.login_at.date()}"
    
    
class BookAccess(models.Model):
    ACCESS_TYPE_CHOICES = (
        ('zal', 'Дар толор'),
        ('home', 'Дар хона'),
    )
    
    user = models.ForeignKey('User', on_delete=models.CASCADE, related_name='book_accesses')
    book = models.ForeignKey('Book', on_delete=models.CASCADE, related_name='accesses')
    access_type = models.CharField(max_length=10, choices=ACCESS_TYPE_CHOICES, default='home')
    
    duration_value = models.IntegerField(default=2, verbose_name="Давомнокӣ")
    duration_unit = models.CharField(max_length=5, default='hours', choices=[
        ('hours', 'Соат'),
        ('days', 'Рӯз'),
    ], verbose_name="Воҳиди давомнокӣ")
    
    given_at = models.DateTimeField(auto_now_add=True, verbose_name="Дастрасӣ дода шуд")
    expires_at = models.DateTimeField(verbose_name="Мӯҳлат ба охир мерасад")
    used_at = models.DateTimeField(null=True, blank=True, verbose_name="Истифода шуд")
    
    status = models.CharField(max_length=20, default='active', choices=[
        ('active', 'Фаъол'),
        ('expired', 'Мӯҳлат гузашта'),
        ('used', 'Истифода шуд'),
        ('revoked', 'Бекор шуд'),
    ])
    
    admin_notes = models.TextField(blank=True, verbose_name="Эзоҳи админ")
    used_by_admin = models.ForeignKey('User', on_delete=models.SET_NULL, null=True, related_name='given_accesses')
    
    class Meta:
        verbose_name = "Дастрасӣ ба китоб"
        verbose_name_plural = "Дастрасиҳо ба китобҳо"
        ordering = ['-given_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.book.title} ({self.get_access_type_display()})"
    
    def save(self, *args, **kwargs):
        if not self.expires_at:
            if self.duration_unit == 'hours':
                self.expires_at = timezone.now() + timedelta(hours=self.duration_value)
            else:
                self.expires_at = timezone.now() + timedelta(days=self.duration_value)
        super().save(*args, **kwargs)
    
    def is_active(self):
        return self.status == 'active' and self.expires_at > timezone.now()
    
    def time_remaining(self):
        if not self.is_active():
            return "Вақт тамом"
        remaining = self.expires_at - timezone.now()
        days = remaining.days
        hours = remaining.seconds // 3600
        minutes = (remaining.seconds % 3600) // 60
        if days > 0:
            return f"{days} рӯз {hours} соат"
        elif hours > 0:
            return f"{hours} соат {minutes} дақиқа"
        else:
            return f"{minutes} дақиқа"
    
    def get_duration_display(self):
        if self.duration_unit == 'hours':
            return f"{self.duration_value} соат"
        else:
            return f"{self.duration_value} рӯз"
    
    def use_access(self):
        self.status = 'used'
        self.used_at = timezone.now()
        self.save()
    
    def expire(self):
        if self.status == 'active' and self.expires_at < timezone.now():
            self.status = 'expired'
            self.save()
            return True
        return False


class BookAccessHistory(models.Model):
    user = models.ForeignKey('User', on_delete=models.CASCADE, related_name='access_history')
    book = models.ForeignKey('Book', on_delete=models.CASCADE, related_name='access_history')
    access = models.ForeignKey(BookAccess, on_delete=models.CASCADE, null=True, blank=True)
    accessed_at = models.DateTimeField(auto_now_add=True, verbose_name="Хонда шуд")
    pages_read = models.IntegerField(default=0, verbose_name="Саҳифаҳои хондашуда")
    duration_minutes = models.IntegerField(default=0, verbose_name="Давомнокӣ (дақиқа)")
    
    class Meta:
        verbose_name = "Таърихи хондан"
        verbose_name_plural = "Таърихи хондан"
        ordering = ['-accessed_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.book.title} ({self.accessed_at.strftime('%d.%m.%Y %H:%M')})"