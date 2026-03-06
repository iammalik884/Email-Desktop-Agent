"""
=============================================================================
EMAIL DESKTOP AGENT - Built with Experta Expert System Framework
=============================================================================
Author  : MPhil Student Project
Purpose : Automate email tasks (classify, prioritize, auto-reply, organize)
          using an expert system (rule-based AI agent).
Safety  : Memory-safe with batch processing and resource monitoring.
=============================================================================

HOW THIS WORKS (Simple Explanation):
-------------------------------------
Think of this agent like a smart mail sorter at a post office:
1. It READS your emails (connects to your email account).
2. It THINKS about each email using RULES (like "if from boss -> important").
3. It ACTS on emails (moves to folders, sends auto-replies, flags urgent ones).
4. It MONITORS itself so it never uses too much computer memory.

The "Experta" framework lets us write IF-THEN rules, just like:
  IF email is from my boss THEN mark it as high priority.
  IF email subject contains "unsubscribe" THEN it is a newsletter.
=============================================================================
"""

# =============================================================================
# STEP 1: IMPORT ALL THE LIBRARIES WE NEED
# =============================================================================

# 'experta' is our expert system framework - it lets us create rules and facts
from experta import *  # noqa: F403, F401 - Import everything from experta

# 'imaplib' lets us READ emails from an email server (like Gmail, Outlook)
import imaplib

# 'smtplib' lets us SEND emails through an email server
import smtplib

# 'email' helps us understand the structure of an email (subject, body, etc.)
import email
from email.mime.text import MIMEText  # For creating plain text email messages
from email.mime.multipart import MIMEMultipart  # For creating emails with attachments
from email.header import decode_header  # For reading email subject lines properly

# 'datetime' lets us work with dates and times (when was email sent?)
from datetime import datetime, timedelta

# 'os' lets us interact with the operating system (files, folders, etc.)
import os

# 'json' lets us save and load settings/data in a readable format
import json

# 'logging' lets us keep a diary of what the agent does (for debugging)
import logging

# 'psutil' lets us check how much memory/CPU our program is using
import psutil

# 'sys' gives us access to Python system functions (like exiting the program)
import sys

# 'time' lets us add pauses/delays between operations
import time

# 're' lets us search for patterns in text (like finding email addresses)
import re

# 'threading' lets us run tasks in the background (like a timer)
import threading

# 'gc' is the garbage collector - it cleans up unused memory
import gc

# 'signal' lets us handle shutdown signals gracefully
import signal

# 'traceback' helps us print detailed error information
import traceback

# Import our configuration settings from the config file
from config import (
    EMAIL_ADDRESS,       # Your email address (e.g., "you@gmail.com")
    EMAIL_PASSWORD,      # Your email password or app-specific password
    IMAP_SERVER,         # Server to READ emails (e.g., "imap.gmail.com")
    IMAP_PORT,           # Port number for reading (usually 993)
    SMTP_SERVER,         # Server to SEND emails (e.g., "smtp.gmail.com")
    SMTP_PORT,           # Port number for sending (usually 587)
    MAX_MEMORY_PERCENT,  # Maximum memory usage allowed (e.g., 70%)
    BATCH_SIZE,          # How many emails to process at once (e.g., 10)
    CHECK_INTERVAL,      # How often to check for new emails (in seconds)
    PRIORITY_SENDERS,    # List of important email addresses
    SPAM_KEYWORDS,       # Words that indicate spam emails
    NEWSLETTER_KEYWORDS, # Words that indicate newsletter emails
    AUTO_REPLY_ENABLED,  # Whether to send automatic replies
    AUTO_REPLY_MESSAGE,  # The message to send in auto-replies
    LOG_FILE,            # Where to save the log file
    DATA_FILE,           # Where to save processed email data
)


# =============================================================================
# STEP 2: SET UP LOGGING (Our Agent's Diary)
# =============================================================================
# Logging writes messages to a file so we can see what the agent did.
# Think of it like a diary: "9:00 AM - Checked emails. Found 5 new ones."

# Create a logger object with our agent's name
logger = logging.getLogger("EmailDesktopAgent")

# Set the logging level to INFO (records important events, not every tiny detail)
logger.setLevel(logging.INFO)

# Create a handler that writes log messages to a FILE
file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")

# Create a handler that also PRINTS log messages to the screen (console)
console_handler = logging.StreamHandler(sys.stdout)

# Define the FORMAT of each log message: [TIME] LEVEL - Message
log_format = logging.Formatter(
    "[%(asctime)s] %(levelname)s - %(message)s",  # Example: [2026-03-06 10:00:00] INFO - Checked emails
    datefmt="%Y-%m-%d %H:%M:%S"  # Date format: Year-Month-Day Hour:Minute:Second
)

# Apply the format to both handlers
file_handler.setFormatter(log_format)
console_handler.setFormatter(log_format)

# Add both handlers to our logger
logger.addHandler(file_handler)
logger.addHandler(console_handler)


# =============================================================================
# STEP 3: DEFINE "FACTS" (Things the Agent Knows About Each Email)
# =============================================================================
# In an expert system, a "Fact" is a piece of information.
# When we tell the agent about an email, we create an EmailFact.
# The agent's rules then look at these facts to make decisions.

