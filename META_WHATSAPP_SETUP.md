# Parent Alerts (No API Credentials Required)

This project version uses in-app alerts and WhatsApp click-to-chat. It does not send WhatsApp or SMS automatically and does not require Twilio or Meta credentials.

1. Add the guardian phone/WhatsApp number to the student record. Use the international country code (for India, +91...).
2. Enable guardian notifications for the student if you want the WhatsApp action to appear.
3. Finalize the class attendance after checking it.
4. Open Admin Control -> Parent Alerts. The system creates an in-app record for each absent student and an optional WhatsApp manual record when guardian notifications and a number are present.
5. Click Open WhatsApp. Review the prefilled text in WhatsApp and press Send manually.

Daily alerts and seven-consecutive-working-day alerts use the existing attendance finalization and holiday logic. No message is sent without a human action.
