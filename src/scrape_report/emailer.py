"""Email delivery via SMTP."""

from __future__ import annotations

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path


def send_report(
    report_path: Path,
    email_config: dict,
    subject: str | None = None,
) -> None:
    """Send a report file via SMTP.

    email_config keys: smtp_host, smtp_port, username, password, from_addr, to_addrs
    """
    host = email_config["smtp_host"]
    port = int(email_config.get("smtp_port", 587))
    username = email_config.get("username", "")
    password = email_config.get("password", "")
    from_addr = email_config.get("from_addr", username)
    to_addrs = email_config.get("to_addrs", [])

    if not to_addrs:
        raise ValueError("email.to_addrs must not be empty")

    msg = MIMEMultipart()
    msg["From"] = from_addr
    msg["To"] = ", ".join(to_addrs)
    msg["Subject"] = subject or f"Scrape Report — {report_path.name}"

    msg.attach(MIMEText(f"Attached: {report_path.name}", "plain"))

    # Attach file
    with open(report_path, "rb") as f:
        part = MIMEBase("application", "octet-stream")
        part.set_payload(f.read())
    encoders.encode_base64(part)
    part.add_header("Content-Disposition", f'attachment; filename="{report_path.name}"')
    msg.attach(part)

    with smtplib.SMTP(host, port) as server:
        server.ehlo()
        if port != 25:
            server.starttls()
            server.ehlo()
        if username:
            server.login(username, password)
        server.sendmail(from_addr, to_addrs, msg.as_string())
