from django.contrib import admin
from .models import Category, Faculty, Specialization, Book, User, BookRequest, BookAccess, BookAccessHistory, AccessLog, VisitLog, ReadingHistory

# ============================================
# КАТЕГОРИЯ
# ============================================
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'created_at')
    search_fields = ('name',)
    list_filter = ('created_at',)


# ============================================
# ФАКУЛТЕТ
# ============================================
@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'created_at')
    search_fields = ('name',)
    list_filter = ('created_at',)


# ============================================
# ИХТИСОС
# ============================================
@admin.register(Specialization)
class SpecializationAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'faculty', 'code', 'created_at')
    search_fields = ('name', 'code')
    list_filter = ('faculty', 'created_at')


# ============================================
# КИТОБ
# ============================================
@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'author', 'category', 'specialization', 'year', 'views', 'created_at')
    list_filter = ('category', 'specialization', 'year', 'language')
    search_fields = ('title', 'author', 'publisher', 'isbn')
    readonly_fields = ('views', 'created_at', 'updated_at')
    
    fieldsets = (
        ('Маълумоти асосӣ', {
            'fields': ('title', 'author', 'category', 'specialization', 'year', 'pages', 'language')
        }),
        ('Тавсиф ва файлҳо', {
            'fields': ('description', 'image', 'file')
        }),
        ('Маълумоти иловагӣ', {
            'fields': ('publisher', 'isbn', 'added_by', 'views')
        }),
        ('Вақтҳо', {
            'fields': ('created_at', 'updated_at')
        }),
    )


# ============================================
# КОРБАР
# ============================================
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('id', 'username', 'email', 'role', 'status', 'course_year', 'specialization', 'created_at')
    list_filter = ('role', 'status', 'course_year', 'specialization', 'created_at')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'student_id', 'phone')
    
    fieldsets = (
        ('Маълумоти асосӣ', {
            'fields': ('username', 'password', 'email', 'first_name', 'last_name')
        }),
        ('Нақш ва ҳолат', {
            'fields': ('role', 'status')
        }),
        ('Маълумоти донишҷӯӣ', {
            'fields': ('course_year', 'specialization', 'student_id', 'enrollment_year')
        }),
        ('Маълумоти омӯзгорӣ', {
            'fields': ('specialty', 'experience', 'degree')
        }),
        ('Маълумоти шахсӣ', {
            'fields': ('avatar', 'phone', 'address', 'bio', 'birthday')
        }),
        ('Вақтҳо', {
            'fields': ('created_at',)
        }),
    )
    
    readonly_fields = ('created_at',)


# ============================================
# ДАРХОСТҲО
# ============================================
@admin.register(BookRequest)
class BookRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'book', 'status', 'request_type', 'requested_at', 'access_until')
    list_filter = ('status', 'request_type', 'requested_at')
    search_fields = ('user__username', 'book__title')
    readonly_fields = ('requested_at', 'approved_at', 'completed_at', 'viewed_at')


# ============================================
# ДАСТРАСӢ
# ============================================
@admin.register(BookAccess)
class BookAccessAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'book', 'access_type', 'status', 'given_at', 'expires_at')
    list_filter = ('access_type', 'status', 'given_at')
    search_fields = ('user__username', 'book__title')
    readonly_fields = ('given_at',)


# ============================================
# ТАЪРИХИ ХОНДАН
# ============================================
@admin.register(BookAccessHistory)
class BookAccessHistoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'book', 'accessed_at', 'pages_read', 'duration_minutes')
    list_filter = ('accessed_at',)
    search_fields = ('user__username', 'book__title')
    readonly_fields = ('accessed_at',)


# ============================================
# ТАЪРИХИ ДАСТРАСӢ
# ============================================
@admin.register(AccessLog)
class AccessLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'book', 'access_given_at', 'access_until', 'accessed_at')
    list_filter = ('access_given_at',)
    search_fields = ('user__username', 'book__title')
    readonly_fields = ('access_given_at',)


# ============================================
# ТАЪРИХИ РАФТУОМАД
# ============================================
@admin.register(VisitLog)
class VisitLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'login_at', 'logout_at', 'session_duration')
    list_filter = ('login_at',)
    search_fields = ('user__username',)
    readonly_fields = ('login_at',)


# ============================================
# ТАЪРИХИ ХОНДАН (READING HISTORY)
# ============================================
@admin.register(ReadingHistory)
class ReadingHistoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'book', 'started_at', 'last_read_at', 'pages_read', 'completed')
    list_filter = ('completed', 'started_at')
    search_fields = ('user__username', 'book__title')
    readonly_fields = ('started_at', 'last_read_at')


# ============================================
# НОМҲОИ САҲИФАҲО
# ============================================
admin.site.site_header = "Китобхона - Панели администрирование"
admin.site.site_title = "Китобхона"
admin.site.index_title = "Хуш омадед ба панели администрирование"