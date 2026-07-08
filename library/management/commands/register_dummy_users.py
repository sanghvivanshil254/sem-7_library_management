from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from library.models import Member, MembershipPlan, Fine, MembershipPayment
from django.utils import timezone
import datetime

User = get_user_model()

class Command(BaseCommand):
    help = "Register dummy users for the library management system"

    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING('Registering dummy users'))

        users_data = [
            {'first_name': 'Amit', 'last_name': 'Sharma', 'email': 'amit.sharma@email.com', 'phone': '9876543210', 'paid': True, 'penalty': 0},
            {'first_name': 'Priya', 'last_name': 'Verma', 'email': 'priya.verma@email.com', 'phone': '9876501234', 'paid': False, 'penalty': 150},
            {'first_name': 'Rajesh', 'last_name': 'Kumar', 'email': 'rajesh.kumar@email.com', 'phone': '9123456780', 'paid': True, 'penalty': 50},
            {'first_name': 'Sneha', 'last_name': 'Patel', 'email': 'sneha.patel@email.com', 'phone': '9988776655', 'paid': True, 'penalty': 0},
            {'first_name': 'Ankit', 'last_name': 'Yadav', 'email': 'ankit.yadav@email.com', 'phone': '9011223344', 'paid': False, 'penalty': 200},
            {'first_name': 'Neha', 'last_name': 'Singh', 'email': 'neha.singh@email.com', 'phone': '8899776655', 'paid': True, 'penalty': 0},
            {'first_name': 'Karan', 'last_name': 'Mehta', 'email': 'karan.mehta@email.com', 'phone': '7766554433', 'paid': True, 'penalty': 30},
            {'first_name': 'Divya', 'last_name': 'Rani', 'email': 'divya.rani@email.com', 'phone': '9445566778', 'paid': False, 'penalty': 120},
            {'first_name': 'Rohit', 'last_name': 'Malhotra', 'email': 'rohit.malhotra@email.com', 'phone': '9556677889', 'paid': True, 'penalty': 0},
            {'first_name': 'Meena', 'last_name': 'Joshi', 'email': 'meena.joshi@email.com', 'phone': '9667788990', 'paid': False, 'penalty': 75},
        ]

        default_plan, _ = MembershipPlan.objects.get_or_create(name='Basic', defaults={"borrow_limit": 3, "duration_days": 30, "price": 0})

        for user_data in users_data:
            username = user_data['email'].split('@')[0]
            if not User.objects.filter(username=username).exists():
                user = User.objects.create_user(
                    username=username,
                    email=user_data['email'],
                    password='password123',
                    first_name=user_data['first_name'],
                    last_name=user_data['last_name']
                )
                Member.objects.create(
                    user=user,
                    membership_plan=default_plan,
                    mobile=user_data['phone'],
                    expiry_date=timezone.now().date() + datetime.timedelta(days=30)
                )

                if user_data['paid']:
                    MembershipPayment.objects.create(
                        member=user,
                        amount=default_plan.price,
                        payment_date=timezone.now(),
                        status='paid'
                    )
                
                if user_data['penalty'] > 0:
                    Fine.objects.create(
                        member=user,
                        amount=user_data['penalty'],
                        reason='Previous unpaid fine'
                    )

                self.stdout.write(self.style.SUCCESS(f"Created user {username}"))
            else:
                self.stdout.write(self.style.WARNING(f"User {username} already exists"))

        self.stdout.write(self.style.SUCCESS('Dummy user registration complete'))
