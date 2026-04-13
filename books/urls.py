from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from books import views

urlpatterns = [
    # Саҳифаҳои асосӣ
    path('', views.home, name='home'),
    path('login/', views.login_page, name='login'),
    path('logout/', views.logout_page, name='logout'),
    path('profile/', views.profile_page, name='profile'),
    path('profile/edit/', views.profile_edit, name='profile_edit'),
    path('blocked/', views.blocked_page, name='blocked_page'),
    path('teacher/detail/<int:pk>/', views.teacher_detail, name='teacher_detail'),
    # Саҳифаҳои админ
    path('admin-panel/', views.admin_page, name='admin_page'),
    path('admin/users/', views.admin_users, name='admin_users'),
    path('admin/books/', views.admin_books, name='admin_books'),
    path('admin/faculties/', views.admin_faculties, name='admin_faculties'),
    path('admin/faculties/edit/<int:pk>/', views.edit_faculty, name='edit_faculty'),
    path('admin/faculties/delete/<int:pk>/', views.delete_faculty, name='delete_faculty'),
    path('admin/specializations/', views.admin_specializations, name='admin_specializations'),
    path('admin/specializations/edit/<int:pk>/', views.edit_specialization, name='edit_specialization'),
    path('admin/specializations/delete/<int:pk>/', views.delete_specialization, name='delete_specialization'),
    path('admin/categories/', views.admin_categories, name='admin_categories'),
    path('admin/give-access/', views.admin_give_access, name='admin_give_access'),
    path('admin/access-list/', views.admin_access_list, name='admin_access_list'),
    path('admin/access-history/', views.admin_access_history, name='admin_access_history'),
    path('admin/visit-history/', views.admin_visit_history, name='admin_visit_history'),
    path('admin/statistics/', views.admin_statistics, name='admin_statistics'),
    path('admin/block-students/', views.admin_block_students, name='admin_block_students'),
    path('admin/students-list/', views.admin_students_list, name='admin_students_list'),
    path('admin/unblock-user/<int:user_id>/', views.unblock_user, name='unblock_user'),
    path('admin/revoke-access/<int:request_id>/', views.revoke_access, name='revoke_access'),
    
    # Саҳифаҳои таҳрир
    path('edit/user/<int:pk>/', views.edit_user, name='edit_user'),
    path('edit/book/<int:pk>/', views.edit_book, name='edit_book'),
    path('edit/category/<int:pk>/', views.edit_category, name='edit_category'),
    
    # Саҳифаҳои нест кардан
    path('delete/user/<int:pk>/', views.delete_user, name='delete_user'),
    path('delete/book/<int:pk>/', views.delete_book, name='delete_book'),
    path('delete/category/<int:pk>/', views.delete_category, name='delete_category'),
    
    # Саҳифаҳои илова
    path('add/user/', views.add_user, name='add_user'),
    path('add/book/', views.add_book, name='add_book'),
    path('add/category/', views.add_category, name='add_category'),
    
    # Саҳифаҳои донишҷӯ
    path('student/books/', views.student_book_list, name='student_books'),
    path('all-books/', views.all_books, name='all_books'),
    path('book/detail/<int:book_id>/', views.book_detail, name='book_detail'),
    path('read-book/<int:book_id>/', views.read_book_with_access, name='read_book_with_access'),
    path('my-access/', views.my_access, name='my_access'),
    
    # Саҳифаи PDF
    path('serve-pdf/<int:book_id>/', views.serve_book_pdf, name='serve_book_pdf'),
]

# Барои хизматрасонии файлҳои медиа
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)