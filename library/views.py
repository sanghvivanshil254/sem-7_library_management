
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST
from django.http import JsonResponse

# Waive a specific fine via POST
from .models import Fine
@login_required
@user_passes_test(lambda u: is_staff(u) or u.is_superuser)
@require_POST
def waive_fine_action(request, fine_id):
    try:
        fine = Fine.objects.get(id=fine_id, paid=False)
        fine.paid = True
        fine.amount = 0
        fine.save(update_fields=['paid', 'amount'])
        return JsonResponse({'status': 'success', 'message': 'Fine waived.'})
    except Fine.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Fine not found.'}, status=404)

# Collect a specific fine via POST
from .models import Fine
@login_required
@user_passes_test(lambda u: is_staff(u) or u.is_superuser)
@require_POST
def collect_fine_action(request, fine_id):
    try:
        fine = Fine.objects.get(id=fine_id, paid=False)
        fine.paid = True
        fine.save(update_fields=['paid'])
        return JsonResponse({'status': 'success', 'message': 'Fine collected.'})
    except Fine.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Fine not found.'}, status=404)
# Reports view
from django.shortcuts import render
from django.utils import timezone
from .models import Book, Member, IssueRecord

def reports(request):
    # Get actual counts from database
    total_books = Book.objects.count()
    total_members = Member.objects.count()
    
    # Get overdue books (issued but not returned and past due date)
    overdue_books_count = IssueRecord.objects.filter(
        return_date__isnull=True,
        due_date__lt=timezone.now()
    ).count()
    
    # Get list of overdue books for display
    overdue_books = IssueRecord.objects.filter(
        return_date__isnull=True,
        due_date__lt=timezone.now()
    ).select_related('book', 'member')
    
    context = {
        'total_books': total_books,
        'total_members': total_members,
        'overdue_books': overdue_books_count,
        'overdue_books_list': overdue_books,
    }
    return render(request, 'library/reports.html', context)
from django.contrib.auth.decorators import login_required, user_passes_test, permission_required
from django.views.decorators.http import require_POST

@login_required
@user_passes_test(lambda u: is_staff(u) or u.is_superuser)
def collect_fines(request):
    from .models import Fine
    pending_fines = Fine.objects.filter(paid=False).select_related('issue_record', 'member', 'issue_record__book').order_by('-created_at')
    return render(request, 'library/collect_fines.html', {'pending_fines': pending_fines})

@login_required
@user_passes_test(lambda u: is_staff(u) or u.is_superuser)
@require_POST
def process_decline_request(request, request_id):
    from .models import BookRequest
    try:
        book_request = BookRequest.objects.get(id=request_id)
        if book_request.status != 'pending':
            return JsonResponse({'status': 'error', 'message': 'Request already processed.'}, status=400)
        book_request.status = 'rejected'
        book_request.processed_time = timezone.now()
        book_request.save()
        return JsonResponse({'status': 'success', 'message': 'Request declined.'})
    except BookRequest.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Request not found.'}, status=404)



# Receptionist: View and process pending book requests (moved after helper functions)
@login_required
@user_passes_test(lambda u: is_staff(u) or u.is_superuser)
def manage_requests(request):
    from .models import BookRequest
    pending_requests = BookRequest.objects.filter(status='pending').select_related('book', 'member', 'issue_record').order_by('-request_time')
    return render(request, 'library/manage_requests.html', {'pending_requests': pending_requests})

@login_required
@user_passes_test(lambda u: is_staff(u) or u.is_superuser)
@require_POST
def process_request(request, request_id):
    from .models import BookRequest, IssueRecord, BookCopy, Fine, Reservation
    import decimal
    book_request = BookRequest.objects.select_related('book', 'member', 'issue_record').get(id=request_id)
    if book_request.status != 'pending':
        return JsonResponse({'status': 'error', 'message': 'Request already processed.'}, status=400)
    if book_request.request_type == 'borrow':
        # Process borrow: assign a copy, create IssueRecord
        book = book_request.book
        member = book_request.member
        if book.available_copies > 0:
            book_copy = BookCopy.objects.filter(book=book, status='available').first()
            if not book_copy:
                return JsonResponse({'status': 'error', 'message': 'No available copy.'}, status=400)
            book_copy.status = 'borrowed'
            book_copy.save()
            book.available_copies -= 1
            book.save()
            # Use member's plan for due date
            member_obj = getattr(member, 'member', None)
            duration_days = getattr(getattr(member_obj, 'membership_plan', None), 'duration_days', 14) or 14
            due_date = timezone.now() + timedelta(days=duration_days)
            issue_record = IssueRecord.objects.create(
                book=book,
                book_copy=book_copy,
                member=member,
                due_date=due_date
            )
            # Remove any reservations for this user and book
            Reservation.objects.filter(member=member, book=book).delete()
            book_request.status = 'accepted'
            book_request.issue_record = issue_record
            book_request.processed_time = timezone.now()
            book_request.save()
            return JsonResponse({'status': 'success', 'message': 'Borrow request accepted.'})
        else:
            return JsonResponse({'status': 'error', 'message': 'No available copies.'}, status=400)
    elif book_request.request_type == 'return':
        # Process return: update IssueRecord, BookCopy, Book, calculate fine if overdue
        issue_record = book_request.issue_record
        if not issue_record or issue_record.return_date:
            return JsonResponse({'status': 'error', 'message': 'Invalid or already returned.'}, status=400)
        book = issue_record.book
        book_copy = issue_record.book_copy
        book_copy.status = 'available'
        book_copy.save()
        book.available_copies += 1
        book.save()
        return_date = timezone.now()
        issue_record.return_date = return_date
        issue_record.save()
        # Fine calculation
        expected_return_by = issue_record.issue_date + timedelta(days=LOAN_PERIOD_DAYS)
        penalty = None
        if expected_return_by < return_date:
            days_late = (return_date.date() - expected_return_by.date()).days
            fine_amount = days_late * 5
            Fine.objects.create(
                issue_record=issue_record,
                member=issue_record.member,
                amount=fine_amount,
                reason=f'Late return by {days_late} days (Allowed {LOAN_PERIOD_DAYS} days)'
            )
            penalty = fine_amount
        # Reservation notification (if any)
        reservation = Reservation.objects.filter(book=book).order_by('reservation_date').first()
        if reservation:
            reservation.status = 'ready'
            reservation.save()
        book_request.status = 'accepted'
        book_request.penalty = penalty
        book_request.processed_time = timezone.now()
        book_request.save()
        return JsonResponse({'status': 'success', 'message': 'Return request accepted.'})
    else:
        return JsonResponse({'status': 'error', 'message': 'Unknown request type.'}, status=400)
