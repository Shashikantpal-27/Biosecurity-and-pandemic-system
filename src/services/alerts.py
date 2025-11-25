import smtplib
from email.mime.text import MIMEText
from src.config import ALERT_EMAIL, SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, FROM_EMAIL, TWILIO_SID, TWILIO_TOKEN, TWILIO_FROM, ALERT_SMS

def send_email_alert(payload):
    if not (ALERT_EMAIL and SMTP_HOST and FROM_EMAIL):
        return {"email": "skipped"}
    body = f"Level: {payload['level']}\nRisk Score: {payload['risk_score']:.2f}\nProbability: {payload['probability']:.2f}\nCI: {payload['confidence_interval']}"
    msg = MIMEText(body)
    msg["Subject"] = "Biosecurity Alert"
    msg["From"] = FROM_EMAIL
    msg["To"] = ALERT_EMAIL
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        if SMTP_USER and SMTP_PASS:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
        server.sendmail(FROM_EMAIL, [ALERT_EMAIL], msg.as_string())
    return {"email": "sent"}

def send_sms_alert(payload):
    if not (TWILIO_SID and TWILIO_TOKEN and TWILIO_FROM and ALERT_SMS):
        return {"sms": "skipped"}
    from twilio.rest import Client
    client = Client(TWILIO_SID, TWILIO_TOKEN)
    body = f"{payload['level']} risk; score {payload['risk_score']:.1f}; p={payload['probability']:.2f}"
    client.messages.create(body=body, from_=TWILIO_FROM, to=ALERT_SMS)
    return {"sms": "sent"}

def maybe_alert(payload):
    if payload["level"] in ["High", "Critical"]:
        res1 = send_email_alert(payload)
        res2 = send_sms_alert(payload)
        return {"alerts": {**res1, **res2}}
    return {"alerts": "none"}