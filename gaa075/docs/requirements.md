# Requirements Engineering

## 1. System Overview

**Background.** A power bank rental service helps people charge their phones when they are away from home or do not have a charger. A customer can borrow a power bank from one station and return it to any supported station with a free slot.

**Problem.** Customers need to know where they can find an available power bank and where they can return it. If a return station is full, the system needs to show another station and explain that the rental is still open. The service operator needs accurate information about stations, batteries, and overdue rentals.

**Objectives.** The system will help customers find nearby stations, rent one power bank at a time, and return it to a supported station. It will calculate rental fees, settle simulated deposits, and update rental status when a rental becomes overdue or reaches the purchase limit. Administrators will be able to manage stations and power banks and review rental records.

**Scope.** The prototype has two roles, **User** and **Admin**, with ready-made demo accounts. It uses simulated location data, QR scans, and payments. It manages station availability, power banks, rental records, fees, deposits, refunds, and overdue rentals. It also provides a simulated clock for testing and demonstrations. Real GPS, physical QR scanner integration, and a live payment gateway are outside the prototype scope.

## 2. Stakeholders and System Users

| Stakeholder | Role or interest |
|---|---|
| Customer | Uses the **User** role to find stations, rent and return a power bank, and view rental and payment details. |
| Service administrator | Uses the **Admin** role to manage stations and power banks and review rental records, including overdue rentals. |
| Rental service operator | Needs accurate records of station availability, battery inventory, deposits, refunds, and purchases. |
| Station host | A venue such as a café or campus building that provides space for a station. The host needs accurate station information and wants visitors to be able to use the station. |
| System developer | Builds, tests, and maintains the prototype. The developer needs clear requirements and a way to test time-based behavior. |
| Payment provider (simulated) | Represents the external service that processes the deposit charge and refund. The prototype simulates its responses and records the result of each simulated payment operation. |

## 3. Requirements Elicitation and Analysis

The requirements are based on a review of the assignment brief and the student’s design decisions. The brief defines the main rental functions and allows simulated location, QR scans, and payments. The student’s decisions define the pricing, deposit, overdue threshold, full-station behavior, one-open-rental limit, user roles, login, inventory management, and simulated clock.

Scenario analysis was used to turn these decisions into testable requirements. The scenarios include a successful rental and return, a failed login, an invalid QR code, a second rental attempt, a full return station, an invalid inventory edit, and a return attempt after the fee reaches 99 CNY. Boundary value analysis was used to check the fee and rental status at five minutes, 24 hours, 48 hours, and the 99 CNY limit.

## 4. Functional Requirements

| ID | Testable requirement |
|---|---|
| **FR-01** | Using the user’s simulated location, the system shall list supported stations in order of increasing distance. It shall show the number of available power banks and free return slots at each station. |
| **FR-02** | The system shall accept a simulated QR scan to identify the pickup or return station. If the code is invalid or unknown, it shall show an error and leave rental and station records unchanged. |
| **FR-03** | After a valid pickup station QR scan, the system shall select an available power bank from that station. It shall start the rental only if the user has no open rental and the simulated **99 CNY** deposit charge succeeds. If the station has no available power bank, the system shall reject the rental attempt. Both **Active** and **Overdue** rentals count as open. |
| **FR-04** | When a rental starts, the system shall record the user, the selected power bank, the pickup station, the start time, the deposit, and the **Active** status. The station’s available power bank count shall decrease by one and its free slot count shall increase by one. If the rental attempt fails, the system shall create no new rental, retain no new deposit, and leave station counts unchanged. |
| **FR-05** | The system shall charge **0 CNY** for an elapsed time of up to and including five minutes. After five minutes, it shall charge **3 CNY per started hour**, counting from the rental start time. The fee shall be capped at **30 CNY** in each 24-hour period measured from the start time, including the current partial period. The total fee shall be capped at **99 CNY**. |
| **FR-06** | After the status check in FR-09, the system shall accept a return only for an open rental at a supported station with a free slot. It shall record the return station and time, mark the rental **Returned**, increase the station’s available power bank count by one, and decrease its free slot count by one. |
| **FR-07** | If an open rental is eligible for return but the selected station is full, the system shall reject the return and show the nearest supported station with a free slot, using the user’s simulated location. If all supported stations are full, it shall show that no free return slot is available. The rental shall remain open and the fee shall continue to accrue under FR-05 until the user returns the power bank or FR-09 closes the rental. |
| **FR-08** | On a successful return, the system shall deduct the final rental fee from the simulated **99 CNY** deposit, record the fee, and refund the remaining balance. A successful return within the first five minutes shall produce a **99 CNY** refund. |
| **FR-09** | Before displaying any rental record or performing any operation that depends on it, including a return, an overdue filter, or a new rental, the system shall update its status using the current clock. An open rental shall become **Overdue** when its elapsed time is greater than **48 hours**. The regular fee shall continue without an extra overdue penalty. If the fee has reached **99 CNY**, the system shall close the rental as **Purchased** and record the exact time when the fee first reached **99 CNY** as the closure time, even if the status check happens later. It shall keep the full deposit, record a zero refund, and mark the power bank as sold. It shall reject any return attempt for that rental without increasing station stock or issuing a refund. |
| **FR-10** | The system shall allow a User to view only their own open and closed rentals. It shall show the status, start time, return or closure time when available, and fee and refund details when applicable. |
| **FR-11** | The system shall allow an Admin to view station availability and all rental records. The Admin shall be able to filter the records to show rentals whose updated status is **Overdue**. |
| **FR-12** | The system shall allow users to sign in with ready-made **User** and **Admin** accounts. It shall grant access according to the account’s role. If the credentials are invalid, it shall show an error and keep the user signed out. A signed-in User or Admin shall be able to sign out. Signing out shall end the session and require a new sign-in to access protected functions. |
| **FR-13** | The system shall allow an Admin to add and edit stations and power bank records. It shall calculate available power bank and free slot counts from station capacity and battery records. It shall reject a change that sets capacity below the number of occupied slots, assigns a power bank to more than one station, or makes a rented or sold power bank available for rental. It shall also reject adding a power bank to a full station or moving a power bank into a full station. A rejected change shall leave the inventory records unchanged. |
| **FR-14** | In test or demo mode, the system shall allow an Admin to advance a simulated clock. The system shall use that clock to record rental start and return times, calculate fees, and update rental status. When the system restarts in test mode, it shall restore the last saved simulated time. Outside test or demo mode, the system shall use the current system time and hide the simulated clock controls. |

