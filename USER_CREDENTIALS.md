# Library Management System - User Credentials for Testing

## Admin/Superuser Accounts
- **Username:** vanshil
- **Password:** [Original password set during project setup]
- **Role:** Superuser (Can access everything)

## Librarian/Staff Accounts
### Admin Librarians
1. **Username:** lib_admin1
   - **Password:** admin123
   - **Name:** Rajesh Sharma
   - **Email:** admin1@library.com
   - **Role:** Admin

2. **Username:** lib_admin2
   - **Password:** admin123
   - **Name:** Priya Gupta
   - **Email:** admin2@library.com
   - **Role:** Admin

### Receptionists
1. **Username:** receptionist1
   - **Password:** recept123
   - **Name:** Amit Kumar
   - **Email:** reception1@library.com
   - **Role:** Receptionist

2. **Username:** receptionist2
   - **Password:** recept123
   - **Name:** Sneha Verma
   - **Email:** reception2@library.com
   - **Role:** Receptionist

3. **Username:** receptionist3
   - **Password:** recept123
   - **Name:** Karan Singh
   - **Email:** reception3@library.com
   - **Role:** Receptionist

## Member Accounts (Library Users)
| Username | Password | Name | Email | Phone | Fees Status | Penalties |
|----------|----------|------|-------|-------|-------------|-----------|
| amit_sharma | amit123 | Amit Sharma | amit.sharma@email.com | 9876543210 | Paid | ₹0 |
| priya_verma | priya123 | Priya Verma | priya.verma@email.com | 9876501234 | Not Paid | ₹150 |
| rajesh_kumar | rajesh123 | Rajesh Kumar | rajesh.kumar@email.com | 9123456780 | Paid | ₹50 |
| sneha_patel | sneha123 | Sneha Patel | sneha.patel@email.com | 9988776655 | Paid | ₹0 |
| ankit_yadav | ankit123 | Ankit Yadav | ankit.yadav@email.com | 9011223344 | Not Paid | ₹200 |
| neha_singh | neha123 | Neha Singh | neha.singh@email.com | 8899776655 | Paid | ₹0 |
| karan_mehta | karan123 | Karan Mehta | karan.mehta@email.com | 7766554433 | Paid | ₹30 |
| divya_rani | divya123 | Divya Rani | divya.rani@email.com | 9445566778 | Not Paid | ₹120 |
| rohit_malhotra | rohit123 | Rohit Malhotra | rohit.malhotra@email.com | 9556677889 | Paid | ₹0 |
| meena_joshi | meena123 | Meena Joshi | meena.joshi@email.com | 9667788990 | Not Paid | ₹75 |

## Access URLs
- **Login Page:** http://127.0.0.1:8000/login/
- **User Management Page (Members):** http://127.0.0.1:8000/members/manage/
- **Manage Receptionists Page:** http://127.0.0.1:8000/receptionists/
- **Register New Librarian:** http://127.0.0.1:8000/librarians/register/
- **Book List:** http://127.0.0.1:8000/books/

## Navigation Updates
- **Header Navigation:** "Manage Receptionists" button now leads directly to receptionist management
- **Admin Dashboard:** "User Management" card leads to member management (primary function)
- **Member Management Page:** Removed duplicate "Manage Users" button from body

## User Management Features Implemented
1. **Separated Navigation:**
   - **Header:** "Manage Receptionists" for staff management
   - **Dashboard:** "User Management" for member management
   - **Clean separation** without duplicate buttons

2. **Member Management Actions (Admin only):**
   - **View Profile:** Access detailed member information
   - **Ban/Unban Members:** Temporarily disable/enable member accounts
   - **Delete Members:** Permanently remove member accounts and all related data
   - **View Payment Status:** See if fees are paid and outstanding penalties

3. **Receptionist/Librarian Management (Admin only):**
   - Add new librarians (Admin/Receptionist roles)
   - Edit librarian profiles
   - Delete librarian accounts (with restrictions)
   - View last login and activity status

4. **Permission System:**
   - Only Admins can manage members and librarians
   - Only Admins can register new librarians
   - Only Admins can delete accounts
   - Users cannot delete their own accounts
   - Banned members cannot access their accounts

5. **Data Display:**
   - **Members:** Name, Email, Phone, Fee Status, Penalties, Account Status, Actions
   - **Receptionists:** Name, Username, Email, Role, Status, Last Login, Actions

6. **Safety Features:**
   - Confirmation modals for all destructive actions
   - Clear warnings about permanent deletion
   - Detailed information about what will be deleted
   - Prevention of self-deletion

## Testing Instructions
1. Login as an admin user (vanshil or lib_admin1/lib_admin2)
2. Navigate to http://127.0.0.1:8000/members/manage/
3. You should see both Members and Librarians tables
4. Test adding a new librarian using the "Add New Librarian" button
5. Test editing and deleting librarian accounts
6. Test logging in as different user types to verify permissions

## Commands Used
- `python manage.py create_dummy_users` - Creates 10 dummy member accounts
- `python manage.py create_fake_librarians` - Creates 5 fake librarian accounts