from django.shortcuts import render, redirect, get_object_or_404
from .models import Book, IssueRecord, BookCopy, MembershipPlan, Member, Fine, Reservation, MembershipPayment
from django.utils import timezone
LOAN_PERIOD_DAYS = 14  # Fixed loan / return window
from datetime import datetime, timedelta
from django.contrib.auth.decorators import login_required, user_passes_test, permission_required
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from .forms import (RegisterForm, BookForm, BookCopyForm, MembershipPlanForm, MemberForm, 
                    FineForm, ReservationForm, BulkBookUploadForm, UserRoleForm,
                    LibrarianRegistrationForm, LibrarianEditForm)
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.models import User, Group
from django.db.models import Q, Sum, Count
import csv
import io
from django.contrib import messages

# Helper functions
def is_admin(user):
    return user.groups.filter(name='Admin').exists()

def is_receptionist(user):
    return user.groups.filter(name='Receptionist').exists()

def is_staff(user):
    return user.groups.filter(name__in=['Admin', 'Receptionist']).exists()

# Staff (Admin or Receptionist): Manage Books dashboard page
@login_required
@user_passes_test(lambda u: is_staff(u) or u.is_superuser)
def manage_books(request):
    # Stats
    total_books = Book.objects.count()
    borrowed_books = IssueRecord.objects.filter(return_date__isnull=True).count()
    overdue_books = IssueRecord.objects.filter(return_date__isnull=True, due_date__lt=timezone.now()).count()
    stats = {
        'total_books': total_books,
        'borrowed_books': borrowed_books,
        'overdue_books': overdue_books,
    }
    # Search
    q = request.GET.get('q', '').strip()
    books = Book.objects.all()
    if q:
        books = books.filter(Q(title__icontains=q) | Q(author__icontains=q) | Q(publisher__icontains=q) | Q(isbn__icontains=q))
    # Annotate borrowed status
    borrowed_ids = set(IssueRecord.objects.filter(return_date__isnull=True).values_list('book_id', flat=True))
    for book in books:
        book.is_borrowed = book.id in borrowed_ids
    context = {
        'stats': stats,
        'books': books,
        'request': request,
    }
    return render(request, 'library/manage_books.html', context)

@login_required
@require_POST
def add_one_copy(request, book_id):
    if not (is_staff(request.user) or request.user.is_superuser):
        return JsonResponse({'status': 'error', 'message': 'Permission denied'}, status=403)
    book = get_object_or_404(Book, id=book_id)
    BookCopy.objects.create(book=book)
    book.total_copies += 1
    book.available_copies += 1
    book.save(update_fields=['total_copies', 'available_copies'])
    return JsonResponse({'status': 'success', 'counts': {'available': book.available_copies, 'total': book.total_copies}})

@login_required
@require_POST
def remove_one_copy(request, book_id):
    if not (is_staff(request.user) or request.user.is_superuser):
        return JsonResponse({'status': 'error', 'message': 'Permission denied'}, status=403)
    book = get_object_or_404(Book, id=book_id)
    # Only remove an available copy
    copy = BookCopy.objects.filter(book=book, status='available').first()
    if not copy:
        return JsonResponse({'status': 'error', 'message': 'No available copies to remove'}, status=400)
    copy.delete()
    if book.available_copies > 0:
        book.available_copies -= 1
    if book.total_copies > 0:
        book.total_copies -= 1
    book.save(update_fields=['total_copies', 'available_copies'])
    return JsonResponse({'status': 'success', 'counts': {'available': book.available_copies, 'total': book.total_copies}})

# Registration view
def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Add user to Member group by default
            member_group, created = Group.objects.get_or_create(name='Member')
            user.groups.add(member_group)
            # Create Member profile
            member_plan, created = MembershipPlan.objects.get_or_create(
                name="Regular",
                defaults={'borrow_limit': 3, 'duration_days': 14, 'price': 0}
            )
            Member.objects.create(
                user=user,
                membership_plan=member_plan,
                mobile=form.cleaned_data['mobile']
            )
            messages.success(request, 'Account created successfully! Please login.')
            return redirect('login')
    else:
        form = RegisterForm()
    return render(request, 'library/register.html', {'form': form})

# Login view
def login_view(request):
    if request.user.is_authenticated:
        user = request.user
        if user.is_superuser:
            return redirect('home_admin')
        # Redirect based on group
        if is_admin(user):
            return redirect('home_admin')
        elif is_receptionist(user):
            return redirect('home_receptionist')
        else:
            return redirect('home_member')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if user.is_superuser:
                return redirect('home_admin')
            # Redirect based on group
            if is_admin(user):
                return redirect('home_admin')
            elif is_receptionist(user):
                return redirect('home_receptionist')
            else:
                return redirect('home_member')
    else:
        form = AuthenticationForm()
    return render(request, 'library/login.html', {'form': form})

# Edit Book
@login_required
def edit_book(request, book_id):
    if not (is_staff(request.user) or request.user.is_superuser):
        messages.error(request, 'You do not have permission to edit books.')
        return redirect('home')
    book = get_object_or_404(Book, id=book_id)
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES, instance=book)
        if form.is_valid():
            form.save()
            messages.success(request, 'Book updated successfully.')
            return redirect('manage_books')
    else:
        form = BookForm(instance=book)
    return render(request, 'library/add_book.html', {'form': form, 'edit_mode': True})

# Delete Book
@login_required
def delete_book(request, book_id):
    if not (is_staff(request.user) or request.user.is_superuser):
        messages.error(request, 'You do not have permission to delete books.')
        return redirect('home')
    book = get_object_or_404(Book, id=book_id)
    # Delete on GET or POST (link uses GET with JS confirm)
    if request.method in ['POST', 'GET']:
        title = book.title
        book.delete()
        messages.success(request, f'Book "{title}" deleted.')
        return redirect('manage_books')

# Logout view
def logout_view(request):
    logout(request)
    return redirect('login')