### Fee Boundary Values

The table assumes that the user has not returned the power bank and that the system has updated the rental status under FR-09.

| Elapsed time | Expected fee | Expected status |
|---|---:|---|
| 5 minutes | 0 CNY | Active |
| 5 minutes and 1 second | 3 CNY | Active |
| 24 hours | 30 CNY | Active |
| 24 hours and 1 second | 33 CNY | Active |
| 48 hours | 60 CNY | Active |
| 48 hours and 1 second | 63 CNY | Overdue |
| 74 hours | 96 CNY | Overdue |
| 74 hours and 1 second | 99 CNY | Purchased. A return attempt is rejected. |

## 5. Non-Functional Requirements

| ID | Quality attribute | Measurable requirement |
|---|---|---|
| **NFR-01** | Access control | The system shall deny access to protected functions when the visitor is signed out. It shall also deny access when a signed-in User attempts to open another customer’s rental record or use an Admin-only function. All three checks must pass. |
| **NFR-02** | Performance | With 20 stations and 500 sample rental records on the demo computer, the station list and the Admin rental list shall each load within two seconds in at least 19 out of 20 attempts. |
| **NFR-03** | Usability | A first-time user shall be able to sign in, find a station, start a simulated rental, and return the power bank within three minutes using the on-screen instructions, demo credentials, and provided test QR codes. |
| **NFR-04** | Reliability | A rejected rental, return, or inventory edit shall leave no partial changes from that operation. Repeating a completed return shall produce zero additional refunds and zero additional stock updates. A status update required by FR-09 may still take effect before an operation is rejected. |
| **NFR-05** | Data persistence | After a normal restart, all saved rental records, deposit and refund records, station records, and power bank records in the test dataset shall be retained. The station availability counts after restart shall match the saved inventory records. |
| **NFR-06** | Password storage | The system shall store a salted password hash for every account, including the demo accounts. A storage check shall confirm that 100% of stored account records contain a password hash and that zero account records store a plaintext password. |

## 6. Requirements Prioritisation Using MoSCoW

| Priority | Requirements | Reason |
|---|---|---|
| **Must Have** | FR-01 to FR-14, NFR-01, NFR-04, NFR-05, and NFR-06 | These requirements cover the complete rental process, login and password protection, inventory management, and a way to demonstrate time-based behavior. They also protect the accuracy of rental, payment, and inventory records. |
| **Should Have** | NFR-02 and NFR-03 | The performance and usability targets help users complete the demonstration smoothly. |
| **Could Have** | Station search by name and a fee preview before the user confirms a return. | These features make information easier to find during the rental process. |
| **Won’t Have in This Prototype** | Real GPS tracking, physical QR scanner integration, and a live payment gateway. | The prototype uses simulations for location, QR scans, and payments. |
