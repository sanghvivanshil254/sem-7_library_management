
from django.urls import path
from . import views
from . import session_views

urlpatterns = [
    path('borrowed_books/', views.borrowed_books, name='borrowed_books'),
    path('overdue_books/', views.overdue_books, name='overdue_books'),
    path('fines/collect/', views.collect_fines, name='collect_fines'),
    path('requests/', views.manage_requests, name='manage_requests'),
    path('requests/process/<int:request_id>/', views.process_request, name='process_request'),
    path('requests/decline/<int:request_id>/', views.process_decline_request, name='process_decline_request'),
    path('books/manage/', views.manage_books, name='manage_books'),
    path('', views.login_view, name='index'),  # Root path redirects to login
    path('home/', views.home, name='home'),  # Homepage
    path('home/admin/', views.home_admin, name='home_admin'),
    path('home/receptionist/', views.home_receptionist, name='home_receptionist'),
    path('home/member/', views.home_member, name='home_member'),
    path('books/', views.book_list, name='book_list'),
    path('books/add/', views.add_book, name='add_book'),
    path('books/edit/<int:book_id>/', views.edit_book, name='edit_book'),
    path('books/delete/<int:book_id>/', views.delete_book, name='delete_book'),
    path('books/<int:book_id>/copy/add-one/', views.add_one_copy, name='add_one_copy'),
    path('books/<int:book_id>/copy/remove-one/', views.remove_one_copy, name='remove_one_copy'),
    path('books/add-copy/<int:book_id>/', views.add_book_copy, name='add_book_copy'),
    path('books/bulk-upload/', views.bulk_book_upload, name='bulk_book_upload'),
    path('books/export-csv/', views.export_books_csv, name='export_books_csv'),
    path('books/reserve/<int:book_id>/', views.reserve_book, name='reserve_book'),
    path('fines/collect/<int:fine_id>/', views.collect_fine_action, name='collect_fine_action'),
    path('fines/waive/<int:fine_id>/', views.waive_fine_action, name='waive_fine_action'),
    path('members/', views.member_list, name='member_list'),
    path('members/profile/<int:member_id>/', views.member_profile, name='member_profile'),
    path('members/manage/', views.manage_users, name='manage_users'),
    path('members/action/<int:member_id>/', views.manage_member_action, name='manage_member_action'),
    
    # Receptionist/Librarian management
    path('receptionists/', views.manage_receptionists, name='manage_receptionists'),
    path('librarians/register/', views.register_librarian, name='register_librarian'),
    path('librarians/edit/<int:librarian_id>/', views.edit_librarian, name='edit_librarian'),
    path('librarians/delete/<int:librarian_id>/', views.delete_librarian, name='delete_librarian'),
    
    path('issue/', views.issue_book, name='issue_book'),
    path('issued/', views.issued_books, name='issued_books'),
    path('issued/export-csv/', views.export_issues_csv, name='export_issues_csv'),
    path('return/<int:issue_id>/', views.return_book, name='return_book'),
    
    path('api/borrow/<int:book_id>/', views.borrow_book, name='borrow_book_api'),
    path('api/return/<int:book_id>/', views.return_book_api, name='return_book_api'),
    path('api/return-issue/<int:issue_id>/', views.return_issue_api, name='return_issue_api'),
    
    # Membership plans
    path('membership-plans/', views.manage_membership_plans, name='manage_membership_plans'),
    path('membership-plans/edit/<int:plan_id>/', views.edit_membership_plan, name='edit_membership_plan'),
    path('membership-plans/delete/<int:plan_id>/', views.delete_membership_plan, name='delete_membership_plan'),
    
    # Fines
    path('fines/', views.manage_fines, name='manage_fines'),
    path('fines/pay/<int:fine_id>/', views.pay_fine, name='pay_fine'),
    
    # Reservations
    path('reservations/', views.manage_reservations, name='manage_reservations'),
    path('reservations/cancel/<int:reservation_id>/', views.cancel_reservation, name='cancel_reservation'),
    path('reservations/update/<int:reservation_id>/', views.update_reservation, name='update_reservation'),
    
    # Reports
    path('reports/', views.reports, name='reports'),
    
    # Session and Cookie views
    path('preferences/', session_views.user_preferences, name='user_preferences'),
    path('activity/', session_views.track_user_activity, name='track_user_activity'),
    path('session-info/', session_views.session_info, name='session_info'),
    path('clear-session/', session_views.clear_session_data, name='clear_session_data'),
    path('search-history/', session_views.book_search_history, name='search_history'),
    
    # Auth URLs
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
]