def populate_books_if_empty():
    if Book.objects.exists():
        return

    books_data = [
        {'id': 1, 'title': 'All-of-a-Kind Family', 'author': 'Sydney Taylor', 'genre': 'Fiction', 'language': 'English', 'copies_available': 2, 'copies_total': 3, 'cover_image': 'all_of_a_kind_family.jpeg'},
        {'id': 2, 'title': 'Alvin Ho: Allergic to Girls, School, and Other Scary Things', 'author': 'Lenore Look', 'genre': 'Children', 'language': 'English', 'copies_available': 1, 'copies_total': 2, 'cover_image': 'alvin_ho_allergic_to_girls_school_and_other_scary_things.jpeg'},
        {'id': 3, 'title': 'And Tango Makes Three', 'author': 'Justin Richardson and Peter Parnell', 'genre': 'Children', 'language': 'English', 'copies_available': 3, 'copies_total': 3, 'cover_image': 'and_tango_makes_three.jpeg'},
        {'id': 4, 'title': 'Anne of Green Gables', 'author': 'L.M. Montgomery', 'genre': 'Fiction', 'language': 'English', 'copies_available': 4, 'copies_total': 5, 'cover_image': 'anne_of_green_gables.jpeg'},
        {'id': 5, 'title': 'Amelia Bedelia', 'author': 'Peggy Parish', 'genre': 'Children', 'language': 'English', 'copies_available': 5, 'copies_total': 5, 'cover_image': 'an_i_can_read_book_amelia_bedelia.jpeg'},
    ]

    for book_data in books_data:
        book = Book.objects.create(
            id=book_data['id'],
            title=book_data['title'],
            author=book_data['author'],
            genre=book_data.get('genre', ''),
            language=book_data.get('language', ''),
            total_copies=book_data['copies_total'],
            available_copies=book_data['copies_available'],
            cover_image=book_data['cover_image']
        )
        # Create book copies
        for i in range(book_data['copies_total']):
            BookCopy.objects.create(book=book)

@login_required
def book_list(request):
    populate_books_if_empty()
    
    books = Book.objects.order_by('title')
    query = request.GET.get('q')
    genre_filter = request.GET.get('genre', '')
    language_filter = request.GET.get('language', '')
    
    if query:
        books = books.filter(
            Q(title__icontains=query) |
            Q(author__icontains=query) |
            Q(publisher__icontains=query) |
            Q(genre__icontains=query) |
            Q(language__icontains=query)
        )
        
    if genre_filter:
        books = books.filter(genre=genre_filter)
        
    if language_filter:
        books = books.filter(language=language_filter)
    
    # Get available genres and languages for filter dropdowns
    genres = Book.objects.values_list('genre', flat=True).distinct()
    languages = Book.objects.values_list('language', flat=True).distinct()
    
    context = {
        'books': books,
        'search_query': query,
        'genres': genres,
        'languages': languages,
        'selected_genre': genre_filter,
        'selected_language': language_filter,
        'is_admin': is_admin(request.user),
        'is_receptionist': is_receptionist(request.user),
    }
    return render(request, 'library/book_list.html', context)


@login_required
@require_POST
@csrf_exempt

def borrow_book(request, book_id):
    try:
        book = Book.objects.get(id=book_id)
        user = request.user
        member = Member.objects.get(user=user)

        # Ensure member has a membership plan; assign default if missing
        if not member.membership_plan:
            default_plan, _ = MembershipPlan.objects.get_or_create(
                name="Regular", defaults={'borrow_limit': 3, 'duration_days': 14, 'price': 0}
            )
            member.membership_plan = default_plan
            member.save(update_fields=['membership_plan'])

        # Check if user has reached borrow limit
        current_issues = IssueRecord.objects.filter(member=user, return_date__isnull=True).count()
        borrow_limit = getattr(member.membership_plan, 'borrow_limit', 3) or 3
        if current_issues >= borrow_limit:
            return JsonResponse({
                'status': 'error',
                'message': f'You have reached your borrow limit of {borrow_limit} books'
            }, status=400)

        # Check if book has available copies
        if book.available_copies > 0:
            # Create a pending BookRequest for borrow
            from .models import BookRequest
            BookRequest.objects.create(
                book=book,
                member=user,
                request_type='borrow',
            )
            return JsonResponse({'status': 'success', 'message': 'Borrow request submitted and pending approval.'})
        else:
            return JsonResponse({'status': 'error', 'message': 'Book not available'}, status=400)
    except Book.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Book not found'}, status=404)
    except Member.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Member profile not found'}, status=404)

@login_required
@require_POST
@csrf_exempt

def return_book_api(request, book_id):
    try:
        book = Book.objects.get(id=book_id)
        issue_record = IssueRecord.objects.filter(
            book=book, 
            member=request.user, 
            return_date__isnull=True
        ).first()
        if issue_record:
            from .models import BookRequest
            BookRequest.objects.create(
                book=book,
                member=request.user,
                request_type='return',
                issue_record=issue_record
            )
            return JsonResponse({'status': 'success', 'message': 'Return request submitted and pending approval.'})
        else:
            return JsonResponse({'status': 'error', 'message': 'No active issue record found for this book'}, status=400)
    except Book.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Book not found'}, status=404)


@login_required
@require_POST
@csrf_exempt
def return_issue_api(request, issue_id):
    """Return a book by IssueRecord id (member self-service)."""
    try:
        issue_record = IssueRecord.objects.get(id=issue_id, member=request.user, return_date__isnull=True)
        book = issue_record.book

        # Update copy & book counts
        book_copy = issue_record.book_copy
        book_copy.status = 'available'
        book_copy.save()
        book.available_copies += 1
        book.save()

        return_date = timezone.now()
        issue_record.return_date = return_date
        issue_record.save()

        expected_return_by = issue_record.issue_date + timedelta(days=LOAN_PERIOD_DAYS)
        late_payload = None
        if expected_return_by < return_date:
            days_late = (return_date.date() - expected_return_by.date()).days
            fine_amount = days_late * 5
            Fine.objects.create(
                issue_record=issue_record,
                member=request.user,
                amount=fine_amount,
                reason=f'Late return by {days_late} days (Allowed {LOAN_PERIOD_DAYS} days)'
            )
            late_payload = { 'amount': fine_amount, 'days_late': days_late }

        # Reservation notification (if any)
        reservation = Reservation.objects.filter(book=book).order_by('reservation_date').first()
        if reservation:
            reservation.status = 'ready'
            reservation.save()

        resp = { 'status': 'success', 'book': { 'id': book.id, 'available_copies': book.available_copies } }
        if late_payload:
            resp['fine'] = late_payload
        return JsonResponse(resp)
    except IssueRecord.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Active issue not found for this record'}, status=404)


