# Power Bank Rental System

A campus power bank rental prototype for Introduction to Software Engineering. The browser interface uses a local Python server and SQLite. QR scans, deposits, and refunds are simulated.

## Run the application

Use Python 3.11 or later. The project uses the Python standard library. From the repository root, run:

~~~powershell
python gaa075/src/app.py --test-mode
~~~

Open the URL printed in the terminal if the browser does not open automatically. Keep the terminal running during the session. Press Ctrl+C in the terminal to stop the server. If the default port is in use, add --port 8766.

The test mode uses a separate SQLite database and enables the simulated clock and simulated deposit failures. Omit --test-mode to use the regular local database. To open the earlier Tkinter interface, add --desktop. The Tkinter interface and the desktop test cases require the Tk package that ships with standard Python installers on Windows.

## Demo accounts

| Role | Browser email | Password |
| --- | --- | --- |
| User | user@powerbank.example | UserDemo123! |
| Admin | admin@powerbank.example | AdminDemo123! |

The browser verifies these demo accounts against the local SQLite database. The earlier desktop interface uses the account names user and admin with the same passwords.

As User, rent at Campus Gate (ST-001). Try returning at Main Library (ST-002), which starts full, then return at Campus Gate and check My rentals. As Admin, use Inventory and Rental records to manage stations and power banks, advance the simulated clock in test mode, and filter overdue rentals.

## Verify

~~~powershell
python -B -m unittest discover -s gaa075/tests -v
~~~

Requirements, use cases, the project management plan, and recorded test results are in docs/. The UML and project planning diagrams are in diagrams/.
