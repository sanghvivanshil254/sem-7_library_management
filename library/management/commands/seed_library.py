from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from library.models import MembershipPlan, Book, BookCopy, IssueRecord, Member, Fine, Reservation
from django.utils import timezone

User = get_user_model()

def setup_groups_and_permissions(stdout):
    """Create user groups with appropriate permissions."""
    admin_group, created = Group.objects.get_or_create(name='Admin')
    if created:
        stdout.write(stdout.style.SUCCESS('Created Admin group'))
    
    receptionist_group, created = Group.objects.get_or_create(name='Receptionist')
    if created:
        stdout.write(stdout.style.SUCCESS('Created Receptionist group'))
    
    member_group, created = Group.objects.get_or_create(name='Member')
    if created:
        stdout.write(stdout.style.SUCCESS('Created Member group'))
        
    # Clear existing permissions
    admin_group.permissions.clear()
    receptionist_group.permissions.clear()
    member_group.permissions.clear()
    
    # Get content types for our models
    book_content_type = ContentType.objects.get_for_model(Book)
    bookcopy_content_type = ContentType.objects.get_for_model(BookCopy)
    issuerecord_content_type = ContentType.objects.get_for_model(IssueRecord)
    membershipplan_content_type = ContentType.objects.get_for_model(MembershipPlan)
    member_content_type = ContentType.objects.get_for_model(Member)
    fine_content_type = ContentType.objects.get_for_model(Fine)
    reservation_content_type = ContentType.objects.get_for_model(Reservation)
    
    # Admin permissions - can do everything
    all_permissions = Permission.objects.filter(
        content_type__in=[
            book_content_type, bookcopy_content_type, issuerecord_content_type, 
            membershipplan_content_type, member_content_type, fine_content_type,
            reservation_content_type
        ]
    )
    admin_group.permissions.add(*all_permissions)
    
    # Receptionist permissions
    receptionist_codenames = [
        'add_book', 'change_book', 'delete_book', 'view_book',
        'add_bookcopy', 'change_bookcopy', 'delete_bookcopy', 'view_bookcopy',
        'add_issuerecord', 'change_issuerecord', 'delete_issuerecord', 'view_issuerecord',
        'view_membershipplan',
        'add_member', 'change_member', 'delete_member', 'view_member',
        'add_fine', 'change_fine', 'view_fine',
        'add_reservation', 'change_reservation', 'delete_reservation', 'view_reservation'
    ]
    receptionist_permissions = Permission.objects.filter(codename__in=receptionist_codenames)
    receptionist_group.permissions.add(*receptionist_permissions)
    
    # Member permissions
    member_codenames = [
        'view_book',
        'view_issuerecord',
        'view_membershipplan',
        'add_reservation', 'view_reservation', 'change_reservation', 'delete_reservation'
    ]
    member_permissions = Permission.objects.filter(codename__in=member_codenames)
    member_group.permissions.add(*member_permissions)
    
    stdout.write(stdout.style.SUCCESS('Successfully set up permissions for all groups'))


class Command(BaseCommand):
    help = "Seed initial membership plans, a superuser, sample members, and books."

    def add_arguments(self, parser):
        parser.add_argument('--with-books', action='store_true', help='Create sample books and copies')

    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING('Seeding library data'))

        # Setup groups and permissions
        setup_groups_and_permissions(self.stdout)

        # Membership plans
        plans = [
            {"name": "Basic", "borrow_limit": 3, "duration_days": 30, "price": 0},
            {"name": "Standard", "borrow_limit": 5, "duration_days": 90, "price": 29.99},
            {"name": "Premium", "borrow_limit": 10, "duration_days": 365, "price": 79.99},
        ]
        for p in plans:
            obj, created = MembershipPlan.objects.get_or_create(name=p['name'], defaults=p)
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created plan {obj.name}"))

        # Superuser/Admin
        if not User.objects.filter(username='admin').exists():
            admin_user = User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
            admin_group = Group.objects.get(name='Admin')
            admin_user.groups.add(admin_group)
            self.stdout.write(self.style.SUCCESS('Created superuser admin / admin123'))
        else:
            self.stdout.write(self.style.WARNING('Superuser admin already exists'))

        # Receptionist User
        if not User.objects.filter(username='receptionist').exists():
            receptionist_user = User.objects.create_user('receptionist', 'receptionist@example.com', 'receptionist123', first_name='Library', last_name='Staff')
            receptionist_group = Group.objects.get(name='Receptionist')
            receptionist_user.groups.add(receptionist_group)
            self.stdout.write(self.style.SUCCESS('Created receptionist user: receptionist'))
        else:
            self.stdout.write(self.style.WARNING('Receptionist user already exists'))

        # Sample members
        if not User.objects.filter(username='member1').exists():
            u1 = User.objects.create_user('member1', 'member1@example.com', 'member123')
            basic = MembershipPlan.objects.get(name='Basic')
            Member.objects.create(user=u1, membership_plan=basic, expiry_date=timezone.now().date())
            member_group = Group.objects.get(name='Member')
            u1.groups.add(member_group)
            self.stdout.write(self.style.SUCCESS('Created sample member: member1'))
        else:
            self.stdout.write(self.style.WARNING('Sample member member1 already exists'))

        # Books
        if options['with-books']:
            if not Book.objects.exists():
                books_seed = [
                    {"title": "Clean Code", "author": "Robert C. Martin", "isbn": "9780132350884", "genre": "Programming", "department": "CS", "language": "English", "total_copies": 3, "available_copies": 3},
                    {"title": "The Pragmatic Programmer", "author": "Andrew Hunt", "isbn": "9780201616224", "genre": "Programming", "department": "CS", "language": "English", "total_copies": 2, "available_copies": 2},
                    {"title": "Deep Work", "author": "Cal Newport", "isbn": "9781455586691", "genre": "Productivity", "department": "General", "language": "English", "total_copies": 1, "available_copies": 1},
                ]
                for b_data in books_seed:
                    book = Book.objects.create(**b_data)
                    for i in range(book.total_copies):
                        BookCopy.objects.create(book=book, accession_number=f"{book.id:03d}-{i+1:02d}")
                self.stdout.write(self.style.SUCCESS('Inserted sample books and copies'))
            else:
                self.stdout.write(self.style.WARNING('Books already exist; skipping'))

        self.stdout.write(self.style.SUCCESS('Seeding complete'))