class EmailFact(Fact):
    """
    An EmailFact stores all the information about ONE email.

    Think of it like a card in a card catalog at a library:
    - Each card has the book's title, author, subject, etc.
    - Each EmailFact has the email's subject, sender, body, etc.

    Fields:
        msg_id      : A unique ID number for this email (like a serial number)
        sender      : Who sent the email (e.g., "boss@company.com")
        subject     : The subject line of the email (e.g., "Meeting Tomorrow")
        body        : The main text/content of the email
        date_str    : When the email was sent (as text)
        has_attach  : True if the email has files attached, False otherwise
        is_read     : True if the email has been read, False if it's new
        size        : How big the email is (in bytes, like file size)
    """
    pass  # 'pass' means we don't need to add anything else - Experta handles it


class SystemStatus(Fact):
    """
    SystemStatus stores information about our computer's health.

    Think of it like a car's dashboard:
    - It shows fuel level (memory), speed (CPU), temperature, etc.
    - We check this to make sure our agent isn't overloading the computer.

    Fields:
        memory_percent : How much of the computer's RAM is being used (0-100%)
        cpu_percent    : How much of the CPU is being used (0-100%)
    """
    pass


class EmailClassification(Fact):
    """
    After the agent analyzes an email, it creates a Classification.

    Think of it like putting a LABEL/STICKER on a letter:
    - "IMPORTANT" sticker on mail from your boss
    - "JUNK" sticker on spam mail
    - "NEWSLETTER" sticker on subscription emails

    Fields:
        msg_id   : Which email this classification belongs to
        category : The label/category (e.g., "spam", "important", "newsletter")
        priority : How urgent it is (1=highest/most urgent, 5=lowest/least urgent)
        action   : What to do with it (e.g., "move_to_folder", "auto_reply", "flag")
        folder   : Which folder to move it to (e.g., "Important", "Spam", "Archive")
    """
    pass


class ProcessingComplete(Fact):
    """
    A signal that tells the agent "I'm done classifying this email."

    Think of it like raising your hand to say "I'm finished with this one!"

    Fields:
        msg_id : Which email we finished processing
    """
    pass


# =============================================================================
# STEP 4: THE MAIN AGENT - EmailDesktopAgent (The Brain)
# =============================================================================
# This is the HEART of our program. It contains all the RULES that tell
# the agent how to handle different types of emails.

