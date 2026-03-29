from django.urls import path
from . import views

urlpatterns = [
    # Саҳифаҳои умумӣ
    path('', views.home, name='home'),
    path('login/', views.login_page, name='login'),
    path('logout/', views.logout_page, name='logout'),
    path('profile/', views.profile_page, name='profile'),
    
    # Админ панел
    path('admin-panel/', views.admin_page, name='admin_page'),
    path('admin/users/', views.admin_users, name='admin_users'),
    path('admin/books/', views.admin_books, name='admin_books'),
    path('admin/courses/', views.admin_courses, name='admin_courses'),
    path('admin/categories/', views.admin_categories, name='admin_categories'),
    
    # Админ панел барои дастрасӣ (нав)
    path('admin/access-list/', views.admin_access_list, name='admin_access_list'),
    path('admin/revoke-access/<int:request_id>/', views.revoke_access, name='revoke_access'),
    
    # Илова кардан
    path('add/user/', views.add_user, name='add_user'),
    path('add/book/', views.add_book, name='add_book'),
    path('add/course/', views.add_course, name='add_course'),
    path('add/category/', views.add_category, name='add_category'),
    
    # Тағйир додан
    path('edit/user/<int:pk>/', views.edit_user, name='edit_user'),
    path('edit/book/<int:pk>/', views.edit_book, name='edit_book'),
    path('edit/course/<int:pk>/', views.edit_course, name='edit_course'),
    path('edit/category/<int:pk>/', views.edit_category, name='edit_category'),
    
    # Нест кардан
    path('delete/user/<int:pk>/', views.delete_user, name='delete_user'),
    path('delete/book/<int:pk>/', views.delete_book, name='delete_book'),
    path('delete/course/<int:pk>/', views.delete_course, name='delete_course'),
    path('delete/category/<int:pk>/', views.delete_category, name='delete_category'),
    
     # ИСЛОҲ: admin_give_access ба ҷои give_access
    path('admin/give-access/', views.admin_give_access, name='admin_give_access'),
    
    # Дигар урлҳо
    path('admin/access-list/', views.admin_access_list, name='admin_access_list'),
    path('admin/revoke-access/<int:request_id>/', views.revoke_access, name='revoke_access'),
    # Профил
    path('profile/edit/', views.profile_edit, name='profile_edit'),
    path('admin/block-students/', views.admin_block_students, name='admin_block_students'),
    path('admin/students-list/', views.admin_students_list, name='admin_students_list'),
    
    
    
    path('admin/statistics/', views.admin_statistics, name='admin_statistics'),
    path('admin/access-history/', views.admin_access_history, name='admin_access_history'),
    path('admin/visit-history/', views.admin_visit_history, name='admin_visit_history'),
    
    # Таърихи дастрасӣ (барои дидани ҳамаи дастрасиҳо)
    path('admin/access-history/', views.admin_access_history, name='admin_access_history'),
    
    # Додани дастрасӣ
    path('admin/give-access/', views.admin_give_access, name='admin_give_access'),
    
    # Рӯйхати дастрасӣ (агар лозим бошад)
    path('admin/access-list/', views.admin_access_list, name='admin_access_list'),

    path('admin/give-access/', views.admin_give_access, name='admin_give_access'),
    path('admin/access-list/', views.admin_access_list, name='admin_access_list'),
    path('admin/revoke-access/<int:access_id>/', views.revoke_access, name='revoke_access'),
    
    # Китобҳои донишҷӯ
    path('read-book/<int:book_id>/', views.read_book_with_access, name='read_book_with_access'),
    path('student/books/', views.student_book_list, name='student_books'),
    path('student/books/', views.student_book_list, name='student_book_list'),
    # Блок ва озод кардан
    path('admin/unblock-user/<int:user_id>/', views.unblock_user, name='unblock_user'),
]
