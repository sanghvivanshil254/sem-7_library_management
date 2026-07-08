# REST API Serializers for Library Management System
from rest_framework import serializers
from .models import Book, IssueRecord, Member, Fine, BookRequest, BookCopy, MembershipPlan
from django.contrib.auth.models import User

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'is_staff']

class BookSerializer(serializers.ModelSerializer):
    """
    Serializer for Book model - REQUIRED: REST API interface of user defined model
    """
    class Meta:
        model = Book
        fields = [
            'id', 'title', 'author', 'publisher', 'isbn', 
            'genre', 'department', 'language', 'total_copies', 
            'available_copies', 'cover_image'
        ]
        
    def validate_isbn(self, value):
        """Custom validation for ISBN"""
        if value and len(value) != 13:
            raise serializers.ValidationError("ISBN must be exactly 13 digits")
        return value
    
    def validate_total_copies(self, value):
        """Ensure total copies is positive"""
        if value < 0:
            raise serializers.ValidationError("Total copies must be non-negative")
        return value

class BookDetailSerializer(BookSerializer):
    """Extended serializer with additional details"""
    borrowed_count = serializers.SerializerMethodField()
    is_available = serializers.SerializerMethodField()
    
    class Meta(BookSerializer.Meta):
        fields = BookSerializer.Meta.fields + ['borrowed_count', 'is_available']
    
    def get_borrowed_count(self, obj):
        return IssueRecord.objects.filter(book=obj, return_date__isnull=True).count()
    
    def get_is_available(self, obj):
        return obj.available_copies > 0

class MembershipPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = MembershipPlan
        fields = ['id', 'name', 'borrow_limit', 'duration_days', 'price']

class MemberSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    membership_plan = MembershipPlanSerializer(read_only=True)
    
    class Meta:
        model = Member
        fields = [
            'id', 'user', 'membership_plan', 'address', 
            'phone_number', 'mobile', 'expiry_date'
        ]

class IssueRecordSerializer(serializers.ModelSerializer):
    book = BookSerializer(read_only=True)
    member = UserSerializer(read_only=True)
    days_overdue = serializers.SerializerMethodField()
    
    class Meta:
        model = IssueRecord
        fields = [
            'id', 'book', 'member', 'issue_date', 'due_date', 
            'return_date', 'days_overdue'
        ]
    
    def get_days_overdue(self, obj):
        if obj.return_date is None and obj.due_date:
            from django.utils import timezone
            if timezone.now() > obj.due_date:
                return (timezone.now() - obj.due_date).days
        return 0

class FineSerializer(serializers.ModelSerializer):
    member = UserSerializer(read_only=True)
    issue_record = IssueRecordSerializer(read_only=True)
    
    class Meta:
        model = Fine
        fields = [
            'id', 'member', 'issue_record', 'amount', 
            'reason', 'paid', 'created_at', 'paid_date'
        ]

class BookRequestSerializer(serializers.ModelSerializer):
    book = BookSerializer(read_only=True)
    member = UserSerializer(read_only=True)
    
    class Meta:
        model = BookRequest
        fields = [
            'id', 'book', 'member', 'request_type', 'status', 
            'request_time', 'penalty'
        ]

class BookCopySerializer(serializers.ModelSerializer):
    book = BookSerializer(read_only=True)
    
    class Meta:
        model = BookCopy
        fields = ['id', 'book', 'accession_number', 'status', 'shelf_location']