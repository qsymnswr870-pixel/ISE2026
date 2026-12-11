# Software Project Management

## 1. Project Plan

### Objectives

- Build a working Power Bank Rental System prototype that satisfies the Must Have requirements in `requirements.md`.
- Demonstrate the User workflow from finding a station and scanning its QR code to renting a power bank, returning it, and viewing the final fee and refund.
- Demonstrate the Admin workflow for monitoring stations and rental records, managing inventory, and advancing the simulated clock in test or demo mode.
- Verify that the prototype follows the documented requirements, use cases, and UML diagrams.

### Deliverables

| Deliverable | Expected output |
|---|---|
| Requirements and use cases | `requirements.md` and `use-cases.md`, including FR-01 to FR-14, the detailed use cases, and acceptance criteria. |
| UML models | One use case diagram, two activity diagrams, and two sequence diagrams for the documented rental and return workflows. |
| Project management plan | A work breakdown structure, weekly schedule, risk register, and task dependencies. |
| Working prototype | Source code in `gaa075/src`, with demo accounts and simulated location, QR scans, payments, and time controls. |
| Verification and testing | Test cases and recorded results in `gaa075/tests`, linked to the relevant requirements and acceptance criteria. |
| Final submission | A report of at least 1,200 words, a presentation of at least 10 slides, and the complete source code. The report is submitted electronically and in print. The presentation is submitted electronically. |

### Assumptions and Resources

- One student performs all planning, development, testing, documentation, and presentation work. The schedule assumes sequential work by one developer.
- The assignment brief lists Week 16 for submission. **15 December 2026 is the provisional deadline and must be confirmed with the instructor.** The schedule uses weeks relative to submission and does not assign dates to academic weeks.
- The requirements, use cases, and UML models are already prepared. Their WBS hours are planning estimates, not recorded time.
- The prototype will use a demo computer, Draw.io for UML, Git and GitHub for version control, two demo accounts, sample stations and power banks, and a controlled test dataset.
- Location, QR scans, and payment operations are simulated. The project uses the pricing and status rules already defined in the requirements.
- The remaining estimate is **30 hours of scheduled work**, plus **2 hours of contingency** for defects or submission issues.

## 2. Work Breakdown Structure

| WBS ID | Level 1 work package | Level 2 task | Estimated hours | Status |
|---|---|---|---:|---|
| 1.1 | Requirements and modelling | Document the scope, stakeholders, functional and non-functional requirements, and MoSCoW priorities. | 2 | Completed |
| 1.2 | Requirements and modelling | Document use cases, user stories, and acceptance criteria. | 2 | Completed |
| 1.3 | Requirements and modelling | Create and review one use case diagram, two activity diagrams, and two sequence diagrams. | 4 | Completed |
| 2.1 | Project planning | Confirm submission timing and prepare the WBS, Gantt schedule, dependencies, and risk register. | 2 | In progress |
| 3.1 | Prototype implementation | Set up persistent storage, demo accounts, sign-in, sign-out, role checks, and salted password hashes. Covers FR-12 and supports NFR-01, NFR-05, and NFR-06. | 3 | Completed |
| 3.2 | Prototype implementation | Implement the nearby station list, station counts, and simulated QR station lookup. Covers FR-01 and FR-02. | 2 | Completed |
| 3.3 | Prototype implementation | Implement fee calculation, overdue and Purchased status rules, and the simulated clock with restart persistence in test mode. Covers FR-05, FR-09, and FR-14. | 3 | Completed |
| 3.4 | Prototype implementation | Implement battery selection, the one-open-rental check, the simulated 99 CNY deposit, and rental creation. Covers FR-03 and FR-04, using the status check from FR-09. | 2 | Completed |
| 3.5 | Prototype implementation | Implement returns, full-station handling, final fee deduction, and simulated refunds. Covers FR-06 to FR-08, using FR-05 and FR-09. | 3 | Completed |
| 3.6 | Prototype implementation | Implement the User rental history, the Admin station and rental views, the overdue filter, and validated inventory edits. Covers FR-10, FR-11, and FR-13. | 2 | Completed |
| 4.1 | Verification and testing | Prepare test cases from the requirements and acceptance criteria. | 2 | Completed |
| 4.2 | Verification and testing | Run functional and non-functional checks, record results, fix blocking defects, and retest affected flows. | 3 | Completed |
| 5.1 | Report and submission | Assemble the final report, add verification results, and include the AI-use disclosure. | 3 | Completed |
| 5.2 | Report and submission | Prepare at least 10 slides and a live demonstration script. | 2 | Completed |
| 5.3 | Report and submission | Rehearse the presentation and Q&A, and verify the demonstration with the prepared dataset. | 2 | Planned |
| 5.4 | Report and submission | Check the electronic files and source code, prepare the printed report, and submit the deliverables. | 1 | Planned |
| | | **Total estimated work** | **38** | **8 completed, 30 remaining** |

## 3. Weekly Gantt Schedule

The schedule is relative to the submission week. The provisional submission date is **15 December 2026**, subject to instructor confirmation. The two week columns represent planning windows for a single developer. Tasks within each window are carried out in dependency order.