@login_required
def issued_books(request):
    user = request.user
    
    # For staff, show all issued books with filtering options
    if is_staff(user):
        query = request.GET.get('q', '')
        status_filter = request.GET.get('status', 'active')
        sort_mode = request.GET.get('sort', '')
        
        if status_filter == 'all':
            records = IssueRecord.objects.all()
        elif status_filter == 'overdue':
            records = IssueRecord.objects.filter(return_date__isnull=True, due_date__lt=timezone.now())
        elif status_filter == 'returned':
            records = IssueRecord.objects.filter(return_date__isnull=False)
        else:  # active
            records = IssueRecord.objects.filter(return_date__isnull=True)

        if query:
            records = records.filter(
                Q(book__title__icontains=query) |
                Q(member__username__icontains=query) |
                Q(member__first_name__icontains=query) |
                Q(member__last_name__icontains=query) |
                Q(book_copy__accession_number__icontains=query)
            )

        records = records.order_by('-issue_date')

        now_ts = timezone.now()
        for r in records:
            r.return_by = r.issue_date + timedelta(days=LOAN_PERIOD_DAYS)
            r.is_overdue = (r.return_date is None and r.return_by < now_ts)
            if r.is_overdue:
                r.overdue_days = (now_ts.date() - r.return_by.date()).days
                r.fine_preview = r.overdue_days * 5
            else:
                r.overdue_days = 0
                r.fine_preview = 0

        if sort_mode == 'overdue':
            records = sorted(records, key=lambda r: (not r.is_overdue, -r.issue_date.timestamp()))

        return render(request, 'library/issued_books.html', {
            'records': records,
            'status_filter': status_filter,
            'sort_mode': sort_mode,
            'query': query,
            'is_staff': True,
            'fine_rate': 5
        })
    
    # For members, show only their issued books
    else:
        active_records = IssueRecord.objects.filter(
            member=user,
            return_date__isnull=True
        ).order_by('-issue_date')

        past_records = IssueRecord.objects.filter(
            member=user,
            return_date__isnull=False
        ).order_by('-return_date')

        status_filter = request.GET.get('status', 'active')
        sort_mode = request.GET.get('sort', '')  # 'overdue'
        if status_filter == 'returned':
            records = list(past_records)
        elif status_filter == 'overdue':
            records = list(active_records)  # will filter after annotation
        elif status_filter == 'all':
            records = list(active_records) + list(past_records)
        else:  # active
            records = list(active_records)

        # Annotate overdue info using fixed 14-day window
        now_ts = timezone.now()
        for r in records:
            r.return_by = r.issue_date + timedelta(days=LOAN_PERIOD_DAYS)
            r.is_overdue = (r.return_date is None and r.return_by < now_ts)
            if r.is_overdue:
                r.overdue_days = (now_ts.date() - r.return_by.date()).days
                r.fine_preview = r.overdue_days * 5
            else:
                r.overdue_days = 0
                r.fine_preview = 0

        if status_filter == 'overdue':
            records = [r for r in records if r.is_overdue]

        if sort_mode == 'overdue':
            records = sorted(records, key=lambda r: (not r.is_overdue, -r.issue_date.timestamp()))

        return render(request, 'library/issued_books.html', {
            'records': records,
            'status_filter': status_filter,
            'sort_mode': sort_mode,
            'is_staff': False,
            'fine_rate': 5
        })

@login_required
def member_list(request):
    if not is_staff(request.user):
        return redirect('home')
        
    query = request.GET.get('q', '')
    members = User.objects.filter(groups__name='Member')
    
    if query:
        members = members.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(email__icontains=query)
        )
        
    # Get member profiles for additional information
    member_data = []
    for user in members:
        try:
            member_profile = Member.objects.get(user=user)
            member_data.append({
                'user': user,
                'profile': member_profile,
                'active_books': IssueRecord.objects.filter(member=user, return_date__isnull=True).count(),
                'total_borrowed': IssueRecord.objects.filter(member=user).count(),
                'outstanding_fines': Fine.objects.filter(member=user, paid=False).aggregate(Sum('amount'))['amount__sum'] or 0
            })
        except Member.DoesNotExist:
            member_data.append({
                'user': user,
                'profile': None,
                'active_books': 0,
                'total_borrowed': 0,
                'outstanding_fines': 0
            })
            
    return render(request, 'library/member_list.html', {
        'members': member_data,
        'query': query
    })


@login_required
def issue_book(request):
    if not is_staff(request.user):
        return redirect('home')
        
    if request.method == 'POST':
        member_id = request.POST.get('member')
        book_id = request.POST.get('book')
        book_copy_id = request.POST.get('book_copy')
        
        try:
            member = User.objects.get(id=member_id)
            book = Book.objects.get(id=book_id)
            
            # Check if member has reached borrow limit
            try:
                member_profile = Member.objects.get(user=member)
                current_issues = IssueRecord.objects.filter(member=member, return_date__isnull=True).count()
                
                if current_issues >= member_profile.membership_plan.borrow_limit:
                    messages.error(request, f'Member has reached borrow limit of {member_profile.membership_plan.borrow_limit} books')
                    return redirect('issue_book')
                    
                # Check for outstanding fines
                outstanding_fines = Fine.objects.filter(member=member, paid=False).exists()
                if outstanding_fines:
                    messages.warning(request, 'Member has outstanding fines. They should pay these before borrowing more books.')
            except Member.DoesNotExist:
                messages.error(request, 'Member profile not found')
                return redirect('issue_book')
            
            # If a specific copy was selected
            if book_copy_id:
                book_copy = BookCopy.objects.get(id=book_copy_id, status='available')
            else:
                # Otherwise get any available copy
                book_copy = BookCopy.objects.filter(book=book, status='available').first()
                
            if book_copy:
                # Update book copy status
                book_copy.status = 'borrowed'
                book_copy.save()
                
                # Update book available count
                book.available_copies -= 1
                book.save()
                
                # Create issue record with due date based on membership plan
                due_date = timezone.now() + timedelta(days=member_profile.membership_plan.duration_days)
                IssueRecord.objects.create(
                    book=book,
                    book_copy=book_copy,
                    member=member,
                    due_date=due_date
                )
                
                # Remove any reservations for this member and book
                Reservation.objects.filter(member=member, book=book).delete()
                
                messages.success(request, f'Book "{book.title}" issued to {member.username} successfully. Due date: {due_date.strftime("%Y-%m-%d")}')
                return redirect('issued_books')
            else:
                messages.error(request, 'No available copies of this book')
        except User.DoesNotExist:
            messages.error(request, 'Member not found')
        except Book.DoesNotExist:
            messages.error(request, 'Book not found')
        except BookCopy.DoesNotExist:
            messages.error(request, 'Book copy not available')
    
    # Get data for the form
    members = User.objects.filter(groups__name='Member')
    books = Book.objects.filter(available_copies__gt=0).order_by('title')
    
    # Get book copies data for JavaScript dropdown
    book_copies_data = {}
    for book in books:
        available_copies = BookCopy.objects.filter(book=book, status='available')
        book_copies_data[book.id] = [
            {'id': copy.id, 'accession_number': copy.accession_number}
            for copy in available_copies
        ]
    
    return render(request, 'library/issue_book.html', {
        'members': members,
        'books': books,
        'book_copies_data': book_copies_data
    })


