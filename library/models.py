from django.db import models

class BookRequest(models.Model):
    REQUEST_TYPE_CHOICES = [
        ('borrow', 'Borrow'),
        ('return', 'Return'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    book = models.ForeignKey('Book', on_delete=models.CASCADE)
    member = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    request_type = models.CharField(max_length=10, choices=REQUEST_TYPE_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    request_time = models.DateTimeField(auto_now_add=True)
    issue_record = models.ForeignKey('IssueRecord', on_delete=models.SET_NULL, null=True, blank=True)
    penalty = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return f"{self.member.username} - {self.get_request_type_display()} {self.book.title} ({self.status})"
from django.db import models
from django.contrib.auth.models import User
from datetime import datetime

class Book(models.Model):
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    publisher = models.CharField(max_length=255, blank=True)
    isbn = models.CharField(max_length=13, blank=True)
    genre = models.CharField(max_length=100, blank=True)
    department = models.CharField(max_length=100, blank=True)
    language = models.CharField(max_length=50, blank=True)
    total_copies = models.IntegerField()
    available_copies = models.IntegerField()
    cover_image = models.ImageField(upload_to='library/book_covers/', blank=True, null=True)

    def __str__(self):
        return f"{self.title} by {self.author}"

class IssueRecord(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    book_copy = models.ForeignKey('BookCopy', on_delete=models.CASCADE, null=True)
    member = models.ForeignKey(User, on_delete=models.CASCADE)
    issue_date = models.DateTimeField(auto_now_add=True)
    due_date = models.DateTimeField()
    return_date = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.book.title} issued to {self.member.username}"
    
    @property
    def days_overdue(self):
        """Calculate days overdue for unreturned books"""
        if self.return_date is None and self.due_date:
            from django.utils import timezone
            if timezone.now() > self.due_date:
                return (timezone.now() - self.due_date).days
        return 0
class BookCopy(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    accession_number = models.CharField(max_length=20, unique=True, blank=True)
    status = models.CharField(max_length=20, choices=[('available', 'Available'), ('borrowed', 'Borrowed'), ('lost', 'Lost'), ('damaged', 'Damaged')], default='available')
    shelf_location = models.CharField(max_length=100, blank=True)
    def save(self, *args, **kwargs):
        if not self.accession_number:
            last_copy = BookCopy.objects.filter(book=self.book).order_by('id').last()
            if last_copy and last_copy.accession_number:
                try:
                    base, num = last_copy.accession_number.rsplit('-', 1)
                    new_num = int(num) + 1
                    self.accession_number = f"{base}-{new_num}"
                except ValueError:
                    self.accession_number = f"{self.book.id}-{BookCopy.objects.filter(book=self.book).count() + 1}"
            else:
                self.accession_number = f"{self.book.id}-1"
        super().save(*args, **kwargs)
    def __str__(self):
        return f"{self.book.title} - {self.accession_number}"

class MembershipPlan(models.Model):
    name = models.CharField(max_length=50)
    borrow_limit = models.PositiveIntegerField(default=3)
    duration_days = models.PositiveIntegerField(default=30)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    
    def __str__(self):
        return self.name

class Member(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    membership_plan = models.ForeignKey(MembershipPlan, on_delete=models.SET_NULL, null=True, blank=True)
    address = models.TextField(blank=True)
    phone_number = models.CharField(max_length=20, blank=True)
    mobile = models.CharField(max_length=15, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    
    def __str__(self):
        return self.user.username

class Fine(models.Model):
    member = models.ForeignKey(User, on_delete=models.CASCADE)
    issue_record = models.ForeignKey(IssueRecord, on_delete=models.CASCADE, null=True)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    reason = models.CharField(max_length=255)
    paid = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    paid_date = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.member.username} - {self.amount}"

class Reservation(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    member = models.ForeignKey(User, on_delete=models.CASCADE)
    reservation_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=[('pending', 'Pending'), ('ready', 'Ready for Pickup'), ('completed', 'Completed'), ('cancelled', 'Cancelled')], default='pending')
    
    def __str__(self):
        return f"{self.book.title} reserved by {self.member.username}"

class MembershipPayment(models.Model):
    PAYMENT_MODES = [
        ('cash', 'Cash'),
        ('cheque', 'Cheque'),
    ]
    STATUS_CHOICES = [
        ('paid', 'Paid'),
        ('unpaid', 'Unpaid'),
    ]
    member = models.ForeignKey(User, on_delete=models.CASCADE, related_name='membership_payments')
    plan = models.ForeignKey(MembershipPlan, on_delete=models.SET_NULL, null=True, blank=True)
    amount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='unpaid')
    payment_date = models.DateTimeField(null=True, blank=True)
    mode = models.CharField(max_length=10, choices=PAYMENT_MODES, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-payment_date', '-created_at']

    def __str__(self):
        return f"{self.member.username} - {self.status} ({self.mode or 'n/a'})"
