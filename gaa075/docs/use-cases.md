# Use Cases and User Stories

## 1. System Actors

| Actor | Description |
|---|---|
| User | A signed-in customer who finds stations, rents and returns power banks, and views their own rental and payment details. |
| Admin | A signed-in administrator who manages stations and power banks, reviews rental records, and controls the simulated clock in test or demo mode. |
| Payment Provider (Simulated) | A supporting actor that represents the payment service. The prototype simulates the deposit charge and refund. |

## 2. Use Case List

| ID | Use case | Actors | Related requirements |
|---|---|---|---|
| UC-01 | Sign In or Sign Out | User, Admin | FR-12 |
| UC-02 | Find Nearby Stations | User | FR-01 |
| UC-03 | Rent Power Bank | User, Payment Provider (Simulated) | FR-02, FR-03, FR-04, FR-09 |
| UC-04 | Return Power Bank | User, Payment Provider (Simulated) | FR-01, FR-02, FR-05, FR-06, FR-07, FR-08, FR-09 |
| UC-05 | View Own Rental Records | User | FR-05, FR-09, FR-10 |
| UC-06 | Monitor Stations and Rental Records | Admin | FR-05, FR-09, FR-11 |
| UC-07 | Manage Inventory | Admin | FR-13 |
| UC-08 | Control Simulated Clock | Admin | FR-14 |

Fee calculation and rental status updates are system behavior used within the relevant use cases. Station capacity is checked when a user returns a power bank or an administrator changes inventory.

## 3. Detailed Use Cases

### UC-03 Rent Power Bank

**Description.** A User scans a station QR code. The system selects an available power bank from that station and starts the rental after a successful simulated deposit charge.

**Actors.** User (primary), Payment Provider (Simulated) (supporting).

**Related requirements.** FR-02, FR-03, FR-04, FR-09.

**Preconditions.**

- The User is signed in.
- The User has access to a station QR code for the simulated scan.

**Main success scenario.**

1. The User starts the rental process and submits a simulated QR scan.
2. The system identifies the pickup station from the QR code.
3. The system updates any existing rental for the User according to FR-09. It confirms that the User has no open rental. Both Active and Overdue rentals count as open.
4. The system selects an available power bank from the pickup station.
5. The system requests a simulated deposit charge of 99 CNY and receives a successful result.
6. The system records the User, selected power bank, pickup station, start time, deposit, and Active status.
7. The system reduces the station’s available power bank count by one and increases its free slot count by one.
8. The system shows the rental confirmation.

**Alternative and exception flows.**

- **2a. Invalid or unknown QR code.** The system shows an error. It leaves rental and station records unchanged.
- **3a. The User already has an open rental.** The system rejects the new rental. It does not charge another deposit or change station counts.
- **4a. No power bank is available.** The system rejects the rental attempt. It does not charge a deposit or change station counts.
- **5a. The simulated deposit charge fails.** The system rejects the rental attempt. It creates no new rental, retains no new deposit, and leaves station counts unchanged.

**Postconditions.**

- **Success.** One new Active rental exists. The 99 CNY deposit is recorded, and the selected power bank is no longer available to rent.
- **Failure.** No new rental or deposit is retained, and station counts are unchanged. A status update to an existing rental under FR-09 can still take effect if the system reached step 3.

### UC-04 Return Power Bank

**Description.** A User scans a supported station’s QR code to return a power bank. The system verifies the rental status and slot availability, calculates the final fee, and settles the simulated deposit.

**Actors.** User (primary), Payment Provider (Simulated) (supporting).

**Related requirements.** FR-01, FR-02, FR-05, FR-06, FR-07, FR-08, FR-09.

**Preconditions.**

- The User is signed in.
- The User has a rental record for the power bank and a station QR code for the simulated scan.

**Main success scenario.**

1. The User starts the return process and submits a simulated QR scan.
2. The system identifies the return station from the QR code.
3. The system calculates the elapsed time and fee using FR-05, updates the rental status using FR-09, and confirms that the rental is still open.
4. The system confirms that the return station has a free slot.
5. The system records the return station and time and marks the rental Returned. It increases the station’s available power bank count by one and decreases its free slot count by one.
6. The system deducts the final fee from the 99 CNY deposit and records the simulated refund of the remaining balance.
7. The system shows the return confirmation, final fee, and refund.

**Alternative and exception flows.**

- **2a. Invalid or unknown QR code.** The system shows an error. It leaves rental and station records unchanged.
- **3a. More than 48 hours have elapsed and the fee is below 99 CNY.** The system updates the rental to Overdue and continues to step 4. The regular fee applies without an additional penalty.
- **3b. The fee has reached 99 CNY or the rental is already Purchased.** The system rejects the return. If the rental has just been identified as Purchased, the system records the time when the fee first reached 99 CNY as the closure time. The full deposit is kept and the refund is zero. The return attempt does not increase station stock or issue a refund.
- **3c. The rental is already Returned or there is no matching rental.** The system rejects the request and makes no stock or refund changes.
- **4a. The return station is full.** The system rejects the return and shows the nearest supported station with a free slot, based on the User’s simulated location. If no slot is available, it shows a message. The rental stays open, and the fee continues until a successful return or closure under FR-09.
- **6a. The rental lasted five minutes or less.** The fee is 0 CNY, and the simulated refund is 99 CNY. The return completes normally.