@login_required
def return_book(request, issue_id):
    if not is_staff(request.user):
        return redirect('home')
        
    try:
        record = IssueRecord.objects.get(id=issue_id, return_date__isnull=True)
        return_date = timezone.now()
        
        # Update issue record
        record.return_date = return_date
        record.save()
        
        # Update book copy status
        book_copy = record.book_copy
        book_copy.status = 'available'
        book_copy.save()
        
        # Update book available count
        book = record.book
        book.available_copies += 1
        book.save()
        
        # Late check using fixed loan period instead of stored due_date
        expected_return_by = record.issue_date + timedelta(days=LOAN_PERIOD_DAYS)
        if expected_return_by < return_date:
            days_late = (return_date.date() - expected_return_by.date()).days
            fine_amount = days_late * 5
            Fine.objects.create(
                issue_record=record,
                member=record.member,
                amount=fine_amount,
                reason=f'Late return by {days_late} days (Allowed {LOAN_PERIOD_DAYS} days)'
            )
            messages.warning(request, f'Book returned late. Fine of ₹{fine_amount} has been added.')
        else:
            messages.success(request, 'Book returned successfully.')
        
        # Check if there are any reservations for this book
        reservation = Reservation.objects.filter(book=book).order_by('reservation_date').first()
        if reservation:
            # Notify the user that their reserved book is available
            reservation.status = 'ready'
            reservation.save()
            messages.info(request, f'Book was reserved by {reservation.member.username}. They have been notified.')
            
    except IssueRecord.DoesNotExist:
        messages.error(request, 'Issue record not found')
        
    return redirect('issued_books')


@login_required
def issued_books_db(request):
    if not is_staff(request.user):
        return redirect('home')
        
    status_filter = request.GET.get('status', 'active')
    query = request.GET.get('q', '')
    
    if status_filter == 'all':
        records = IssueRecord.objects.all()
    elif status_filter == 'overdue':
        records = IssueRecord.objects.filter(
            return_date__isnull=True,
            due_date__lt=timezone.now()
        )
    elif status_filter == 'returned':
        records = IssueRecord.objects.filter(
            return_date__isnull=False
        )
    else:  # active
        records = IssueRecord.objects.filter(
            return_date__isnull=True
        )
    
    if query:
        records = records.filter(
            Q(book__title__icontains=query) |
            Q(member__username__icontains=query) |
            Q(member__first_name__icontains=query) |
            Q(member__last_name__icontains=query) |
            Q(book_copy__accession_number__icontains=query)
        )
    
    records = records.order_by('-issue_date')
    
    return render(request, 'library/issued_books_db.html', {
        'records': records,
        'status_filter': status_filter,
        'query': query
    })


def home(request):
    if not request.user.is_authenticated:
        return redirect('login')
    user = request.user
    if user.is_superuser or user.groups.filter(name='Admin').exists():
        return redirect('home_admin')
    elif user.groups.filter(name='Receptionist').exists():
        return redirect('home_receptionist')
    else:
        return redirect('home_member')

@login_required
def home_admin(request):
    # Build membership payment status list
    member_group_users = User.objects.filter(groups__name='Member').select_related()
    today = timezone.now().date()
    payment_rows = []
    for u in member_group_users:
        latest_payment = MembershipPayment.objects.filter(member=u).order_by('-payment_date', '-created_at').first()
        if latest_payment and latest_payment.payment_date:
            # consider paid if status=paid and within last 365 days
            days_since = (today - latest_payment.payment_date.date()).days
            paid_valid = latest_payment.status == 'paid' and days_since <= 365
            status = 'Paid' if paid_valid else 'Unpaid'
            date_display = latest_payment.payment_date.date().isoformat()
            mode_display = latest_payment.get_mode_display() if latest_payment.mode else '-'
        else:
            status = 'Unpaid'
            date_display = '-'
            mode_display = '-'
        payment_rows.append({
            'user_id': u.id,
            'name': f"{u.first_name} {u.last_name}".strip() or u.username,
            'email': u.email or '-',
            'status': status,
            'date': date_display,
            'mode': mode_display,
        })
    context = {
        'membership_payment_rows': payment_rows,
    }
    return render(request, 'library/home_admin.html', context)

@login_required
def home_receptionist(request):
    return render(request, 'library/home_receptionist.html')

@login_required
def home_member(request):
    user = request.user
    
    # Get member profile
    try:
        # Use a more explicit query with select_related to avoid field access issues
        member = Member.objects.select_related('membership_plan').get(user=user)
    except Member.DoesNotExist:
        # Create member profile if it doesn't exist
        default_plan = MembershipPlan.objects.get_or_create(
            name="Regular",
            defaults={'borrow_limit': 3, 'duration_days': 14, 'price': 0}
        )[0]
        member = Member.objects.create(user=user, membership_plan=default_plan)
    
    # Get outstanding fines
    outstanding_fines = Fine.objects.filter(member=user, paid=False)
    total_fine_amount = sum(fine.amount for fine in outstanding_fines)
    
    # Get books due soon (in the next 3 days)
    now = timezone.now()
    three_days_later = now + timedelta(days=3)
    due_soon_books = IssueRecord.objects.filter(
        member=user,
        return_date__isnull=True,
        due_date__lte=three_days_later,
        due_date__gte=now
    )
    
    context = {
        'member': member,
        'outstanding_fines': outstanding_fines,
        'total_fine_amount': total_fine_amount,
        'due_soon_books': due_soon_books
    }
    
    return render(request, 'library/home_member.html', context)

@login_required
def add_book(request):
    if not is_staff(request.user):
        return redirect('home')
        
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            add_copies = form.cleaned_data.pop('add_copies', 1)
            book = form.save(commit=False)
            book.total_copies = add_copies
            book.available_copies = add_copies
            book.save()
            for i in range(add_copies):
                BookCopy.objects.create(book=book)
            messages.success(request, f'Book "{book.title}" added successfully with {add_copies} copies.')
            return redirect('book_list')
    else:
        form = BookForm()
        
    return render(request, 'library/add_book.html', {'form': form})

