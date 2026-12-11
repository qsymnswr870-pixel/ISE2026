# Software Test Results

## Test Setup

The prototype was tested on Windows with Python 3.15.2 and SQLite. The original checks covered the Tkinter interface. The current browser interface was verified with Chromium from a clean copy of the application. The automated tests used temporary databases with demo accounts and sample records. Simulated time was used for fee and rental status checks.

Run from the repository root with `python -B -m unittest discover -s gaa075/tests -v`.

## Test Cases and Results

| ID | Requirements | Test and expected result | Actual result |
|---|---|---|---|
| TC-01 | FR-01, FR-02 | Change the simulated location and check that the station order changes. A known QR code identifies its station. An unknown code leaves the records unchanged. | Pass. The order changed, `ST-002` identified Main Library, and `ST-999` was rejected. |
| TC-02 | FR-03, FR-04, NFR-04 | Rent from `ST-001`. Save one Active rental with a 99 CNY deposit, reduce available stock by one, and increase free slots by one. Reject a second rental. | Pass. Campus Gate showed one available power bank and three free slots. No second rental was created. |
| TC-03 | FR-03, FR-04, NFR-04 | Simulate a failed deposit and try to rent from an empty station. Both attempts should leave the rental and inventory records unchanged. | Pass. Both requests were rejected and the records stayed unchanged. |
| TC-04 | FR-05 | Check the fee immediately before, at, and after the billing boundaries. | Pass. The fee was 0 CNY at five minutes, 3 CNY one second later, 30 CNY at 24 hours, and 33 CNY one second later. It reached 99 CNY at 74 hours and one second. |
| TC-05 | FR-06, FR-08, NFR-04 | Return after five minutes and one second. Record a 3 CNY fee and 96 CNY refund, add the battery to the return station, and reject a repeat return. | Pass. The rental was Returned, the amount and station counts were correct, and the repeat made no changes. |
| TC-06 | FR-07, NFR-04 | Return to a full station from two simulated locations. Offer the nearest station with space. When all stations are full, show a message and keep the rental open. | Pass. The alternative changed with location. With no slot available, the rental remained open and the fee continued. |
| TC-07 | FR-09 | Check status at 48 hours and one second later. After the fee reaches 99 CNY, reject the return and record the threshold time as the closure time. | Pass. The rental stayed Active at 48 hours, became Overdue one second later, and became Purchased at the correct threshold with zero refund. The battery was marked Sold. |
| TC-08 | FR-10, FR-11, NFR-01 | With records from two users, check that a User sees only their own records. Confirm that Admin sees all records and can filter for Overdue only. | Pass. The User saw one owned record, Admin saw both, and the overdue filter returned only the overdue record. |
| TC-09 | FR-12, NFR-01 | Try invalid credentials, sign in with both demo roles, and sign out. Protected views should be unavailable when signed out. | Pass. Invalid credentials were rejected, role-specific views opened, and sign-out closed the protected views. |
| TC-10 | FR-13, NFR-04 | Add and edit a station, then add and move a power bank. Try to exceed capacity, lower capacity below occupancy, add a duplicate battery ID, and move rented or sold batteries. | Pass. Valid changes were saved and invalid changes were rejected. Rejected changes left inventory unchanged. |
| TC-11 | FR-14, NFR-05 | Advance the clock as Admin, verify that a User cannot advance it, finish a rental, and reopen the database. | Pass. The saved clock, rental times, payment amounts, and inventory counts were retained. |
| TC-12 | NFR-06 | Inspect both demo accounts for salted password hashes and plaintext passwords. | Pass. Both accounts had salted hashes and the database contained neither plaintext password. |
| TC-13 | FR-08, NFR-04 | Send two return requests at the five-minute boundary. One return should succeed, with a single 99 CNY refund and one stock update. | Pass. Exactly one return completed with a 0 CNY fee and a 99 CNY refund. |
| TC-14 | NFR-02 | Refresh the station list and the Admin rental list 20 times each with 20 stations and 500 sample rentals. At least 19 attempts per list should take two seconds or less. | Pass. Both lists met the target in 20 of 20 attempts. The slowest refreshes were 0.001 seconds for stations and 0.017 seconds for Admin rentals. |
| TC-15 | NFR-03 | Give a first-time user the demo credentials and a test QR code. Time the full workflow from sign-in to return confirmation. The target is three minutes or less. | Pass. A first-time user completed the desktop sign-in, rental, and return workflow in approximately 1 min 40 sec. Campus Gate (ST-001) confirmed the return with a 0 CNY fee and a 99 CNY simulated refund. In a follow-up run on the browser interface, the same participant completed the workflow in an estimated 30–40 seconds. |

## Browser Interface Verification

| ID | Requirements | Test and expected result | Actual result |
|---|---|---|---|
| WEB-01 | FR-03, FR-06–FR-08, FR-12, FR-14, NFR-01 | Reject unauthenticated and cross-origin actions. Sign in as each demo role, reject unauthorized role actions, rent at ST-001, reject a return to full ST-002, return at ST-001, and sign out. | Pass. The browser API enforced access and role checks, preserved the rental when ST-002 was full, recorded the 99 CNY refund, and invalidated the session on sign-out. |

## Summary

All 15 automated tests passed, including the browser backend regression. The performance measurements cover database reads and desktop table updates on the test computer. The timed first-time usability result of approximately 1 min 40 sec was measured on the desktop interface. The same participant repeated the workflow on the browser interface in an estimated 30–40 seconds. This follow-up result is recorded separately from the first-time test.
