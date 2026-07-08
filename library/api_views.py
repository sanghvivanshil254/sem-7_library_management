# REST API Views for Library Management System
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .models import Book, IssueRecord, Member, Fine, BookRequest
from .serializers import (
    BookSerializer, BookDetailSerializer, IssueRecordSerializer,
    MemberSerializer, FineSerializer, BookRequestSerializer
)

# Book API Views - REQUIRED: REST API interface of user defined model
class BookListCreateAPIView(generics.ListCreateAPIView):
    """
    GET: List all books with search and filter capabilities
    POST: Create a new book (Admin only)
    """
    queryset = Book.objects.all()
    serializer_class = BookSerializer
    
    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser()]
        return [IsAuthenticated()]
    
    def get_queryset(self):
        queryset = Book.objects.all()
        
        # Search functionality
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(
                models.Q(title__icontains=search) |
                models.Q(author__icontains=search) |
                models.Q(genre__icontains=search)
            )
        
        # Filter by genre
        genre = self.request.query_params.get('genre', None)
        if genre:
            queryset = queryset.filter(genre=genre)
        
        # Filter by availability
        available = self.request.query_params.get('available', None)
        if available == 'true':
            queryset = queryset.filter(available_copies__gt=0)
        elif available == 'false':
            queryset = queryset.filter(available_copies=0)
            
        return queryset.order_by('title')

class BookDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET: Retrieve a specific book
    PUT/PATCH: Update a book (Admin only)
    DELETE: Delete a book (Admin only)
    """
    queryset = Book.objects.all()
    serializer_class = BookDetailSerializer
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsAdminUser()]
        return [IsAuthenticated()]

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def book_statistics(request):
    """
    GET: Get book statistics
    """
    from django.db.models import Count
    
    stats = {
        'total_books': Book.objects.count(),
        'available_books': Book.objects.filter(available_copies__gt=0).count(),
        'borrowed_books': IssueRecord.objects.filter(return_date__isnull=True).count(),
        'genres': Book.objects.values('genre').annotate(count=Count('genre')),
        'popular_books': Book.objects.annotate(
            borrow_count=Count('issuerecord')
        ).order_by('-borrow_count')[:5]
    }
    
    return Response(stats)

# Issue Record API Views
class IssueRecordListAPIView(generics.ListAPIView):
    """
    GET: List issue records with filtering
    """
    serializer_class = IssueRecordSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        
        # If staff, show all records, otherwise show only user's records
        if user.is_staff:
            queryset = IssueRecord.objects.all()
        else:
            queryset = IssueRecord.objects.filter(member=user)
        
        # Filter by status
        status_filter = self.request.query_params.get('status', None)
        if status_filter == 'active':
            queryset = queryset.filter(return_date__isnull=True)
        elif status_filter == 'returned':
            queryset = queryset.filter(return_date__isnull=False)
        elif status_filter == 'overdue':
            from django.utils import timezone
            queryset = queryset.filter(
                return_date__isnull=True,
                due_date__lt=timezone.now()
            )
        
        return queryset.order_by('-issue_date')

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def borrow_book_api(request, book_id):
    """
    POST: Request to borrow a book
    """
    try:
        book = get_object_or_404(Book, id=book_id)
        user = request.user
        
        # Check if user has member profile
        try:
            member = Member.objects.get(user=user)
        except Member.DoesNotExist:
            return Response(
                {'error': 'Member profile not found'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check borrow limit
        current_issues = IssueRecord.objects.filter(
            member=user, 
            return_date__isnull=True
        ).count()
        
        borrow_limit = getattr(member.membership_plan, 'borrow_limit', 3) or 3
        if current_issues >= borrow_limit:
            return Response(
                {'error': f'Borrow limit of {borrow_limit} reached'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check availability
        if book.available_copies <= 0:
            return Response(
                {'error': 'Book not available'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create borrow request
        book_request = BookRequest.objects.create(
            book=book,
            member=user,
            request_type='borrow'
        )
        
        return Response({
            'message': 'Borrow request submitted successfully',
            'request_id': book_request.id
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response(
            {'error': str(e)}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def return_book_api(request, issue_id):
    """
    POST: Request to return a book
    """
    try:
        issue_record = get_object_or_404(
            IssueRecord, 
            id=issue_id, 
            member=request.user,
            return_date__isnull=True
        )
        
        # Create return request
        book_request = BookRequest.objects.create(
            book=issue_record.book,
            member=request.user,
            request_type='return',
            issue_record=issue_record
        )
        
        return Response({
            'message': 'Return request submitted successfully',
            'request_id': book_request.id
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response(
            {'error': str(e)}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

# Member API Views
class MemberListAPIView(generics.ListAPIView):
    """
    GET: List all members (Staff only)
    """
    queryset = Member.objects.all()
    serializer_class = MemberSerializer
    permission_classes = [IsAdminUser]

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def member_profile_api(request):
    """
    GET: Get current user's member profile
    """
    try:
        member = Member.objects.get(user=request.user)
        serializer = MemberSerializer(member)
        
        # Add additional stats
        data = serializer.data
        data['stats'] = {
            'active_books': IssueRecord.objects.filter(
                member=request.user, 
                return_date__isnull=True
            ).count(),
            'total_borrowed': IssueRecord.objects.filter(member=request.user).count(),
            'outstanding_fines': Fine.objects.filter(
                member=request.user, 
                paid=False
            ).count()
        }
        
        return Response(data)
        
    except Member.DoesNotExist:
        return Response(
            {'error': 'Member profile not found'}, 
            status=status.HTTP_404_NOT_FOUND
        )

# Fine API Views
class FineListAPIView(generics.ListAPIView):
    """
    GET: List fines for current user or all fines for staff
    """
    serializer_class = FineSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Fine.objects.all()
        return Fine.objects.filter(member=user)

# Book Request API Views
class BookRequestListAPIView(generics.ListAPIView):
    """
    GET: List book requests
    """
    serializer_class = BookRequestSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            queryset = BookRequest.objects.all()
        else:
            queryset = BookRequest.objects.filter(member=user)
        
        # Filter by status
        status_filter = self.request.query_params.get('status', None)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        return queryset.order_by('-request_time')