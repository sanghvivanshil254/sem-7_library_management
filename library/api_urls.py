# API URLs for Library Management System
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import api_views

# API URL patterns - REQUIRED: REST API interface
urlpatterns = [
    # Book API endpoints
    path('books/', api_views.BookListCreateAPIView.as_view(), name='api_book_list'),
    path('books/<int:pk>/', api_views.BookDetailAPIView.as_view(), name='api_book_detail'),
    path('books/statistics/', api_views.book_statistics, name='api_book_statistics'),
    
    # Borrow/Return API endpoints
    path('books/<int:book_id>/borrow/', api_views.borrow_book_api, name='api_borrow_book'),
    path('issues/<int:issue_id>/return/', api_views.return_book_api, name='api_return_book'),
    
    # Issue Records API
    path('issues/', api_views.IssueRecordListAPIView.as_view(), name='api_issue_list'),
    
    # Member API endpoints
    path('members/', api_views.MemberListAPIView.as_view(), name='api_member_list'),
    path('profile/', api_views.member_profile_api, name='api_member_profile'),
    
    # Fine API endpoints
    path('fines/', api_views.FineListAPIView.as_view(), name='api_fine_list'),
    
    # Book Request API endpoints
    path('requests/', api_views.BookRequestListAPIView.as_view(), name='api_request_list'),
]