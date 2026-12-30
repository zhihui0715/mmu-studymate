"""mailer.py - sends the 6-digit code from the team Gmail.          [OWNER: Zhi Hui]

The address and its App Password come from the .env file (see .env.example), never from the code,
because .env is not on GitHub. Without them mail_ready() is False: sign up works without a code.
"""
import os                                        # built-in: environment variables
import smtplib                                   # built-in: sends email
import ssl                                       # built-in: encrypted connection
from email.message import EmailMessage           # built-in: one email


def mail_ready():
    """True when .env has both the team Gmail and its App Password."""
    return bool(os.environ.get('MAIL_ADDRESS') and os.environ.get('MAIL_APP_PASSWORD'))


def send_code(to, code, minutes):
    """Emails the code. Returns True when Gmail accepted it."""
    message = EmailMessage()
    message['Subject'] = 'Your StudyMate code'
    message['From'] = f"MMU StudyMate <{os.environ['MAIL_ADDRESS']}>"
    message['To'] = to
    message.set_content(f'Your StudyMate code is {code}\n\n'
                        f'It works for {minutes} minutes. If you did not sign up, ignore this email.')
    try:
        with smtplib.SMTP('smtp.gmail.com', 587, timeout=10) as server:    # 587: the port for encrypted email
            server.starttls(context=ssl.create_default_context())          # from here on everything is encrypted
            server.login(os.environ['MAIL_ADDRESS'], os.environ['MAIL_APP_PASSWORD'])
            server.send_message(message)
        return True
    except (smtplib.SMTPException, OSError):     # wrong App Password, no internet, ...
        return False
