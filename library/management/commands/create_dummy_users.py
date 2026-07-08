from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group
from library.models import Member, MembershipPlan, MembershipPayment, Fine, IssueRecord
from django.utils import timezone
from datetime import timedelta
import random

class Command(BaseCommand):
    help = 'Register dummy users with specific payment status and penalties'

    def handle(self, *args, **options):
        # Ensure required groups exist
        member_group, _ = Group.objects.get_or_create(name='Member')
        
        # Ensure default membership plan exists
        default_plan, _ = MembershipPlan.objects.get_or_create(
            name="Regular",
            defaults={'borrow_limit': 3, 'duration_days': 14, 'price': 500}
        )

        # Dummy users data with their details, payment status, and penalties
        dummy_users = [
            {
                'username': 'amit_sharma',
                'email': 'amit.sharma@email.com',
                'first_name': 'Amit',
                'last_name': 'Sharma',
                'phone': '9876543210',
                'password': 'amit123',
                'fees_paid': True,
                'penalties': 0
            },
            {
                'username': 'priya_verma',
                'email': 'priya.verma@email.com',
                'first_name': 'Priya',
                'last_name': 'Verma',
                'phone': '9876501234',
                'password': 'priya123',
                'fees_paid': False,
                'penalties': 150
            },
            {
                'username': 'rajesh_kumar',
                'email': 'rajesh.kumar@email.com',
                'first_name': 'Rajesh',
                'last_name': 'Kumar',
                'phone': '9123456780',
                'password': 'rajesh123',
                'fees_paid': True,
                'penalties': 50
            },
            {
                'username': 'sneha_patel',
                'email': 'sneha.patel@email.com',
                'first_name': 'Sneha',
                'last_name': 'Patel',
                'phone': '9988776655',
                'password': 'sneha123',
                'fees_paid': True,
                'penalties': 0
            },
            {
                'username': 'ankit_yadav',
                'email': 'ankit.yadav@email.com',
                'first_name': 'Ankit',
                'last_name': 'Yadav',
                'phone': '9011223344',
                'password': 'ankit123',
                'fees_paid': False,
                'penalties': 200
            },
            {
                'username': 'neha_singh',
                'email': 'neha.singh@email.com',
                'first_name': 'Neha',
                'last_name': 'Singh',
                'phone': '8899776655',
                'password': 'neha123',
                'fees_paid': True,
                'penalties': 0
            },
            {
                'username': 'karan_mehta',
                'email': 'karan.mehta@email.com',
                'first_name': 'Karan',
                'last_name': 'Mehta',
                'phone': '7766554433',
                'password': 'karan123',
                'fees_paid': True,
                'penalties': 30
            },
            {
                'username': 'divya_rani',
                'email': 'divya.rani@email.com',
                'first_name': 'Divya',
                'last_name': 'Rani',
                'phone': '9445566778',
                'password': 'divya123',
                'fees_paid': False,
                'penalties': 120
            },
            {
                'username': 'rohit_malhotra',
                'email': 'rohit.malhotra@email.com',
                'first_name': 'Rohit',
                'last_name': 'Malhotra',
                'phone': '9556677889',
                'password': 'rohit123',
                'fees_paid': True,
                'penalties': 0
            },
            {
                'username': 'meena_joshi',
                'email': 'meena.joshi@email.com',
                'first_name': 'Meena',
                'last_name': 'Joshi',
                'phone': '9667788990',
                'password': 'meena123',
                'fees_paid': False,
                'penalties': 75
            }
        ]

        self.stdout.write(self.style.SUCCESS('Creating dummy users...'))
        
        created_count = 0
        updated_count = 0
        
        for user_data in dummy_users:
            username = user_data['username']
            
            # Create or get user
            user, user_created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': user_data['email'],
                    'first_name': user_data['first_name'],
                    'last_name': user_data['last_name'],
                }
            )
            
            if user_created:
                user.set_password(user_data['password'])
                user.save()
                created_count += 1
                self.stdout.write(f"✓ Created user: {username} (password: {user_data['password']})")
            else:
                # Update existing user details
                user.email = user_data['email']
                user.first_name = user_data['first_name']
                user.last_name = user_data['last_name']
                user.set_password(user_data['password'])
                user.save()
                updated_count += 1
                self.stdout.write(f"✓ Updated user: {username} (password: {user_data['password']})")
            
            # Add to Member group
            user.groups.add(member_group)
            
            # Create or update Member profile
            member, member_created = Member.objects.get_or_create(
                user=user,
                defaults={
                    'membership_plan': default_plan,
                    'mobile': user_data['phone']
                }
            )
            
            if not member_created:
                member.mobile = user_data['phone']
                member.save()
            
            # Handle membership payment status
            if user_data['fees_paid']:
                # Create a paid membership payment record
                payment_date = timezone.now() - timedelta(days=random.randint(1, 300))
                MembershipPayment.objects.get_or_create(
                    member=user,
                    defaults={
                        'plan': default_plan,
                        'amount': default_plan.price,
                        'status': 'paid',
                        'payment_date': payment_date,
                        'mode': random.choice(['cash', 'cheque'])
                    }
                )
            else:
                # Create an unpaid membership payment record or ensure no recent payment
                MembershipPayment.objects.filter(member=user, status='paid').delete()
                MembershipPayment.objects.get_or_create(
                    member=user,
                    defaults={
                        'plan': default_plan,
                        'amount': default_plan.price,
                        'status': 'unpaid',
                        'payment_date': None,
                        'mode': ''
                    }
                )
            
            # Handle penalties/fines
            Fine.objects.filter(member=user).delete()  # Clear existing fines
            
            if user_data['penalties'] > 0:
                # Create unpaid fine
                Fine.objects.create(
                    member=user,
                    amount=user_data['penalties'],
                    reason='Late return penalty',
                    paid=False
                )
                self.stdout.write(f"  → Added ₹{user_data['penalties']} fine for {username}")
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\nSummary:\n'
                f'- Created {created_count} new users\n'
                f'- Updated {updated_count} existing users\n'
                f'- Total users processed: {len(dummy_users)}\n\n'
                f'User credentials for testing:\n'
            )
        )
        
        # Print all user credentials
        for user_data in dummy_users:
            fees_status = "Paid" if user_data['fees_paid'] else "Not Paid"
            penalties = f"₹{user_data['penalties']}" if user_data['penalties'] > 0 else "₹0"
            self.stdout.write(
                f"Username: {user_data['username']} | "
                f"Password: {user_data['password']} | "
                f"Fees: {fees_status} | "
                f"Penalties: {penalties}"
            )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\n✓ All dummy users have been registered successfully!\n'
                f'You can now log in with any of the above credentials and test the User Management page.\n'
            )
        )
