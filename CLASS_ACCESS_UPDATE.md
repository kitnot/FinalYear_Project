# User Removal and Class/Section Access Update

## What changed
- Admin can remove a system user from the active system. Removal is intentionally implemented as deactivation and username archival rather than hard deletion, preserving history and avoiding foreign-key problems.
- The last active administrator cannot be removed; an administrator cannot remove their own account.
- Admin can create and delete class/section records. A class cannot be deleted while users are assigned to it.
- Admin can assign users to classes from the System Users table and when creating a user.
- Staff accounts without a class assignment fail closed and cannot see class students. Assign a class before using staff access.
- Staff student lists, individual student actions, attendance page, dashboard, and facial-recognition candidate list are scoped to the assigned class's exact course + semester + division values. Admin accounts retain global access.
- Existing SQLite databases are upgraded at startup by adding the nullable `class_section_id` column to the `user` table. `db.create_all()` creates the new class table.

## Important class matching rule
Student records are matched to a class by exact `course`, `semester`, and `division` strings. For example, a class with `course=BScIT`, `semester=VI`, and `division=A` can see only students whose three fields match those exact values. Keep the spelling/capitalization consistent.

## How to use
1. Start the app and log in as an administrator.
2. Open **Admin Control**.
3. Create each class/section with a unique name and its course, semester, and division.
4. Assign each staff user to the appropriate class using the **Assigned Class** dropdown. The dropdown submits immediately.
5. Staff users can now manage students and attendance for their assigned class only.
6. Use **Remove** to revoke a user's access. Historical data is retained; the user is deactivated and their username is archived.

## Before running on your real database
- Back up `instance/smart_attendance.db` first.
- Review existing student `course`, `semester`, and `division` values for consistency.
- This update has been syntax-checked. A runtime integration test could not be run in the packaging environment because Flask is not installed there; test it inside the project's existing virtual environment.
- The app's existing hard-coded Flask secret key is unchanged and should be replaced with a private environment-based secret before deployment.