**Postconditions.**

- **Success.** The rental is Returned, the power bank is available at the return station, and the final fee and refund are recorded.
- **Rejected return.** The attempt does not add the power bank to station stock or issue a refund. If the fee reached 99 CNY, the rental is Purchased and the bank is recorded as sold.

### UC-07 Manage Inventory

**Description.** An Admin adds or edits station and power bank records. The system validates each change and calculates station counts from station capacity and battery records.

**Actors.** Admin (primary).

**Related requirements.** FR-13.

**Preconditions.**

- The Admin is signed in.
- For an edit, the station or power bank record already exists.

**Main success scenario.**

1. The Admin opens the inventory management view.
2. The Admin chooses to add or edit a station or power bank.
3. The Admin enters the station details or power bank details, including the station assignment when applicable.
4. The system validates station capacity, free slots, battery assignments, and battery status.
5. The system saves the valid change.
6. The system updates the displayed available power bank and free slot counts for each affected station.

**Alternative and exception flows.**

- **4a. Capacity is below the number of occupied slots.** The system rejects the change.
- **4b. The target station is full.** The system rejects an attempt to add or move a power bank into that station.
- **4c. The change would assign a power bank to more than one station.** The system rejects the change.
- **4d. The change would make a rented or sold power bank available for rental.** The system rejects the change.

**Postconditions.**

- **Success.** The new or edited record is saved. The counts for all affected stations match the saved capacity and battery records.
- **Failure.** The rejected change leaves station records, battery records, and inventory counts unchanged.

## 4. User Stories and Acceptance Criteria

| ID | User story | Acceptance criteria | Related use cases |
|---|---|---|---|
| US-01 | As a User, I want to find nearby stations so I can see where I can rent or return a power bank. | Given a simulated location and two stations at different distances, the station list shows the closer station first. Each row shows the available power bank count and free return slot count. | UC-02 |
| US-02 | As a User, I want to scan a station QR code and rent a power bank so I can charge my phone. | Given a valid station QR code, one available power bank, no open rental, and a successful simulated deposit charge, the system selects the available power bank, records a 99 CNY deposit, and creates one Active rental. Available stock decreases by one. If I already have an Active or Overdue rental, the system creates no second rental and charges no second deposit. | UC-03 |
| US-03 | As a User, I want to return a power bank and see my refund so I know the final cost. | Given a supported station with a free slot, a return at exactly five minutes closes the rental as Returned, increases available stock by one, and refunds 99 CNY. Given the same conditions for a return after five minutes and one second, the fee is 3 CNY and the refund is 96 CNY. | UC-04 |
| US-04 | As a User, I want to find another return station when my selected station is full so I can complete my return. | Given a full station and two supported stations with free slots at different distances, the system rejects the selected station and shows the closer alternative. Given that every supported station is full, it shows that no free slot is available. In both cases, the rental stays open if its fee is below 99 CNY, and the failed return does not stop the fee. | UC-04 |
| US-05 | As a User, I want to see my current rental status and payment details so I know whether I can still return the power bank. | At 48 hours exactly, the rental is Active. At 48 hours and one second, it is Overdue. If the first status check after the 99 CNY limit occurs at 75 hours, the rental displays Purchased with a closure time of 74 hours and one second after the start, at one-second test precision. The refund is zero, and a return is rejected. | UC-04, UC-05 |
| US-06 | As a User, I want to sign in and sign out so I can control access to my account. | Valid User demo credentials open User functions. Invalid credentials leave me signed out. After signing out, opening my rental records requires signing in again. | UC-01, UC-05 |
| US-07 | As an Admin, I want to see station availability and filter overdue rentals so I can monitor the service. | Given Active, Overdue, Returned, and Purchased records, the overdue filter shows only records whose updated status is Overdue. The station view shows the current available power bank and free slot counts. | UC-06 |
| US-08 | As an Admin, I want to add and edit stations and power banks so I can keep the inventory accurate. | An Admin can add a station with capacity for two power banks and add two available power banks to it. The station then shows two available power banks and zero free slots. Adding or moving a third power bank into that station is rejected. Reducing its capacity to one is also rejected. Both rejections leave the records and counts unchanged. | UC-07 |
| US-09 | As an Admin, I want to advance the simulated clock so I can test overdue rentals without waiting. | In test mode, advancing an Active rental’s elapsed time from 48 hours to 48 hours and one second makes it Overdue when the record is next displayed. After a restart in test mode, the system restores the saved simulated time. Outside test or demo mode, the simulated clock controls are hidden. | UC-06, UC-08 |
| US-10 | As an Admin, I want to sign in with my Admin account so I can manage inventory and view all rental records. | Valid Admin demo credentials grant access to inventory management and all rental records. Valid User demo credentials do not grant access to these Admin functions. After the Admin signs out, opening either function requires signing in again. | UC-01, UC-06, UC-07 |
