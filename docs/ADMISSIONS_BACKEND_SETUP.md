# Optional Automated Backend Setup for RatanSec Admissions

`admissions.html` works **today with zero server cost** (students send their structured dossier + UTR proof straight to WhatsApp `+91-8700914564` or `patelratan460@gmail.com`, and you review & approve using `admissions-desk.html`).

If you later want **automatic email alerts + automatic Google Sheet rows** whenever someone clicks Submit, connect either free option in 5 minutes:

## Option A — Google Sheets + Apps Script (Free, Recommended)
1. Create a new Google Sheet named **RatanSec Admissions 2027**.
2. Open **Extensions → Apps Script** and paste:
   ```javascript
   function doPost(e) {
     var sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
     var d = JSON.parse(e.postData.contents);
     sheet.appendRow([new Date(), d.appId, d.name, d.email, d.phone, d.country, d.programCode, d.planType, d.fee.dueNow, d.utr]);
     MailApp.sendEmail("patelratan460@gmail.com", "[" + d.appId + "] New Academy Application", JSON.stringify(d, null, 2));
     return ContentService.createTextOutput("OK").setMimeType(ContentService.MimeType.TEXT);
   }
   ```
3. Click **Deploy → New Deployment → Web App** (*Execute as: Me*, *Who has access: Anyone*).
4. Copy the `/exec` URL and paste it into `CONFIG.webhookUrl` inside [`admissions.js`](../admissions.js).

## Option B — Formspree / Web3Forms (No Code)
1. Sign up on Formspree or Web3Forms and create a form pointing to `patelratan460@gmail.com`.
2. Paste your form endpoint URL into `CONFIG.webhookUrl` inside [`admissions.js`](../admissions.js).

## Option C — Automated Fee Checkout (Razorpay / Stripe)
- Once you register a verified Razorpay Payment Page (India INR / UPI / Cards) or Stripe Payment Link (Global), keep `admissions.html` as the Stage 1 application form, and send the Payment Link only **after** faculty approval in Stage 3 (matching international academy workflow!).