class EmailDesktopAgent(KnowledgeEngine):
    """
    The EmailDesktopAgent is our expert system's "brain."

    It works like this:
    1. We TELL it facts (email information, system status).
    2. It CHECKS its rules to see which ones match.
    3. It FIRES the matching rules (takes action).

    Think of it like a very organized secretary:
    - You hand them a letter.
    - They check their rulebook.
    - They file the letter, reply to it, or flag it as urgent.
    """

    def __init__(self):
        """
        Initialize the agent. This runs ONCE when we first create the agent.
        Sets up empty containers to track what the agent has done.
        """
        super().__init__()  # Initialize the parent class (KnowledgeEngine)

        # A dictionary to store all email classifications (like a filing cabinet)
        # Key = email ID, Value = classification details
        self.classifications = {}

        # A list to store actions the agent wants to take (like a to-do list)
        # Each action is a dictionary with 'type', 'msg_id', 'details'
        self.pending_actions = []

        # Statistics counter - tracks how many emails of each type we've seen
        self.stats = {
            "total_processed": 0,     # Total emails looked at
            "spam_detected": 0,       # Emails identified as spam
            "important_flagged": 0,   # Emails marked as important
            "newsletters_found": 0,   # Emails identified as newsletters
            "auto_replies_sent": 0,   # Automatic replies we sent
            "errors": 0,              # Errors encountered
        }

    # -----------------------------------------------------------------
    # RULE 1: STARTUP RULE - Runs when the agent first starts
    # -----------------------------------------------------------------
    @DefFacts()
    def initial_facts(self):
        """
        This special method runs AUTOMATICALLY when the engine starts.
        It creates the very first facts that the agent knows.

        Think of it like the agent waking up and saying:
        "Good morning! I'm ready to work. Let me check the computer first."
        """
        logger.info("Agent is waking up... Initializing knowledge base.")

        # Yield an InitialFact - this tells Experta "the engine has started"
        yield Fact(agent_status="running")

        # Check the computer's current memory and CPU usage
        memory = psutil.virtual_memory().percent  # e.g., 45.2 (meaning 45.2%)
        cpu = psutil.cpu_percent(interval=0.5)    # e.g., 12.3 (meaning 12.3%)

        # Create a SystemStatus fact with the current readings
        yield SystemStatus(memory_percent=memory, cpu_percent=cpu)

        logger.info(f"System check: Memory={memory:.1f}%, CPU={cpu:.1f}%")

    # -----------------------------------------------------------------
    # RULE 2: MEMORY SAFETY CHECK - Prevents system overload
    # -----------------------------------------------------------------
    @Rule(
        SystemStatus(memory_percent=P(lambda x: x > MAX_MEMORY_PERCENT))
        # This rule FIRES when memory usage exceeds our safety limit.
        # P() is a "Predicate" - it's a test/condition.
        # lambda x: x > 70 means "is x greater than 70?"
    )
    def memory_overload_protection(self):
        """
        SAFETY RULE: If the computer's memory is too high, STOP processing.

        Think of it like a circuit breaker in your house:
        - If too much electricity flows, the breaker TRIPS to prevent a fire.
        - If too much memory is used, this rule TRIPS to prevent a crash.
        """
        memory = psutil.virtual_memory().percent
        logger.warning(
            f"MEMORY WARNING: Usage at {memory:.1f}% "
            f"(limit is {MAX_MEMORY_PERCENT}%). Pausing to free memory..."
        )

        # Force Python to clean up unused memory (like cleaning your room)
        gc.collect()

        # Wait a moment to let the system recover
        time.sleep(2)

        # Check memory again after cleanup
        new_memory = psutil.virtual_memory().percent
        logger.info(f"After cleanup: Memory at {new_memory:.1f}%")

        # If memory is STILL too high, we need to stop processing
        if new_memory > MAX_MEMORY_PERCENT:
            logger.error("Memory still too high! Stopping email processing.")
            self.pending_actions.append({
                "type": "pause_processing",
                "reason": "Memory usage too high",
                "memory_percent": new_memory,
            })

    # -----------------------------------------------------------------
    # RULE 3: SPAM DETECTION - Identifies junk/spam emails
    # -----------------------------------------------------------------
    @Rule(
        EmailFact(
            msg_id=MATCH.msg_id,       # Capture the email's ID into variable 'msg_id'
            subject=MATCH.subject,     # Capture the subject line
            sender=MATCH.sender,       # Capture who sent it
            body=MATCH.body,           # Capture the email body
        ),
        NOT(ProcessingComplete(msg_id=MATCH.msg_id)),
        # NOT(ProcessingComplete(...)) means: "Only run if we haven't already
        # processed this email." This prevents processing the same email twice.
        salience=50,  # Priority of this rule (higher = runs first). 50 = medium priority.
    )
    def detect_spam(self, msg_id, subject, sender, body):
        """
        SPAM DETECTION RULE: Check if an email looks like spam.

        How it works:
        1. Combine the subject and body into one big text.
        2. Check if any SPAM_KEYWORDS appear in that text.
        3. If yes -> mark as SPAM and move to Spam folder.

        Think of it like checking mail for "too good to be true" offers:
        "Win a million dollars!" -> Probably spam!
        """
        # Combine subject and body, convert to lowercase for easy comparison
        # (so "FREE" and "free" both match)
        combined_text = f"{subject} {body}".lower()
        sender_lower = sender.lower()

        # Count how many spam keywords appear in the email
        spam_score = 0
        matched_keywords = []

        for keyword in SPAM_KEYWORDS:
            if keyword.lower() in combined_text or keyword.lower() in sender_lower:
                spam_score += 1  # Each matching keyword adds 1 to the score
                matched_keywords.append(keyword)

        # If we found 2 or more spam keywords, it's probably spam
        if spam_score >= 2:
            logger.info(
                f"SPAM DETECTED: Email '{subject[:50]}' from {sender} "
                f"(matched keywords: {matched_keywords})"
            )

            # Store the classification
            self.classifications[msg_id] = {
                "category": "spam",
                "priority": 5,  # Lowest priority (spam is not important)
                "action": "move_to_folder",
                "folder": "Spam",
                "reason": f"Matched spam keywords: {matched_keywords}",
            }

            # Add an action to move this email to the Spam folder
            self.pending_actions.append({
                "type": "move_email",
                "msg_id": msg_id,
                "folder": "Spam",
                "category": "spam",
            })

            # Update our statistics
            self.stats["spam_detected"] += 1
            self.stats["total_processed"] += 1

            # Declare that we're done processing this email
            self.declare(ProcessingComplete(msg_id=msg_id))

    # -----------------------------------------------------------------
    # RULE 4: IMPORTANT EMAIL DETECTION - Finds emails from VIP senders
    # -----------------------------------------------------------------
    @Rule(
        EmailFact(
            msg_id=MATCH.msg_id,
            sender=MATCH.sender,
            subject=MATCH.subject,
            body=MATCH.body,
        ),
        NOT(ProcessingComplete(msg_id=MATCH.msg_id)),
        salience=80,  # HIGH priority (80) - check VIP senders BEFORE spam
    )
    def detect_important_email(self, msg_id, sender, subject, body):
        """
        IMPORTANT EMAIL RULE: Emails from priority/VIP senders get flagged.

        How it works:
        1. Check if the sender's email is in our PRIORITY_SENDERS list.
        2. Also check for urgent keywords like "urgent", "asap", "deadline".
        3. If either matches -> mark as IMPORTANT with high priority.

        Think of it like recognizing a letter from your best friend or your boss:
        You open those FIRST because they matter most!
        """
        sender_lower = sender.lower()

        # Check 1: Is the sender in our VIP/priority list?
        is_vip_sender = any(
            vip.lower() in sender_lower
            for vip in PRIORITY_SENDERS
        )

        # Check 2: Does the subject/body contain urgent words?
        urgent_keywords = ["urgent", "asap", "deadline", "immediately", "critical",
                           "emergency", "important", "action required", "time sensitive"]
        combined_text = f"{subject} {body}".lower()
        has_urgent_words = any(word in combined_text for word in urgent_keywords)

        # If either condition is true, mark as important
        if is_vip_sender or has_urgent_words:
            # Determine priority level
            if is_vip_sender and has_urgent_words:
                priority = 1  # HIGHEST priority (VIP + urgent)
                reason = "VIP sender AND urgent keywords"
            elif is_vip_sender:
                priority = 2  # High priority (VIP sender)
                reason = f"VIP sender: {sender}"
            else:
                priority = 3  # Medium-high priority (urgent words only)
                reason = f"Urgent keywords found in email"

            logger.info(
                f"IMPORTANT EMAIL: '{subject[:50]}' from {sender} "
                f"(Priority: {priority}, Reason: {reason})"
            )

            # Store the classification
            self.classifications[msg_id] = {
                "category": "important",
                "priority": priority,
                "action": "flag_and_notify",
                "folder": "Important",
                "reason": reason,
            }

            # Add actions: flag the email AND move to Important folder
            self.pending_actions.append({
                "type": "flag_email",
                "msg_id": msg_id,
                "flag": "\\Flagged",  # IMAP flag for "starred/flagged"
                "category": "important",
            })
            self.pending_actions.append({
                "type": "move_email",
                "msg_id": msg_id,
                "folder": "Important",
                "category": "important",
            })

            # Update statistics
            self.stats["important_flagged"] += 1
            self.stats["total_processed"] += 1

            # Mark this email as processed
            self.declare(ProcessingComplete(msg_id=msg_id))

    # -----------------------------------------------------------------
    # RULE 5: NEWSLETTER DETECTION - Identifies subscription emails
    # -----------------------------------------------------------------
    @Rule(
        EmailFact(
            msg_id=MATCH.msg_id,
            subject=MATCH.subject,
            sender=MATCH.sender,
            body=MATCH.body,
        ),
        NOT(ProcessingComplete(msg_id=MATCH.msg_id)),
        salience=40,  # Lower priority than spam detection
    )
    def detect_newsletter(self, msg_id, subject, sender, body):
        """
        NEWSLETTER RULE: Identifies subscription/newsletter emails.

        How it works:
        1. Check for newsletter-related keywords (unsubscribe, weekly digest, etc.)
        2. Check if sender contains typical newsletter patterns (noreply, news, etc.)
        3. If matches -> move to Newsletter folder for later reading.

        Think of it like sorting magazine subscriptions from regular mail.
        """
        combined_text = f"{subject} {body}".lower()
        sender_lower = sender.lower()

        # Newsletter signs in the email content
        newsletter_score = 0
        for keyword in NEWSLETTER_KEYWORDS:
            if keyword.lower() in combined_text:
                newsletter_score += 1

        # Newsletter signs in the sender address
        newsletter_sender_patterns = ["noreply", "newsletter", "news@", "digest",
                                       "updates@", "notifications@", "no-reply",
                                       "mailer", "marketing"]
        for pattern in newsletter_sender_patterns:
            if pattern in sender_lower:
                newsletter_score += 2  # Sender patterns are a stronger signal

        # If score is 2 or more, it's likely a newsletter
        if newsletter_score >= 2:
            logger.info(
                f"NEWSLETTER: '{subject[:50]}' from {sender}"
            )

            self.classifications[msg_id] = {
                "category": "newsletter",
                "priority": 4,  # Low priority (read when you have time)
                "action": "move_to_folder",
                "folder": "Newsletters",
                "reason": "Matched newsletter patterns",
            }

            self.pending_actions.append({
                "type": "move_email",
                "msg_id": msg_id,
                "folder": "Newsletters",
                "category": "newsletter",
            })

            self.stats["newsletters_found"] += 1
            self.stats["total_processed"] += 1
            self.declare(ProcessingComplete(msg_id=msg_id))

    # -----------------------------------------------------------------
    # RULE 6: AUTO-REPLY - Sends automatic responses to important emails
    # -----------------------------------------------------------------
    @Rule(
        EmailFact(
            msg_id=MATCH.msg_id,
            sender=MATCH.sender,
            subject=MATCH.subject,
        ),
        ProcessingComplete(msg_id=MATCH.msg_id),
        # This rule only fires AFTER the email has been classified
        # (because it needs ProcessingComplete to exist)
        salience=20,  # Lower priority - runs after classification
    )
    def auto_reply_rule(self, msg_id, sender, subject):
        """
        AUTO-REPLY RULE: Sends automatic responses to important emails.

        How it works:
        1. Check if auto-reply is enabled in settings.
        2. Check if this email was classified as 'important'.
        3. If yes -> queue an auto-reply to let the sender know we got their email.

        Think of it like an "Out of Office" message, but smarter:
        It only replies to important emails, not spam or newsletters!
        """
        # Only proceed if auto-reply is turned ON in settings
        if not AUTO_REPLY_ENABLED:
            return

        # Only auto-reply to important emails
        classification = self.classifications.get(msg_id)
        if classification and classification["category"] == "important":
            # Don't auto-reply to noreply addresses (they can't receive mail)
            if "noreply" in sender.lower() or "no-reply" in sender.lower():
                return

            logger.info(
                f"AUTO-REPLY: Queuing reply to {sender} for '{subject[:50]}'"
            )

            self.pending_actions.append({
                "type": "auto_reply",
                "msg_id": msg_id,
                "to": sender,
                "subject": f"Re: {subject}",
                "body": AUTO_REPLY_MESSAGE,
            })

            self.stats["auto_replies_sent"] += 1

    # -----------------------------------------------------------------
    # RULE 7: DEFAULT CLASSIFICATION - For emails that don't match any rule
    # -----------------------------------------------------------------
    @Rule(
        EmailFact(
            msg_id=MATCH.msg_id,
            subject=MATCH.subject,
            sender=MATCH.sender,
        ),
        NOT(ProcessingComplete(msg_id=MATCH.msg_id)),
        salience=10,  # LOWEST priority - only runs if no other rule matched
    )
    def classify_as_general(self, msg_id, subject, sender):
        """
        DEFAULT RULE: If no other rule matched, classify as 'general'.

        Think of it like the "Other" pile when sorting mail:
        If it's not spam, not important, and not a newsletter, it goes here.
        """
        logger.info(
            f"GENERAL: '{subject[:50]}' from {sender} -> General/Inbox"
        )

        self.classifications[msg_id] = {
            "category": "general",
            "priority": 3,  # Medium priority
            "action": "none",
            "folder": "INBOX",
            "reason": "No specific classification matched",
        }

        self.stats["total_processed"] += 1
        self.declare(ProcessingComplete(msg_id=msg_id))