| WBS | Activity | Estimated hours | Before this plan | Week before submission | Submission week |
|---|---|---:|---|---|---|
| 1.1–1.3 | Requirements, use cases, and UML models | 8 | Complete | | |
| 2.1 | Project management plan and deadline confirmation | 2 | | Work | |
| 3.1–3.3 | Storage, account access, station lookup, pricing, status rules, and simulated clock | 8 | | Work | |
| 3.4–3.6 | Rental, return, rental records, and Admin inventory management | 7 | | Work | |
| 4.1 | Prepare test cases | 2 | | Work | |
| 4.2 | Verify, fix, and retest the prototype | 3 | | Work | |
| M1 | Prototype ready for the demonstration | 0 | | Milestone | |
| 5.1 | Assemble the report and add test evidence | 3 | | | Work |
| 5.2 | Prepare slides and demonstration script | 2 | | | Work |
| 5.3 | Rehearse the presentation and Q&A | 2 | | | Work |
| 5.4 | Verify and submit the report, slides, and source code | 1 | | | Work |
| M2 | Final submission | 0 | | | Milestone |
| | **Scheduled hours** | **38** | **8** | **22** | **8** |
| | **Contingency outside the work estimate** | **2** | | | **2** |

## 4. Risk Register

Probability and impact are rated Low, Medium, or High. The student owns all risks.

| ID | Risk | Probability | Impact | Response |
|---|---|---|---|---|
| R-01 | The confirmed submission date differs from the provisional date. | Medium | High | Confirm the deadline with the instructor during WBS 2.1. Update the schedule and prioritise Must Have work if less time is available. |
| R-02 | The remaining work takes longer than one developer can complete. | Medium | High | Check progress daily against the WBS. Finish the core rental and return workflows first, set aside Could Have features, and use the contingency for blocking work. |
| R-03 | Fee boundaries produce an incorrect charge or refund. | Medium | High | Use the approved fee table as the expected result. Test both sides of the five-minute and 24-hour boundaries and verify the exact time when the fee first reaches 99 CNY. |
| R-04 | An overdue or Purchased rental is shown with an outdated status. | Medium | High | Use the same status update before any rental display or dependent operation. Test a late status check and confirm that the saved Purchased closure time is the time the fee reached 99 CNY. |
| R-05 | A failed or repeated operation leaves inventory, rental records, or payments inconsistent. | Medium | High | Save related changes as one operation. Test a failed deposit, a repeated return, and an inventory edit that would exceed station capacity. |
| R-06 | A User accesses Admin functions or another user's rental record, or account passwords are exposed in storage. | Medium | High | Test access with both demo roles, including after sign-out. Inspect the account storage to verify that every password is represented by a salted hash. |
| R-07 | The simulated clock resets after a restart or cannot reproduce an overdue case. | Medium | Medium | Save simulated time in test mode and verify it after a restart. Use fixed test times for the 48-hour boundary and the Purchased threshold. |
| R-08 | The implementation differs from the requirements, use cases, or UML diagrams. | Medium | High | Review FR and UC references after each core workflow is implemented. Compare actual messages, status changes, and failure paths with the documented models before finalising the report. |
| R-09 | The live demonstration fails because the demo data has unexpected rental or station states. | Medium | High | Prepare a known demo dataset and rehearse with it. Include an available pickup station, a full return station, an alternative station, and a rental that can be advanced to Overdue. |
| R-10 | A required file is missing from the submission or the repository points to the wrong version. | Low | High | Use a final checklist for the report, slides, and complete source code. Verify that the intended files are present on `powerbank-v2` and that the report can be printed. |

## 5. Task Dependencies

A predecessor must provide its required output before the dependent task can be completed.

| Task | Predecessor(s) | Reason |
|---|---|---|
| 1.2 — Use cases and user stories | 1.1 | The use cases and acceptance criteria are based on the approved requirements. |
| 1.3 — UML models | 1.2 | The diagrams follow the documented main and alternative flows. |
| 2.1 — Project management plan | 1.1, 1.2 | The plan uses the agreed scope and workflows to estimate the work. |
| 3.1 — Storage and account access | 2.1 | The prototype work begins with the planned scope and priorities. |
| 3.2 — Station list and QR lookup | 3.1 | Station records require persistent storage, and User functions require account access. |
| 3.3 — Fees, status, and simulated clock | 3.1 | Time-based rules use saved rental records and saved test clock data. |
| 3.4 — Start rental | 3.2, 3.3 | The system must identify the station, select a battery, and refresh any existing rental before charging the deposit. |
| 3.5 — Return and settle deposit | 3.2, 3.3, 3.4 | A return needs a supported station, an existing rental and deposit, and the current fee and status. |
| 3.6 — User records and Admin tools | 3.2, 3.3, 3.4, 3.5 | The views and inventory checks depend on station, battery, rental, and payment records. |
| 4.1 — Prepare test cases | 1.1, 1.2 | Test cases come from requirements, use cases, and acceptance criteria. This task can be done before implementation is finished. |
| 4.2 — Verify and retest | 3.1–3.6, 4.1 | The prototype and test cases must be ready before the final verification run. |
| M1 — Prototype ready for demonstration | 4.2 | The core workflows must pass the demo checks. |
| 5.1 — Final report | 1.1–1.3, 2.1, 4.2 | The report brings together the documented design, project plan, and test evidence. |
| 5.2 — Slides and demo script | M1, 5.1 | The slides and demo script use the verified prototype and final report. |
| 5.3 — Rehearsal | 5.2 | The slides, demo dataset, and script must be ready for a timed practice run. |
| 5.4 — Final checks and submission | 5.1, 5.2, 5.3 | Check the report, slides, and source code before submission. |
| M2 — Final submission | 5.4 | The required deliverables have been checked and submitted. |
