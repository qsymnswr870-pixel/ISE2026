# Power Bank Rental System

Browser-based course prototype for renting and returning power banks at Library Station and Student Center Station.

## Run the demo

Open `index.html` in a desktop browser. Enter `LIB` for Library Station or `CTR` for Student Center Station and press **Scan**. The demo simulates a QR scan through typed input. Select **Rent a power bank (demo)** once the scanned station is shown and has available stock. You can have one active rental at a time.

To return the device, use the **Insert into … cabinet (demo)** button on any station card with a free slot. The destination cabinet receives one device, the active rental closes, and **Rental history** shows the pickup time, return time, and automatically paid fee. Return requires no code, password, or separate payment action. A full station disables its insertion button.

The fee is 2 CNY per started hour, with a minimum of 2 CNY. **Active rental** displays the 24-hour due time. **Preview overdue status (demo)** illustrates the overdue label using the existing due time.

## Demo data

The station counts, current rental, and history use browser-local storage. Use the same browser and page to restore them after refreshing. The operator summary reports aggregate stock, full stations, completed rentals, and pending payments. Older saved unpaid records can still be settled using their legacy simulated payment button.

The cabinet buttons and payment status are simulations. No hardware, customer account, or live payment provider is connected.