# =============================================================================
# STEP 5: EMAIL CONNECTION MANAGER - Handles connecting to email servers
# =============================================================================

class EmailConnectionManager:
    """
    Manages connections to the email server (IMAP for reading, SMTP for sending).

    Think of it like a mailbox key:
    - You use it to OPEN the mailbox (connect).
    - You READ your mail (fetch emails).
    - You SEND mail (through the outgoing slot).
    - You CLOSE/LOCK the mailbox when done (disconnect).
    """

    def __init__(self):
        """Initialize with no active connections."""
        self.imap_connection = None  # Connection for READING emails
        self.smtp_connection = None  # Connection for SENDING emails

    def connect_imap(self):
        """
        Connect to the IMAP server to READ emails.

        IMAP = Internet Message Access Protocol
        It's the standard way computers READ emails from a server.

        Returns:
            True if connection was successful, False otherwise.
        """
        try:
            logger.info(f"Connecting to IMAP server: {IMAP_SERVER}:{IMAP_PORT}...")

            # Create a secure (SSL) connection to the email server
            # SSL = Secure Sockets Layer (encrypts data so nobody can spy on it)
            self.imap_connection = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)

            # Log in with our email address and password
            self.imap_connection.login(EMAIL_ADDRESS, EMAIL_PASSWORD)

            logger.info("IMAP connection successful!")
            return True

        except imaplib.IMAP4.error as e:
            # This error means wrong username/password or server rejected us
            logger.error(f"IMAP login failed: {e}")
            return False
        except Exception as e:
            # Any other error (network down, server unavailable, etc.)
            logger.error(f"IMAP connection error: {e}")
            return False

    def connect_smtp(self):
        """
        Connect to the SMTP server to SEND emails.

        SMTP = Simple Mail Transfer Protocol
        It's the standard way computers SEND emails through a server.

        Returns:
            True if connection was successful, False otherwise.
        """
        try:
            logger.info(f"Connecting to SMTP server: {SMTP_SERVER}:{SMTP_PORT}...")

            # Create connection to the SMTP server
            self.smtp_connection = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)

            # EHLO = "Hello" message to introduce ourselves to the server
            self.smtp_connection.ehlo()

            # Start TLS encryption (makes the connection secure)
            # TLS = Transport Layer Security (upgraded version of SSL)
            self.smtp_connection.starttls()

            # Say hello again after starting encryption
            self.smtp_connection.ehlo()

            # Log in with our credentials
            self.smtp_connection.login(EMAIL_ADDRESS, EMAIL_PASSWORD)

            logger.info("SMTP connection successful!")
            return True

        except Exception as e:
            logger.error(f"SMTP connection error: {e}")
            return False

    def disconnect(self):
        """
        Safely close all connections to the email server.

        Always disconnect when done - it's like hanging up the phone!
        Leaving connections open wastes server resources.
        """
        # Close IMAP connection
        if self.imap_connection:
            try:
                self.imap_connection.close()   # Close the currently selected mailbox
                self.imap_connection.logout()   # Log out from the server
                logger.info("IMAP connection closed.")
            except Exception:
                pass  # If it fails, that's okay - we're shutting down anyway
            self.imap_connection = None

        # Close SMTP connection
        if self.smtp_connection:
            try:
                self.smtp_connection.quit()  # Send QUIT command and close
                logger.info("SMTP connection closed.")
            except Exception:
                pass
            self.smtp_connection = None

    def fetch_unread_emails(self, max_count=None):
        """
        Fetch unread emails from the inbox.

        This is like going to the mailbox and picking up only the NEW letters
        (the ones you haven't read yet).

        Args:
            max_count: Maximum number of emails to fetch.
                       If None, uses BATCH_SIZE from config.

        Returns:
            A list of dictionaries, each containing one email's information.
            Returns empty list if something goes wrong.
        """
        if max_count is None:
            max_count = BATCH_SIZE  # Use the default batch size from config

        if not self.imap_connection:
            logger.error("Not connected to IMAP server!")
            return []

        try:
            # Select the INBOX folder (where new emails arrive)
            self.imap_connection.select("INBOX")

            # Search for all UNSEEN (unread) emails
            # The server returns a list of email IDs
            status, message_ids = self.imap_connection.search(None, "UNSEEN")

            if status != "OK":
                logger.error("Failed to search for emails.")
                return []

            # message_ids is a list with one element: a space-separated string of IDs
            # Example: [b'1 2 3 4 5'] -> we split it into ['1', '2', '3', '4', '5']
            email_ids = message_ids[0].split()

            if not email_ids:
                logger.info("No unread emails found.")
                return []

            # Only take up to max_count emails (to save memory)
            # We take the LATEST emails (from the end of the list)
            email_ids = email_ids[-max_count:]

            logger.info(f"Found {len(email_ids)} unread email(s) to process.")

            # List to store all fetched emails
            fetched_emails = []

            # Process each email one by one
            for eid in email_ids:
                try:
                    # Fetch the email's full content
                    # RFC822 means "get the complete email in standard format"
                    status, msg_data = self.imap_connection.fetch(eid, "(RFC822)")

                    if status != "OK":
                        continue  # Skip this email and try the next one

                    # Parse the raw email data into a readable format
                    raw_email = msg_data[0][1]  # The actual email content (bytes)
                    msg = email.message_from_bytes(raw_email)  # Parse it

                    # Extract the subject line
                    subject = self._decode_header(msg["Subject"])

                    # Extract the sender
                    sender = self._decode_header(msg["From"])

                    # Extract the date
                    date_str = msg["Date"] or "Unknown"

                    # Extract the body text
                    body = self._get_email_body(msg)

                    # Check if there are attachments
                    has_attachments = self._has_attachments(msg)

                    # Calculate approximate size
                    size = len(raw_email)

                    # Add this email's info to our list
                    fetched_emails.append({
                        "msg_id": eid.decode() if isinstance(eid, bytes) else str(eid),
                        "sender": sender,
                        "subject": subject,
                        "body": body[:2000],  # Limit body to 2000 chars to save memory
                        "date_str": date_str,
                        "has_attach": has_attachments,
                        "is_read": False,
                        "size": size,
                    })

                except Exception as e:
                    logger.error(f"Error fetching email {eid}: {e}")
                    continue  # Skip problematic emails

            return fetched_emails

        except Exception as e:
            logger.error(f"Error fetching emails: {e}")
            return []

    def move_email(self, msg_id, folder):
        """
        Move an email to a specific folder.

        This is like taking a letter from your inbox and putting it
        in a labeled folder in your filing cabinet.

        Args:
            msg_id: The ID of the email to move.
            folder: The name of the destination folder.
        """
        if not self.imap_connection:
            return False

        try:
            # Make sure the target folder exists; create it if it doesn't
            self.imap_connection.select("INBOX")

            # Try to create the folder (if it already exists, that's fine)
            self.imap_connection.create(folder)

            # Copy the email to the new folder
            result = self.imap_connection.copy(msg_id.encode(), folder)

            if result[0] == "OK":
                # Mark the original email for deletion (since we copied it)
                self.imap_connection.store(msg_id.encode(), "+FLAGS", "\\Deleted")
                # Actually delete the marked emails
                self.imap_connection.expunge()
                logger.info(f"Moved email {msg_id} to folder '{folder}'")
                return True
            else:
                logger.error(f"Failed to copy email {msg_id} to '{folder}'")
                return False

        except Exception as e:
            logger.error(f"Error moving email {msg_id}: {e}")
            return False

    def flag_email(self, msg_id, flag="\\Flagged"):
        """
        Add a flag/star to an email.

        This is like putting a sticky note on a letter that says "IMPORTANT!"

        Args:
            msg_id: The ID of the email to flag.
            flag: The IMAP flag to add (default: \\Flagged = starred).
        """
        if not self.imap_connection:
            return False

        try:
            self.imap_connection.select("INBOX")
            self.imap_connection.store(msg_id.encode(), "+FLAGS", flag)
            logger.info(f"Flagged email {msg_id} with '{flag}'")
            return True
        except Exception as e:
            logger.error(f"Error flagging email {msg_id}: {e}")
            return False

    def send_email(self, to_address, subject, body):
        """
        Send an email.

        This is like writing a letter, putting it in an envelope,
        and dropping it in the outgoing mailbox.

        Args:
            to_address: The recipient's email address.
            subject: The email's subject line.
            body: The email's content/message.
        """
        if not self.smtp_connection:
            # Try to reconnect if not connected
            if not self.connect_smtp():
                logger.error("Cannot send email - SMTP not connected.")
                return False

        try:
            # Create the email message
            msg = MIMEMultipart()         # Create a new email container
            msg["From"] = EMAIL_ADDRESS    # Set the "From" field
            msg["To"] = to_address         # Set the "To" field
            msg["Subject"] = subject       # Set the subject line

            # Attach the body text to the email
            msg.attach(MIMEText(body, "plain"))  # "plain" = plain text (not HTML)

            # Send the email!
            self.smtp_connection.sendmail(EMAIL_ADDRESS, to_address, msg.as_string())

            logger.info(f"Email sent to {to_address}: '{subject[:50]}'")
            return True

        except Exception as e:
            logger.error(f"Error sending email to {to_address}: {e}")
            # Try to reconnect for next time
            self.smtp_connection = None
            return False

    # --- Helper Methods (Private) ---

    def _decode_header(self, header_value):
        """
        Decode an email header value (like Subject or From).

        Email headers can be encoded in different formats (UTF-8, Base64, etc.)
        This method converts them all to readable text.

        Args:
            header_value: The raw header string.

        Returns:
            A clean, readable string.
        """
        if header_value is None:
            return "Unknown"

        try:
            # decode_header returns a list of (decoded_bytes, charset) pairs
            decoded_parts = decode_header(header_value)
            result = ""
            for part, charset in decoded_parts:
                if isinstance(part, bytes):
                    # Decode bytes to string using the specified charset
                    result += part.decode(charset or "utf-8", errors="replace")
                else:
                    result += part
            return result
        except Exception:
            return str(header_value)  # If decoding fails, return as-is

    def _get_email_body(self, msg):
        """
        Extract the text body from an email message.

        Emails can have multiple parts (text, HTML, attachments).
        This method finds and returns just the plain text part.

        Args:
            msg: An email.message.Message object.

        Returns:
            The email's body text as a string.
        """
        body = ""
        try:
            if msg.is_multipart():
                # Email has multiple parts - walk through each one
                for part in msg.walk():
                    content_type = part.get_content_type()
                    # We want "text/plain" (not HTML or attachments)
                    if content_type == "text/plain":
                        payload = part.get_payload(decode=True)
                        if payload:
                            body = payload.decode("utf-8", errors="replace")
                            break  # Found plain text, stop looking
            else:
                # Email has only one part
                payload = msg.get_payload(decode=True)
                if payload:
                    body = payload.decode("utf-8", errors="replace")
        except Exception:
            body = ""

        return body

    def _has_attachments(self, msg):
        """
        Check if an email has file attachments.

        Args:
            msg: An email.message.Message object.

        Returns:
            True if there are attachments, False otherwise.
        """
        if msg.is_multipart():
            for part in msg.walk():
                # "attachment" in Content-Disposition means it's a file
                if part.get_content_disposition() == "attachment":
                    return True
        return False