@login_required
def add_book_copy(request, book_id):
    if not is_staff(request.user):
        return redirect('home')
        
    book = get_object_or_404(Book, id=book_id)
    
    if request.method == 'POST':
        form = BookCopyForm(request.POST)
        if form.is_valid():
            copies_to_add = form.cleaned_data.get('number_of_copies', 1)
            
            for i in range(copies_to_add):
                BookCopy.objects.create(book=book)
            
            # Update book total and available copies
            book.total_copies += copies_to_add
            book.available_copies += copies_to_add
            book.save()
            
            messages.success(request, f'{copies_to_add} copies added to "{book.title}"')
            return redirect('book_list')
    else:
        form = BookCopyForm(initial={'number_of_copies': 1})
        
    return render(request, 'library/add_book_copy.html', {
        'form': form,
        'book': book
    })

@login_required
def bulk_book_upload(request):
    if not is_staff(request.user):
        return redirect('home')
        
    if request.method == 'POST':
        form = BulkBookUploadForm(request.POST, request.FILES)
        if form.is_valid():
            csv_file = request.FILES['csv_file']
            
            # Process CSV file
            decoded_file = csv_file.read().decode('utf-8')
            io_string = io.StringIO(decoded_file)
            next(io_string)  # Skip header row
            
            success_count = 0
            error_count = 0
            errors = []
            
            for line in csv.reader(io_string, delimiter=',', quotechar='"'):
                try:
                    # Expected CSV format: title, author, publisher, genre, language, copies_total
                    title = line[0].strip()
                    author = line[1].strip()
                    publisher = line[2].strip() if len(line) > 2 else ''
                    genre = line[3].strip() if len(line) > 3 else ''
                    language = line[4].strip() if len(line) > 4 else 'English'
                    copies_total = int(line[5]) if len(line) > 5 and line[5].strip() else 1
                    
                    # Create book
                    book = Book.objects.create(
                        title=title,
                        author=author,
                        publisher=publisher,
                        genre=genre,
                        language=language,
                        total_copies=copies_total,
                        available_copies=copies_total
                    )
                    
                    # Create book copies
                    for i in range(copies_total):
                        BookCopy.objects.create(book=book)
                        
                    success_count += 1
                except Exception as e:
                    error_count += 1
                    errors.append(f"Error with line {success_count + error_count}: {str(e)}")
            
            if success_count > 0:
                messages.success(request, f"Successfully imported {success_count} books")
            
            if error_count > 0:
                messages.warning(request, f"Failed to import {error_count} books")
                for error in errors:
                    messages.error(request, error)
                    
            return redirect('book_list')
    else:
        form = BulkBookUploadForm()
        
    return render(request, 'library/bulk_book_upload.html', {'form': form})

@login_required
def export_books_csv(request):
    if not is_staff(request.user):
        return redirect('home')
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="books.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Title', 'Author', 'Publisher', 'Genre', 'Language', 'Total Copies', 'Available Copies'])
    
    books = Book.objects.all()
    for book in books:
        writer.writerow([
            book.title,
            book.author,
            book.publisher,
            book.genre,
            book.language,
            book.total_copies,
            book.available_copies
        ])
    
    return response

