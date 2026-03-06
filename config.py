"""
=============================================================================
CONFIGURATION FILE (config.py) - Settings for the Email Desktop Agent
=============================================================================

This file contains ALL the settings for the Email Desktop Agent.
Think of it like the control panel/settings page of an app.

YOU MUST EDIT THIS FILE before running the agent for the first time!

IMPORTANT SECURITY NOTE:
    - NEVER share this file with your real password in it.
    - For Gmail, use an "App Password" instead of your real password.
      (Google: "Gmail App Password" to learn how to create one.)
    - For Outlook/Hotmail, you may also need an App Password.
=============================================================================
"""

# =============================================================================
# EMAIL ACCOUNT SETTINGS
# =============================================================================
# These are your login credentials for the email account the agent will manage.

# Your full email address (the account the agent will read/manage)
# Example: "john.doe@gmail.com"
EMAIL_ADDRESS = "your_email@gmail.com"  # <-- Replace with your real email

# Your password or App Password
# For Gmail: Go to Google Account > Security > 2-Step Verification > App Passwords
# For Outlook: Go to Microsoft Account > Security > App Passwords
# NEVER use your actual account password if you have 2FA enabled!
EMAIL_PASSWORD = "xxxx xxxx xxxx xxxx"  # <-- Replace with your Gmail App Password (16-char)


# =============================================================================
# EMAIL SERVER SETTINGS (IMAP = Reading, SMTP = Sending)
# =============================================================================
# These tell the agent WHERE to connect to read and send emails.
# Common settings for popular email providers:
#
# Gmail:
#   IMAP: imap.gmail.com, Port: 993
#   SMTP: smtp.gmail.com, Port: 587
#
# Outlook/Hotmail:
#   IMAP: outlook.office365.com, Port: 993
#   SMTP: smtp.office365.com, Port: 587
#
# Yahoo:
#   IMAP: imap.mail.yahoo.com, Port: 993
#   SMTP: smtp.mail.yahoo.com, Port: 587

# IMAP Settings (for READING emails)
IMAP_SERVER = "imap.gmail.com"  # The server address for reading emails
IMAP_PORT = 993                  # The port number (993 = secure SSL connection)

# SMTP Settings (for SENDING emails)
SMTP_SERVER = "smtp.gmail.com"   # The server address for sending emails
SMTP_PORT = 587                   # The port number (587 = secure TLS connection)


# =============================================================================
# SAFETY SETTINGS (Prevents system crashes and memory overload)
# =============================================================================
# These settings make sure the agent doesn't use too much of your computer's
# resources. Think of them as safety limits.

# Maximum percentage of RAM (memory) the agent is allowed to use.
# If your computer's memory usage goes above this, the agent PAUSES.
# Recommended: 85 for systems with 8GB RAM, 70 for 16GB+ RAM.
# Your system baseline is ~83%, so 90 is safe to avoid false pauses.
MAX_MEMORY_PERCENT = 90

# How many emails to process in one batch.
# Lower number = less memory used, but slower.
# Higher number = faster, but uses more memory.
# Recommended: 10 for most computers, 5 for older/slower computers.
BATCH_SIZE = 10

# How often (in seconds) the agent checks for new emails.
# 60  = check every 1 minute  (aggressive, uses more resources)
# 120 = check every 2 minutes (balanced)
# 300 = check every 5 minutes (conservative, uses less resources)
CHECK_INTERVAL = 120


# =============================================================================
# VIP / PRIORITY SENDERS
# =============================================================================
# Emails from these addresses will be marked as "IMPORTANT" automatically.
# Add email addresses of your boss, professor, family members, etc.
# The agent checks if ANY of these strings appear in the sender's address.

PRIORITY_SENDERS = [
    "admin@university.edu.pk",        # University admin
    "supervisor@research.org",         # Research supervisor
    "hr@techcompany.com",              # HR department
    "dean@graduate.studies.edu",       # Dean of graduate studies
    "team.lead@projectwork.com",       # Project team lead
]


# =============================================================================
# SPAM KEYWORDS
# =============================================================================
# If an email contains 2 or more of these keywords, it's classified as SPAM.
# Add words that commonly appear in spam/junk emails you receive.

SPAM_KEYWORDS = [
    "win a prize",          # Common in lottery scams
    "congratulations",      # Used in fake award emails
    "click here now",       # Urgent call-to-action (phishing)
    "limited time offer",   # Fake urgency
    "act now",              # Pressuring you to act quickly
    "free money",           # Too good to be true
    "earn extra cash",      # Get-rich-quick schemes
    "no obligation",        # Hiding the catch
    "risk-free",            # Nothing is truly risk-free
    "winner selected",      # Fake lottery
    "claim your reward",    # Phishing
    "verify your account",  # Phishing (banks never ask this via email)
    "suspended account",    # Scare tactic
    "nigerian prince",      # Classic scam
    "wire transfer",        # Money scam
    "bitcoin investment",   # Crypto scam
    "guaranteed income",    # Fake promises
    "miracle cure",         # Health scam
    "weight loss",          # Health spam
    "cheap medications",    # Pharmacy spam
]


# =============================================================================
# NEWSLETTER KEYWORDS
# =============================================================================
# Keywords that indicate an email is a newsletter or subscription.
# These emails will be moved to a "Newsletters" folder.

NEWSLETTER_KEYWORDS = [
    "unsubscribe",          # Almost all newsletters have this
    "weekly digest",        # Weekly summary emails
    "monthly newsletter",   # Monthly newsletters
    "view in browser",      # Newsletters often have this link
    "email preferences",    # Subscription management
    "manage subscriptions", # Subscription management
    "you received this",    # Common newsletter disclaimer
    "mailing list",         # Part of a mailing list
    "daily briefing",       # Daily news emails
    "weekly roundup",       # Weekly summary
    "top stories",          # News digests
    "trending now",         # Social media notifications
]


# =============================================================================
# AUTO-REPLY SETTINGS
# =============================================================================
# When enabled, the agent will automatically reply to important emails.
# This lets the sender know you've received their email.

# Set to True to enable auto-replies, False to disable
AUTO_REPLY_ENABLED = False  # Start with False until you're comfortable

# The message that will be sent as an auto-reply
# Keep it professional and brief!
AUTO_REPLY_MESSAGE = """Hello,

Thank you for your email. This is an automated acknowledgment to let you know
that I have received your message and will review it shortly.

If this is urgent, please feel free to follow up.

Best regards,
Email Desktop Agent (Automated Reply)
"""


# =============================================================================
# FILE PATHS (Where the agent stores its data)
# =============================================================================
# These files are created automatically. You don't need to create them manually.

# Log file - Records everything the agent does (for debugging)
LOG_FILE = "email_agent.log"

# Data file - Saves statistics and classification history (JSON format)
DATA_FILE = "email_agent_data.json"