# =============================================================================
# STEP 6: THE AGENT CONTROLLER - Orchestrates everything
# =============================================================================

class AgentController:
    """
    The AgentController is like a MANAGER that coordinates everything.

    It tells the EmailDesktopAgent (brain) what to do and when:
    1. Check for new emails.
    2. Feed email facts to the expert system.
    3. Execute the actions the expert system decided on.
    4. Monitor system health.
    5. Save statistics and data.

    Think of it as the conductor of an orchestra:
    - The musicians (rules) know how to play.
    - The conductor tells them WHEN to play and keeps everyone in sync.
    """

    def __init__(self):
        """Initialize the controller with all components."""
        # Create the expert system agent (the brain)
        self.agent = EmailDesktopAgent()

        # Create the email connection manager (the mailbox)
        self.email_manager = EmailConnectionManager()

        # Flag to control whether the agent is running
        self.running = False

        # Track when we last checked for emails
        self.last_check_time = None

        # Count total processing cycles
        self.cycle_count = 0

    def start(self):
        """
        Start the Email Desktop Agent.

        This is the MAIN function that kicks everything off.
        It connects to email, starts the expert system, and begins processing.
        """
        logger.info("=" * 60)
        logger.info("  EMAIL DESKTOP AGENT - Starting Up")
        logger.info("=" * 60)

        # Step 1: Check system resources before starting
        if not self._check_system_resources():
            logger.error("System resources too low to start. Exiting.")
            return

        # Step 2: Connect to the email server
        logger.info("Connecting to email server...")
        if not self.email_manager.connect_imap():
            logger.error("Failed to connect to email server. Please check your config.")
            return

        # Step 3: Set the running flag to True
        self.running = True

        # Step 4: Set up graceful shutdown (Ctrl+C handler)
        signal.signal(signal.SIGINT, self._handle_shutdown)
        # On Windows, also handle SIGTERM if available
        if hasattr(signal, 'SIGTERM'):
            signal.signal(signal.SIGTERM, self._handle_shutdown)

        logger.info("Agent is now running! Press Ctrl+C to stop.")
        logger.info(f"Checking for emails every {CHECK_INTERVAL} seconds.")
        logger.info(f"Processing {BATCH_SIZE} emails per batch.")
        logger.info(f"Memory limit: {MAX_MEMORY_PERCENT}%")
        logger.info("-" * 60)

        # Step 5: Main loop - keeps running until we stop it
        try:
            while self.running:
                self._run_cycle()  # Process one batch of emails
                self._wait_for_next_cycle()  # Wait before checking again
        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received.")
        finally:
            self.stop()  # Always clean up when we're done

    def stop(self):
        """
        Stop the agent and clean up all resources.

        This is like closing up shop at the end of the day:
        - Save your work.
        - Turn off the machines.
        - Lock the door.
        """
        logger.info("Shutting down Email Desktop Agent...")
        self.running = False

        # Save statistics and data
        self._save_data()

        # Disconnect from email server
        self.email_manager.disconnect()

        # Print final statistics
        self._print_stats()

        logger.info("Agent has been shut down safely. Goodbye!")

    def _run_cycle(self):
        """
        Run ONE processing cycle (check emails, classify, act).

        This is like one round of sorting mail:
        1. Pick up new mail from the mailbox.
        2. Sort each piece using our rules.
        3. Put them in the right folders.
        4. Check that we're not overloading the computer.
        """
        self.cycle_count += 1
        logger.info(f"--- Cycle #{self.cycle_count} ---")

        # Check 1: Are system resources OK?
        if not self._check_system_resources():
            logger.warning("System resources low. Skipping this cycle.")
            gc.collect()  # Try to free up memory
            return

        # Check 2: Fetch new unread emails
        emails = self.email_manager.fetch_unread_emails()

        if not emails:
            logger.info("No new emails to process.")
            return

        logger.info(f"Processing {len(emails)} new email(s)...")

        # Check 3: Feed each email to the expert system
        # First, RESET the expert system (clear old facts)
        self.agent.reset()

        # Declare facts for each email
        for email_data in emails:
            # Create an EmailFact and tell the agent about it
            self.agent.declare(EmailFact(
                msg_id=email_data["msg_id"],
                sender=email_data["sender"],
                subject=email_data["subject"],
                body=email_data["body"],
                date_str=email_data["date_str"],
                has_attach=email_data["has_attach"],
                is_read=email_data["is_read"],
                size=email_data["size"],
            ))

        # Also declare current system status
        memory = psutil.virtual_memory().percent
        cpu = psutil.cpu_percent(interval=0.1)
        self.agent.declare(SystemStatus(memory_percent=memory, cpu_percent=cpu))

        # Check 4: RUN the expert system (let it apply rules and make decisions)
        self.agent.run()

        # Check 5: Execute the actions the agent decided on
        self._execute_actions()

        # Check 6: Clean up to free memory
        gc.collect()

        # Record when we finished this cycle
        self.last_check_time = datetime.now()

    def _execute_actions(self):
        """
        Execute all the actions that the expert system decided on.

        The expert system only DECIDES what to do (classification).
        This method actually DOES it (moves emails, sends replies, etc.).

        Think of it like a doctor:
        - The expert system is the doctor who DIAGNOSES the problem.
        - This method is the nurse who CARRIES OUT the treatment.
        """
        actions = self.agent.pending_actions.copy()  # Copy the list
        self.agent.pending_actions.clear()  # Clear the original

        for action in actions:
            try:
                action_type = action["type"]

                if action_type == "move_email":
                    # Move email to specified folder
                    self.email_manager.move_email(
                        action["msg_id"],
                        action["folder"]
                    )

                elif action_type == "flag_email":
                    # Add a flag/star to the email
                    self.email_manager.flag_email(
                        action["msg_id"],
                        action.get("flag", "\\Flagged")
                    )

                elif action_type == "auto_reply":
                    # Send an automatic reply
                    # Connect to SMTP if not already connected
                    if not self.email_manager.smtp_connection:
                        self.email_manager.connect_smtp()

                    self.email_manager.send_email(
                        action["to"],
                        action["subject"],
                        action["body"]
                    )

                elif action_type == "pause_processing":
                    # System resources are too low - pause
                    logger.warning(f"Pausing: {action['reason']}")
                    time.sleep(10)  # Wait 10 seconds

                logger.info(
                    f"Action completed: {action_type} "
                    f"for email {action.get('msg_id', 'N/A')}"
                )

            except Exception as e:
                logger.error(f"Error executing action {action}: {e}")
                self.agent.stats["errors"] += 1

    def _check_system_resources(self):
        """
        Check if the computer has enough resources to continue.

        Returns:
            True if resources are OK, False if we should stop/pause.
        """
        memory = psutil.virtual_memory()
        cpu = psutil.cpu_percent(interval=0.1)

        # Log current resource usage
        logger.info(
            f"Resources: Memory {memory.percent:.1f}% "
            f"({memory.available / (1024**3):.1f} GB free), CPU {cpu:.1f}%"
        )

        # Check if memory usage is too high
        if memory.percent > MAX_MEMORY_PERCENT:
            logger.warning(
                f"Memory usage ({memory.percent:.1f}%) exceeds "
                f"limit ({MAX_MEMORY_PERCENT}%)!"
            )
            return False

        return True

    def _wait_for_next_cycle(self):
        """
        Wait for the specified interval before checking emails again.

        Uses small sleep intervals so we can respond quickly to Ctrl+C.
        """
        elapsed = 0
        while elapsed < CHECK_INTERVAL and self.running:
            time.sleep(1)  # Sleep 1 second at a time
            elapsed += 1

    def _handle_shutdown(self, signum, frame):
        """
        Handle shutdown signals (Ctrl+C) gracefully.

        Instead of crashing, we set running=False so the main loop
        finishes its current cycle and then cleans up properly.
        """
        logger.info("Shutdown signal received. Finishing current cycle...")
        self.running = False

    def _save_data(self):
        """
        Save the agent's data and statistics to a JSON file.

        This is like saving your game progress:
        - Next time you start, you can see what happened before.
        """
        try:
            data = {
                "last_run": datetime.now().isoformat(),
                "total_cycles": self.cycle_count,
                "statistics": self.agent.stats,
                "classifications": {
                    str(k): v for k, v in self.agent.classifications.items()
                },
            }

            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            logger.info(f"Data saved to {DATA_FILE}")

        except Exception as e:
            logger.error(f"Error saving data: {e}")

    def _print_stats(self):
        """
        Print a summary of what the agent did during this session.

        Like a report card showing how much work was done.
        """
        stats = self.agent.stats
        logger.info("=" * 60)
        logger.info("  SESSION SUMMARY")
        logger.info("=" * 60)
        logger.info(f"  Total cycles run     : {self.cycle_count}")
        logger.info(f"  Emails processed     : {stats['total_processed']}")
        logger.info(f"  Spam detected        : {stats['spam_detected']}")
        logger.info(f"  Important emails     : {stats['important_flagged']}")
        logger.info(f"  Newsletters found    : {stats['newsletters_found']}")
        logger.info(f"  Auto-replies sent    : {stats['auto_replies_sent']}")
        logger.info(f"  Errors encountered   : {stats['errors']}")
        logger.info("=" * 60)