@login_required
def reserve_book(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    user = request.user
    
    # Check if user already has a reservation for this book
    existing_reservation = Reservation.objects.filter(book=book, member=user).exists()
    if existing_reservation:
        messages.warning(request, f'You already have a reservation for "{book.title}"')
        return redirect('book_list')
    
    # Check if user already has the book issued
    has_book = IssueRecord.objects.filter(book=book, member=user, return_date__isnull=True).exists()
    if has_book:
        messages.warning(request, f'You already have "{book.title}" checked out')
        return redirect('book_list')
    
    # Create the reservation
    Reservation.objects.create(
        book=book,
        member=user,
        status='pending'
    )
    
    messages.success(request, f'Book "{book.title}" reserved successfully. You will be notified when it becomes available.')
    return redirect('book_list')


@login_required
def borrowed_books(request):
    borrowed = IssueRecord.objects.filter(return_date__isnull=True).select_related('book', 'member')
    borrowed_books = []
    for issue in borrowed:
        borrowed_books.append({
            'title': issue.book.title,
            'author': issue.book.author,
            'isbn': issue.book.isbn,
            'borrower': issue.member.username,
            'due_date': issue.due_date,
        })
    return render(request, 'library/borrowed_books.html', {'borrowed_books': borrowed_books})

@login_required
def overdue_books(request):
    overdue = IssueRecord.objects.filter(return_date__isnull=True, due_date__lt=timezone.now()).select_related('book', 'member')
    overdue_books = []
    for issue in overdue:
        overdue_books.append({
            'title': issue.book.title,
            'author': issue.book.author,
            'isbn': issue.book.isbn,
            'borrower': issue.member.username,
            'due_date': issue.due_date,
        })
    return render(request, 'library/overdue_books.html', {'overdue_books': overdue_books})

@login_required
def member_profile(request, member_id):
    # Treat member_id as a User id (template passes user.id). If not staff and mismatched -> deny.
    try:
        user_obj_id = int(member_id)
    except (TypeError, ValueError):
        messages.error(request, 'Invalid member id.')
        return redirect('home_member')

    if request.user.id != user_obj_id and not is_staff(request.user):
        messages.error(request, 'You are not authorized to view that profile.')
        return redirect('home_member')

    user = get_object_or_404(User, id=user_obj_id)
    
    try:
        member = Member.objects.get(user=user)
    except Member.DoesNotExist:
        # Create member profile if it doesn't exist
        default_plan = MembershipPlan.objects.get_or_create(
            name="Regular",
            defaults={'borrow_limit': 3, 'duration_days': 14, 'price': 0}
        )[0]
        member = Member.objects.create(user=user, membership_plan=default_plan)
    
    # Get member statistics
    active_issues = IssueRecord.objects.filter(member=user, return_date__isnull=True)
    past_issues = IssueRecord.objects.filter(member=user, return_date__isnull=False)
    outstanding_fines = Fine.objects.filter(member=user, paid=False)
    reservations = Reservation.objects.filter(member=user)
    
    # For staff members editing a profile
    # Members can edit limited fields on their own profile; staff can edit all included in form
    if request.method == 'POST':
        form = MemberForm(request.POST, instance=member)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('member_profile', member_id=member_id)
    else:
        form = MemberForm(instance=member)
    
    context = {
        'user': user,
        'member': member,
        'active_issues': active_issues,
        'past_issues': past_issues,
        'outstanding_fines': outstanding_fines,
        'reservations': reservations,
        'form': form,
        'is_staff': is_staff(request.user),
        'is_self': request.user.id == user.id,
    }
    
    return render(request, 'library/member_profile.html', context)

@login_required
def manage_users(request):
    if not (is_admin(request.user) or is_staff(request.user) or request.user.is_superuser):
        return redirect('home')

    # Get sorting and filter parameters
    sort_by = request.GET.get('sort', 'name')
    status_filter = request.GET.get('status', 'all')
    fee_filter = request.GET.get('fee', 'all')
    penalties_filter = request.GET.get('penalties', 'all')

    # Get Members data
    members_data = []
    members = User.objects.filter(groups__name='Member').prefetch_related('member', 'fine_set', 'membership_payments')

    for user in members:
        member_profile = user.member if hasattr(user, 'member') else None
        # Fee status
        latest_payment = user.membership_payments.order_by('-payment_date').first()
        fee_paid = False
        if latest_payment and latest_payment.status == 'paid' and latest_payment.payment_date:
            if (timezone.now().date() - latest_payment.payment_date.date()).days <= 365:
                fee_paid = True
        # Penalties
        total_penalties = user.fine_set.filter(paid=False).aggregate(total=Sum('amount'))['total'] or 0
        members_data.append({
            'id': user.id,
            'name': f"{user.first_name} {user.last_name}".strip() or user.username,
            'email': user.email,
            'phone': member_profile.mobile if member_profile else '-',
            'fee_status': fee_paid,
            'penalties': total_penalties,
            'is_active': user.is_active,
        })

    # Apply filters
    if status_filter == 'active':
        members_data = [m for m in members_data if m['is_active']]
    elif status_filter == 'banned':
        members_data = [m for m in members_data if not m['is_active']]
    # Fee filter
    if fee_filter == 'paid':
        members_data = [m for m in members_data if m['fee_status']]
    elif fee_filter == 'pending':
        members_data = [m for m in members_data if not m['fee_status']]
    # Penalties filter
    if penalties_filter == 'has':
        members_data = [m for m in members_data if m['penalties'] > 0]
    elif penalties_filter == 'none':
        members_data = [m for m in members_data if m['penalties'] == 0]

    # Apply sorting
    reverse_sort = sort_by.startswith('-')
    if reverse_sort:
        sort_by = sort_by[1:]
    if sort_by == 'name':
        members_data.sort(key=lambda x: x['name'].lower(), reverse=reverse_sort)
    elif sort_by == 'email':
        members_data.sort(key=lambda x: x['email'].lower(), reverse=reverse_sort)
    elif sort_by == 'fee_status':
        members_data.sort(key=lambda x: x['fee_status'], reverse=reverse_sort)
    elif sort_by == 'penalties':
        members_data.sort(key=lambda x: x['penalties'], reverse=reverse_sort)
    elif sort_by == 'is_active':
        members_data.sort(key=lambda x: x['is_active'], reverse=reverse_sort)

    context = {
        'members_data': members_data,
        'current_sort': request.GET.get('sort', 'name'),
    }
    return render(request, 'library/manage_users.html', context)

@login_required
def manage_receptionists(request):
    if not (is_admin(request.user) or request.user.is_superuser):
        return redirect('home')

    # Get Receptionists data (Admin and Receptionist)
    receptionists_data = []
    receptionists = User.objects.filter(groups__name__in=['Admin', 'Receptionist']).prefetch_related('groups')

    for user in receptionists:
        # Get user's role
        user_groups = user.groups.all()
        role = user_groups[0].name if user_groups else 'Unknown'
        
        receptionists_data.append({
            'id': user.id,
            'name': f"{user.first_name} {user.last_name}".strip() or user.username,
            'email': user.email,
            'username': user.username,
            'role': role,
            'is_active': user.is_active,
            'last_login': user.last_login,
        })

    context = {
        'receptionists_data': receptionists_data,
    }
    
    return render(request, 'library/manage_receptionists.html', context)

@login_required
def manage_member_action(request, member_id):
    if not (is_admin(request.user) or is_staff(request.user) or request.user.is_superuser):
        messages.error(request, 'You do not have permission to manage members.')
        return redirect('home')
        
    member = get_object_or_404(User, id=member_id, groups__name='Member')
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'ban':
            member.is_active = False
            member.save()
            messages.success(request, f'Member "{member.get_full_name() or member.username}" has been banned successfully.')
            
        elif action == 'unban':
            member.is_active = True
            member.save()
            messages.success(request, f'Member "{member.get_full_name() or member.username}" has been unbanned successfully.')
            
        elif action == 'delete':
            member_name = member.get_full_name() or member.username
            # Delete related records first to avoid foreign key constraints
            member.fine_set.all().delete()
            member.membership_payments.all().delete()
            member.issuerecord_set.all().delete()
            member.reservation_set.all().delete()
            if hasattr(member, 'member'):
                member.member.delete()
            member.delete()
            messages.success(request, f'Member "{member_name}" has been deleted successfully.')
    
    return redirect('manage_users')

@login_required
def export_issues_csv(request):
    if not is_staff(request.user):
        return redirect('home')
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="issue_records.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Book', 'Member', 'Issue Date', 'Due Date', 'Return Date', 'Days Late'])
    
    records = IssueRecord.objects.all()
    for record in records:
        # Calculate days late if returned
        days_late = None
        if record.return_date and record.due_date:
            days_late = (record.return_date.date() - record.due_date.date()).days
            if days_late < 0:
                days_late = 0
        
        writer.writerow([
            record.book.title,
            record.member.username,
            record.issue_date.strftime('%Y-%m-%d'),
            record.due_date.strftime('%Y-%m-%d') if record.due_date else '',
            record.return_date.strftime('%Y-%m-%d') if record.return_date else '',
            days_late if days_late is not None else ''
        ])
    
    return response

@login_required
def manage_membership_plans(request):
    # Repurposed: show all currently issued books (admin view)
    if not is_admin(request.user):
        return redirect('home')

    issued = IssueRecord.objects.filter(return_date__isnull=True).select_related('book', 'member').order_by('-issue_date')
    return render(request, 'library/manage_membership_plans.html', {
        'issued_records': issued,
    })

@login_required
def edit_membership_plan(request, plan_id):
    # Deprecated route; redirect to issued list page
    return redirect('manage_membership_plans')

@login_required
def delete_membership_plan(request, plan_id):
    # Deprecated route; redirect to issued list page
    return redirect('manage_membership_plans')

@login_required
def manage_fines(request):
    if not is_staff(request.user):
        return redirect('home')
        
    fines = Fine.objects.all().order_by('-created_at')
    
    # Filter options
    status_filter = request.GET.get('status', 'unpaid')
    if status_filter == 'paid':
        fines = fines.filter(paid=True)
    elif status_filter == 'unpaid':
        fines = fines.filter(paid=False)
    # 'all' doesn't need filtering
    
    member_filter = request.GET.get('member', '')
    if member_filter:
        fines = fines.filter(member__id=member_filter)
    
    # Get all members for the filter dropdown
    members = User.objects.filter(groups__name='Member')
    
    return render(request, 'library/manage_fines.html', {
        'fines': fines,
        'status_filter': status_filter,
        'member_filter': member_filter,
        'members': members
    })

@login_required
def pay_fine(request, fine_id):
    if not is_staff(request.user):
        return redirect('home')
        
    fine = get_object_or_404(Fine, id=fine_id)
    
    if request.method == 'POST':
        fine.paid = True
        fine.paid_date = timezone.now()
        fine.save()
        messages.success(request, f'Fine of ${fine.amount} marked as paid')
        
    return redirect('manage_fines')

@login_required
def manage_reservations(request):
    if not is_staff(request.user):
        return redirect('home')
        
    reservations = Reservation.objects.all().order_by('-reservation_date')
    
    # Filter options
    status_filter = request.GET.get('status', 'all')
    if status_filter != 'all':
        reservations = reservations.filter(status=status_filter)
    
    return render(request, 'library/manage_reservations.html', {
        'reservations': reservations,
        'status_filter': status_filter
    })

@login_required
def cancel_reservation(request, reservation_id):
    reservation = get_object_or_404(Reservation, id=reservation_id)
    
    # Only allow the member or staff to cancel
    if reservation.member != request.user and not is_staff(request.user):
        messages.error(request, 'You do not have permission to cancel this reservation')
        return redirect('home')
    
    reservation.delete()
    messages.success(request, 'Reservation cancelled successfully')
    
    # Redirect based on user type
    if is_staff(request.user):
        return redirect('manage_reservations')
    else:
        return redirect('home_member')

@login_required
def update_reservation(request, reservation_id):
    if not is_staff(request.user):
        return redirect('home')
        
    reservation = get_object_or_404(Reservation, id=reservation_id)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
    
    # Member statistics
    total_members = User.objects.filter(groups__name='Member').count()
    active_members = User.objects.filter(
        groups__name='Member',
        issuerecord__return_date__isnull=True
    ).distinct().count()
    
    # Issue statistics
    total_issues = IssueRecord.objects.count()
    active_issues = IssueRecord.objects.filter(return_date__isnull=True).count()
    overdue_issues = IssueRecord.objects.filter(
        return_date__isnull=True,
        due_date__lt=timezone.now()
    ).count()
    
    # Fine statistics
    total_fines = Fine.objects.aggregate(Sum('amount'))['amount__sum'] or 0
    collected_fines = Fine.objects.filter(paid=True).aggregate(Sum('amount'))['amount__sum'] or 0
    outstanding_fines = Fine.objects.filter(paid=False).aggregate(Sum('amount'))['amount__sum'] or 0
    
    # Overdue issues detailed list
    overdue_list_qs = IssueRecord.objects.filter(return_date__isnull=True, due_date__lt=timezone.now()).select_related('book','member').order_by('due_date')
    # Annotate days overdue manually (compute in Python for simplicity)
    overdue_list = []
    now_dt = timezone.now()
    for rec in overdue_list_qs:
        days_overdue = (now_dt.date() - rec.due_date.date()).days
        overdue_list.append({'book': rec.book, 'member': rec.member, 'issue_date': rec.issue_date, 'due_date': rec.due_date, 'days_overdue': days_overdue})

    context = {
        'total_books': total_books,
        'total_copies': total_copies,
        'available_copies': available_copies,
        'borrowed_copies': borrowed_copies,
        'popular_books': popular_books,
        'total_members': total_members,
        'active_members': active_members,
        'total_issues': total_issues,
        'active_issues': active_issues,
        'overdue_issues': overdue_issues,
        'issued_books_count': active_issues,  # for existing template variable name
        'overdue_books': overdue_issues,      # for existing template variable name
    'overdue_list': overdue_list,
        'total_fines': total_fines,
        'collected_fines': collected_fines,
        'outstanding_fines': outstanding_fines
    }
    
    return render(request, 'library/reports.html', context)

# Librarian Management Views
@login_required
def register_librarian(request):
    if not (is_admin(request.user) or request.user.is_superuser):
        messages.error(request, 'You do not have permission to register librarians.')
        return redirect('home')
        
    if request.method == 'POST':
        form = LibrarianRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'Librarian "{user.get_full_name()}" has been registered successfully!')
            return redirect('manage_users')
    else:
        form = LibrarianRegistrationForm()
        
    return render(request, 'library/register_librarian.html', {'form': form})

