import os
import smtplib
from email.message import EmailMessage


def send_report_email(report, reporter_email, listing):
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    send_to = os.getenv("REPORT_EMAIL_TO")

    if not host or not send_to:
        print("Report email not sent: SMTP_HOST or REPORT_EMAIL_TO is missing in .env")
        return

    lines = [
        f"Report #{report['report_id']}",
        f"Problem: {report['category']}",
        f"Reported by: {reporter_email}",
        f"Time: {report['created_at']:%Y-%m-%d %H:%M}",
        "",
    ]

    if listing is not None:
        lines += [
            "Listing",
            f"  ID: {listing['product_id']}",
            f"  Name: {listing['name']}",
            f"  Price: ${listing['price']}",
            f"  Type: {listing['category']} · {listing['condition']}",
            f"  Seller: {listing['seller_email']}",
            "",
        ]

    lines += ["Details", report["details"]]

    message = EmailMessage()
    message["Subject"] = f"[SLU Marketplace] Report #{report['report_id']}: {report['category']}"
    message["From"] = user or send_to
    message["To"] = send_to
    message["Reply-To"] = reporter_email
    message.set_content("\n".join(lines))

    try:
        if port == 465:
            server = smtplib.SMTP_SSL(host, port, timeout=15)
        else:
            server = smtplib.SMTP(host, port, timeout=15)
            if os.getenv("SMTP_USE_TLS", "true").lower() == "true":
                server.starttls()
        if user and password:
            server.login(user, password)
        server.send_message(message)
        server.quit()
    except Exception as error:
        print(f"Report email not sent: {error}")