# =============================================================================
# STEP 7: MAIN ENTRY POINT - Where the program starts running
# =============================================================================

def main():
    """
    The main function - this is where everything begins!

    When you run this file with: python email_desktop_agent.py
    Python starts HERE and sets everything in motion.
    """
    # Print a nice welcome banner
    print("""
    ============================================================
         EMAIL DESKTOP AGENT (Experta Expert System)
    ============================================================
         An intelligent email automation agent that:
         - Classifies emails (spam, important, newsletter)
         - Auto-organizes into folders
         - Sends smart auto-replies
         - Monitors system resources for safety
    ============================================================
    """)

    # Check if required libraries are installed
    try:
        import experta
        import psutil
    except ImportError as e:
        print(f"\nERROR: Missing required library: {e}")
        print("Please install required libraries:")
        print("  pip install experta psutil")
        print("\nIf 'experta' fails, try: pip install git+https://github.com/nilp0inter/experta.git")
        sys.exit(1)

    # Check if config file exists and has been set up
    if EMAIL_ADDRESS == "your_email@gmail.com":
        print("\nERROR: Please update config.py with your actual email settings!")
        print("Open config.py and fill in your email address, password, etc.")
        sys.exit(1)

    # Create and start the agent controller
    controller = AgentController()

    try:
        controller.start()  # This runs the main loop (blocks until Ctrl+C)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        logger.error(traceback.format_exc())
        controller.stop()
        sys.exit(1)


# This is a Python convention: only run main() if this file is run directly
# (not when it's imported by another file)
if __name__ == "__main__":
    main()