@login_required
def edit_librarian(request, librarian_id):
    if not (is_admin(request.user) or request.user.is_superuser):
        messages.error(request, 'You do not have permission to edit librarian accounts.')
        return redirect('home')
        
    librarian = get_object_or_404(User, id=librarian_id, groups__name__in=['Admin', 'Receptionist'])
    
    # Prevent non-admin users from editing admin accounts
    if not request.user.is_superuser and not is_admin(request.user):
        if librarian.groups.filter(name='Admin').exists():
            messages.error(request, 'You cannot edit admin accounts.')
            return redirect('manage_users')
    
    if request.method == 'POST':
        form = LibrarianEditForm(request.POST, instance=librarian)
        if form.is_valid():
            form.save()
            messages.success(request, f'Librarian "{librarian.get_full_name()}" has been updated successfully!')
            return redirect('manage_users')
    else:
        form = LibrarianEditForm(instance=librarian)
        
    return render(request, 'library/edit_librarian.html', {'form': form, 'librarian': librarian})

@login_required
def delete_librarian(request, librarian_id):
    if not (is_admin(request.user) or request.user.is_superuser):
        messages.error(request, 'You do not have permission to delete librarian accounts.')
        return redirect('home')
        
    librarian = get_object_or_404(User, id=librarian_id, groups__name__in=['Admin', 'Receptionist'])
    
    # Prevent users from deleting their own account
    if request.user == librarian:
        messages.error(request, 'You cannot delete your own account.')
        return redirect('manage_users')
    
    # Prevent non-admin users from deleting admin accounts
    if not request.user.is_superuser and not is_admin(request.user):
        if librarian.groups.filter(name='Admin').exists():
            messages.error(request, 'You cannot delete admin accounts.')
            return redirect('manage_users')
    
    if request.method == 'POST':
        librarian_name = librarian.get_full_name() or librarian.username
        librarian.delete()
        messages.success(request, f'Librarian account "{librarian_name}" has been deleted successfully!')
        return redirect('manage_users')
    
    return render(request, 'library/confirm_delete_librarian.html', {'librarian': librarian})
