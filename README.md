# TimeDesk | Appointment Booking & Scheduling System
JBAS internship • Team 5 • Python Flask, SQLite, HTML, CSS and JavaScript

## Run in VS Code on Windows
Extract the full ZIP to a writable folder. Install Python 3.11–3.13 with pip. Open the folder containing app.py in VS Code. Select Terminal > New Terminal and run these PowerShell commands one at a time.

    py -3 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe app.py

If py is unavailable, use python instead of py -3. The first install needs internet. You can also double-click Start.bat. Keep the terminal open and go to http://127.0.0.1:8005 in Chrome or Edge. Stop with Ctrl+C. On later runs only the final command is needed. If 8005 is busy, change the port at the bottom of app.py and use that port in the browser.

## macOS and Linux
    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python app.py

## Demo accounts
Use the quick demo buttons or enter the email and shared password Team5Demo!

| Account | Email | Access |
| --- | --- | --- |
| Asha | student@demo.test | Book, move or cancel personal sessions |
| Ravi | mentor@demo.test | Manage Python mentoring |
| Maya | coach@demo.test | Manage interview practice |
| Coordinator | admin@demo.test | Manage both calendars and export all appointments |

New registrations create students only. All dates and times use India Standard Time (UTC+05:30). Each session lasts 30 minutes. The first launch creates 56 slots over the next seven days. After those dates, publish new slots as a mentor or administrator.

## Five-minute classroom demonstration
1. Select Student. Filter Python mentoring for tomorrow. Book 10 AM and enter a fictional topic. Show the confirmed appointment under Appointments.
2. Register a second student in a private window. Refresh and show that Ravi's 10 AM session is no longer available. Asha also cannot book Maya at 10 AM.
3. As Asha, choose Reschedule and change to 10:30 AM with Ravi. Refresh the second window to see the original 10 AM slot return.
4. Sign out of Asha and select Ravi. Check Appointments and publish a new future slot at 11 AM. Try publishing it twice to demonstrate conflict handling.
5. Sign in as Admin, export the CSV and show its columns. Cancel a future appointment and confirm that the time returns to availability. The cancelled record remains in the report.
6. Mentors or admins can mark a confirmed appointment Completed or No-show from its start time. The automated tests simulate this without changing your PC clock.

## How the project works
- app.py handles sessions, form validation, transactions, role-based access, setup and CSV export.
- templates contains Jinja HTML pages. static contains responsive styling, filters, tabs and the booking dialog.
- users stores identities and password hashes. slots links a mentor to a start time. bookings links a student to a slot. Unique indexes protect both calendars. BEGIN IMMEDIATE serializes competing writes. A failed change rolls back before commit.
- Rescheduling updates the existing booking. Cancellation keeps the record. Removal is limited to unused slots with no booking history. Export includes all appointments visible to that role, regardless of current filters.
- Run .\.venv\Scripts\python.exe test_schedule.py on Windows or .venv/bin/python test_schedule.py on macOS/Linux. Tests use an isolated temporary database. Expected output is “All scheduling, conflict, access, page and CSV checks passed.”

## Classroom boundaries
Local demo only. Use fictional names and notes. The demo logins are public to everyone using this installation. No email, SMS, calendar invitations or meeting links are sent. Refresh to see changes made in other windows. Tabs in one browser profile share a session. Restarting signs users out while retaining data in schedule.db. To reset the demo, stop the server and move schedule.db to a private backup folder. Share only the original ZIP, excluding local databases and .venv.
