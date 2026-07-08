from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group
from library.models import Member, MembershipPlan
from django.utils import timezone

class Command(BaseCommand):
    help = 'Create fake librarians and receptionists for testing'

    def handle(self, *args, **options):
        # Ensure required groups exist
        admin_group, _ = Group.objects.get_or_create(name='Admin')
        receptionist_group, _ = Group.objects.get_or_create(name='Receptionist')
        
        # Fake librarians data
        librarians_data = [
            {
                'username': 'lib_admin1',
                'email': 'admin1@library.com',
                'first_name': 'Rajesh',
                'last_name': 'Sharma',
                'password': 'admin123',
                'role': 'Admin',
                'group': admin_group
            },
            {
                'username': 'lib_admin2',
                'email': 'admin2@library.com',
                'first_name': 'Priya',
                'last_name': 'Gupta',
                'password': 'admin123',
                'role': 'Admin',
                'group': admin_group
            },
            {
                'username': 'receptionist1',
                'email': 'reception1@library.com',
                'first_name': 'Amit',
                'last_name': 'Kumar',
                'password': 'recept123',
                'role': 'Receptionist',
                'group': receptionist_group
            },
            {
                'username': 'receptionist2',
                'email': 'reception2@library.com',
                'first_name': 'Sneha',
                'last_name': 'Verma',
                'password': 'recept123',
                'role': 'Receptionist',
                'group': receptionist_group
            },
            {
                'username': 'receptionist3',
                'email': 'reception3@library.com',
                'first_name': 'Karan',
                'last_name': 'Singh',
                'password': 'recept123',
                'role': 'Receptionist',
                'group': receptionist_group
            }
        ]

        self.stdout.write(self.style.SUCCESS('Creating fake librarians and receptionists...'))
        
        created_count = 0
        updated_count = 0
        
        for lib_data in librarians_data:
            username = lib_data['username']
            
            # Create or get user
            user, user_created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': lib_data['email'],
                    'first_name': lib_data['first_name'],
                    'last_name': lib_data['last_name'],
                    'is_staff': True,  # Make them staff users
                }
            )
            
            if user_created:
                user.set_password(lib_data['password'])
                user.save()
                created_count += 1
                self.stdout.write(f"✓ Created {lib_data['role']}: {username} (password: {lib_data['password']})")
            else:
                # Update existing user details
                user.email = lib_data['email']
                user.first_name = lib_data['first_name']
                user.last_name = lib_data['last_name']
                user.is_staff = True
                user.set_password(lib_data['password'])
                user.save()
                updated_count += 1
                self.stdout.write(f"✓ Updated {lib_data['role']}: {username} (password: {lib_data['password']})")
            
            # Add to appropriate group
            user.groups.clear()  # Remove from other groups
            user.groups.add(lib_data['group'])
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\nSummary:\n'
                f'- Created {created_count} new librarians/receptionists\n'
                f'- Updated {updated_count} existing librarians/receptionists\n'
                f'- Total staff processed: {len(librarians_data)}\n\n'
                f'Staff credentials for testing:\n'
            )
        )
        
        # Print all staff credentials
        for lib_data in librarians_data:
            self.stdout.write(
                f"Username: {lib_data['username']} | "
                f"Password: {lib_data['password']} | "
                f"Role: {lib_data['role']}"
            )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\n✓ All fake librarians and receptionists have been created successfully!\n'
            )
        )
