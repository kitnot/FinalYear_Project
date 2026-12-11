"""Legacy sender compatibility shim. Parent alerts are manual in this version.

No external messaging APIs are called. WhatsApp messages are prepared as
click-to-chat links by the notifications route; a user must press Send.
"""

def send_message(channel, recipient, message, alert_type=None, student=None, attendance_date=None):
    return False, None, "Automatic messaging is disabled in this version. Use the in-app alert and WhatsApp click-to-chat button."
