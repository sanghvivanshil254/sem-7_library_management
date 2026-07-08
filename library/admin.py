from django.contrib import admin
from .models import Book, IssueRecord, BookCopy, Member, Fine, Reservation, MembershipPlan

# Enhanced Book Admin with filters
@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'publisher', 'genre', 'department', 'total_copies', 'available_copies']
    list_filter = ['genre', 'department', 'language', 'publisher']  # REQUIRED: Admin filters
    search_fields = ['title', 'author', 'isbn', 'publisher']
    ordering = ['title']
    list_per_page = 20
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'author', 'publisher', 'isbn')
        }),
        ('Classification', {
            'fields': ('genre', 'department', 'language')
        }),
        ('Copies Management', {
            'fields': ('total_copies', 'available_copies')
        }),
        ('Media', {
            'fields': ('cover_image',)
        }),
    )

# Enhanced IssueRecord Admin with filters
@admin.register(IssueRecord)
class IssueRecordAdmin(admin.ModelAdmin):
    list_display = ['book', 'member', 'issue_date', 'due_date', 'return_date', 'is_overdue']
    list_filter = ['issue_date', 'due_date', 'return_date']  # REQUIRED: Admin filters
    search_fields = ['book__title', 'member__username', 'member__first_name', 'member__last_name']
    date_hierarchy = 'issue_date'
    ordering = ['-issue_date']
    
    def is_overdue(self, obj):
        if obj.return_date is None and obj.due_date:
            from django.utils import timezone
            return obj.due_date < timezone.now()
        return False
    is_overdue.boolean = True
    is_overdue.short_description = 'Overdue'

# Enhanced Member Admin with filters  
@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ['user', 'membership_plan', 'phone_number', 'expiry_date', 'is_active']
    list_filter = ['membership_plan', 'expiry_date']  # REQUIRED: Admin filters
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'phone_number']
    
    def is_active(self, obj):
        if obj.expiry_date:
            from datetime import date
            return obj.expiry_date >= date.today()
        return True
    is_active.boolean = True
    is_active.short_description = 'Active Membership'

# Enhanced Fine Admin with filters
@admin.register(Fine)
class FineAdmin(admin.ModelAdmin):
    list_display = ['member', 'amount', 'reason', 'paid', 'created_at']
    list_filter = ['paid', 'created_at']  # REQUIRED: Admin filters
    search_fields = ['member__username', 'reason']
    date_hierarchy = 'created_at'
    ordering = ['-created_at']

# Basic admin for other models
@admin.register(BookCopy)
class BookCopyAdmin(admin.ModelAdmin):
    list_display = ['book', 'accession_number', 'status', 'shelf_location']
    list_filter = ['status']  # REQUIRED: Admin filters
    search_fields = ['book__title', 'accession_number']

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ['member', 'book', 'reservation_date', 'status']
    list_filter = ['status', 'reservation_date']  # REQUIRED: Admin filters
    search_fields = ['user__username', 'book__title']

@admin.register(MembershipPlan)
class MembershipPlanAdmin(admin.ModelAdmin):
    list_display = ['name', 'borrow_limit', 'duration_days', 'price']
    list_filter = ['duration_days']  # REQUIRED: Admin filters
    search_fields = ['name']

