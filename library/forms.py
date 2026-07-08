from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User, Group
from .models import Book, BookCopy, MembershipPlan, Member, Fine, Reservation

class RegisterForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'placeholder': 'email@example.com',
            'class': 'form-control',
        })
    )
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'placeholder': 'username',
            'class': 'form-control',
        })
    )
    mobile = forms.CharField(
        required=True,
        max_length=15,
        widget=forms.TextInput(attrs={
            'placeholder': 'Mobile Number',
            'class': 'form-control',
        })
    )
    password1 = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Demo@1234',
            'class': 'form-control',
        }),
    )
    class Meta:
        model = User
        fields = ['username', 'email', 'mobile', 'password1', 'password2']
        widgets = {
            'password2': forms.PasswordInput(attrs={
                'placeholder': 'Confirm Password',
                'class': 'form-control',
            }),
        }

class BookForm(forms.ModelForm):
    add_copies = forms.IntegerField(
        label="Add Copies",
        min_value=1,
        initial=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Number of copies'})
    )
    isbn = forms.CharField(
        label="ISBN (13 digits)",
        min_length=13,
        max_length=13,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '13-digit ISBN',
            'pattern': '\\d{13}',
            'title': 'Enter a 13-digit ISBN number'
        })
    )
    class Meta:
        model = Book
        fields = ['title', 'author', 'publisher', 'isbn', 'genre', 'department', 'language', 'cover_image']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'author': forms.TextInput(attrs={'class': 'form-control'}),
            'publisher': forms.TextInput(attrs={'class': 'form-control'}),
            'genre': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.TextInput(attrs={'class': 'form-control'}),
            'language': forms.TextInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'department': 'Category',
        }

class BookCopyForm(forms.ModelForm):
    number_of_copies = forms.IntegerField(
        initial=1,
        min_value=1,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    
    class Meta:
        model = BookCopy
        fields = ['shelf_location', 'status']
        widgets = {
            'shelf_location': forms.TextInput(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
        }

class MembershipPlanForm(forms.ModelForm):
    class Meta:
        model = MembershipPlan
        fields = ['name', 'borrow_limit', 'duration_days', 'price']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'borrow_limit': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'duration_days': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'step': '0.01'}),
        }

class MemberForm(forms.ModelForm):
    # Replace membership_plan editing with ability to change linked username
    username = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'})
    )

    class Meta:
        model = Member
        fields = ['username', 'address', 'phone_number']
        widgets = {
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Address'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone Number'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and getattr(self.instance, 'user', None):
            self.fields['username'].initial = self.instance.user.username

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if not username:
            return username
        qs = User.objects.filter(username=username)
        if self.instance and getattr(self.instance, 'user', None):
            qs = qs.exclude(pk=self.instance.user.pk)
        if qs.exists():
            raise forms.ValidationError('This username is already taken.')
        return username

    def save(self, commit=True):
        member = super().save(commit=False)
        username = self.cleaned_data.get('username')
        if member.user.username != username:
            member.user.username = username
            member.user.save(update_fields=['username'])
        if commit:
            member.save()
        return member

class FineForm(forms.ModelForm):
    class Meta:
        model = Fine
        fields = ['member', 'issue_record', 'amount', 'reason', 'paid']
        widgets = {
            'member': forms.Select(attrs={'class': 'form-control'}),
            'issue_record': forms.Select(attrs={'class': 'form-control'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'step': '0.01'}),
            'reason': forms.TextInput(attrs={'class': 'form-control'}),
            'paid': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class ReservationForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = ['book', 'member', 'status']
        widgets = {
            'book': forms.Select(attrs={'class': 'form-control'}),
            'member': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
        }

class BulkBookUploadForm(forms.Form):
    csv_file = forms.FileField(
        label='Upload CSV File',
        help_text='CSV file should contain: Title, Author, Publisher, Genre, Language, Copies (number)',
        widget=forms.FileInput(attrs={'class': 'form-control'})
    )

class UserRoleForm(forms.Form):
    user_id = forms.IntegerField(widget=forms.HiddenInput())
    role = forms.ChoiceField(
        choices=[('Admin', 'Admin'), ('Receptionist', 'Receptionist'), ('Member', 'Member')],
        widget=forms.Select(attrs={'class': 'form-control'})
    )

class LibrarianRegistrationForm(forms.ModelForm):
    first_name = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={
            'placeholder': 'First Name',
            'class': 'form-control',
        })
    )
    last_name = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={
            'placeholder': 'Last Name',
            'class': 'form-control',
        })
    )
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'placeholder': 'Username',
            'class': 'form-control',
        })
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'placeholder': 'email@library.com',
            'class': 'form-control',
        })
    )
    password1 = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Password',
            'class': 'form-control',
        })
    )
    password2 = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Confirm Password',
            'class': 'form-control',
        })
    )
    # Removed role dropdown; only one admin allowed, no role selection

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email']

    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Passwords don't match")
        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        user.is_staff = True
        if commit:
            user.save()
            # Add to appropriate group
            role = self.cleaned_data.get('role', 'Receptionist')
            group, _ = Group.objects.get_or_create(name=role)
            user.groups.add(group)
        return user

class LibrarianEditForm(forms.ModelForm):
    first_name = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    last_name = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    is_active = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'is_active']
