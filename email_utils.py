"""
=============================================================================
EMAIL UTILITIES (email_utils.py) - Helper tools for the Email Desktop Agent
=============================================================================

This file contains utility/helper functions that support the main agent.
Think of it like a toolbox: the main agent does the thinking, but these
tools help with small tasks like validating emails, formatting text, etc.

=============================================================================
"""

# 're' is for Regular Expressions - pattern matching in text
import re

# 'datetime' for working with dates and times
from datetime import datetime

# 'psutil' for checking system resources (memory, CPU)
import psutil

# 'logging' for writing messages to the log file
import logging

# Get the logger that was set up in the main file
logger = logging.getLogger("EmailDesktopAgent")


def is_valid_email(email_address):
    """
    Check if an email address looks valid (has the right format).

    A valid email looks like: name@domain.extension
    Examples of VALID:   john@gmail.com, alice@university.edu
    Examples of INVALID: john@, @gmail.com, john gmail.com

    Args:
        email_address: The string to check (e.g., "test@gmail.com")

    Returns:
        True if it looks like a valid email, False otherwise.

    How the pattern works:
        [^@]+  = one or more characters that are NOT '@' (the name part)
        @      = the '@' symbol (must appear exactly once)
        [^@]+  = one or more non-'@' characters (the domain part)
        \\.    = a literal dot '.'
        [^@]+  = one or more non-'@' characters (the extension like 'com')
    """
    # This is a "regular expression" pattern - it describes what a valid email looks like
    pattern = r"[^@]+@[^@]+\.[^@]+"

    # re.match checks if the email_address matches the pattern
    # If it matches, it returns a Match object (truthy). If not, returns None (falsy).
    return bool(re.match(pattern, email_address))


def extract_email_from_header(header_string):
    """
    Extract just the email address from a full "From" header.

    Email "From" headers can look like:
        "John Doe <john@gmail.com>"  -> we want: john@gmail.com
        "john@gmail.com"             -> we want: john@gmail.com
        "<john@gmail.com>"           -> we want: john@gmail.com

    Args:
        header_string: The full header value (e.g., "John <john@gmail.com>")

    Returns:
        Just the email address part (e.g., "john@gmail.com")
    """
    if not header_string:
        return ""

    # Try to find an email inside angle brackets < >
    # The pattern <([^>]+)> means: find < then capture everything until >
    match = re.search(r"<([^>]+)>", header_string)

    if match:
        # Found email inside brackets - return just that part
        return match.group(1).strip()  # .strip() removes extra spaces

    # No brackets found - the whole string might be the email
    return header_string.strip()


def truncate_text(text, max_length=200):
    """
    Shorten a piece of text to a maximum length.

    If the text is longer than max_length, cut it and add "..." at the end.
    This is useful for logging long email subjects or bodies.

    Args:
        text: The text to potentially shorten.
        max_length: The maximum number of characters allowed (default: 200).

    Returns:
        The text, shortened with "..." if it was too long.

    Example:
        truncate_text("Hello World", 5) -> "Hello..."
        truncate_text("Hi", 5)          -> "Hi"
    """
    if not text:
        return ""

    if len(text) <= max_length:
        return text  # Short enough - return as-is

    # Too long - cut it and add "..."
    return text[:max_length] + "..."


def format_file_size(size_bytes):
    """
    Convert a file size from bytes to a human-readable format.

    Computers store sizes in bytes, but humans prefer KB, MB, GB.
    This converts: 1536 bytes -> "1.50 KB"

    Args:
        size_bytes: The size in bytes (e.g., 1048576)

    Returns:
        A readable string (e.g., "1.00 MB")
    """
    # Define the size units in order (each is 1024x the previous)
    units = ["B", "KB", "MB", "GB"]

    size = float(size_bytes)

    # Keep dividing by 1024 until the number is small enough for the unit
    for unit in units:
        if size < 1024.0:
            return f"{size:.2f} {unit}"  # Format with 2 decimal places
        size /= 1024.0  # Divide by 1024 to go to the next unit

    # If we get here, it's really big (TB range)
    return f"{size:.2f} TB"


def get_system_status():
    """
    Get a snapshot of the current system resource usage.

    This checks:
    - How much RAM (memory) is being used.
    - How much CPU is being used.
    - How much disk space is available.

    Returns:
        A dictionary with system information.

    Example return:
        {
            "memory_percent": 45.2,
            "memory_available_gb": 8.5,
            "cpu_percent": 12.3,
            "disk_percent": 60.1
        }
    """
    # Get memory information
    memory = psutil.virtual_memory()

    # Get CPU usage (interval=0.5 means measure over 0.5 seconds)
    cpu = psutil.cpu_percent(interval=0.5)

    # Get disk usage for the current drive
    disk = psutil.disk_usage("/")

    return {
        "memory_percent": memory.percent,                        # RAM usage %
        "memory_available_gb": memory.available / (1024 ** 3),   # Free RAM in GB
        "memory_total_gb": memory.total / (1024 ** 3),           # Total RAM in GB
        "cpu_percent": cpu,                                       # CPU usage %
        "disk_percent": disk.percent,                             # Disk usage %
        "disk_free_gb": disk.free / (1024 ** 3),                 # Free disk in GB
    }


def sanitize_folder_name(name):
    """
    Make a folder name safe for use on the email server.

    Some characters are not allowed in folder names. This function
    removes or replaces them.

    Args:
        name: The desired folder name (e.g., "My/Folder")

    Returns:
        A safe folder name (e.g., "My_Folder")
    """
    # Replace characters that are NOT letters, numbers, spaces, hyphens, or underscores
    safe_name = re.sub(r"[^\w\s\-]", "_", name)

    # Remove leading/trailing spaces
    safe_name = safe_name.strip()

    # If the name is empty after cleaning, use a default
    if not safe_name:
        safe_name = "General"

    return safe_name


def parse_email_date(date_string):
    """
    Convert an email date string to a Python datetime object.

    Email dates can come in many formats. This function tries several
    common formats until one works.

    Args:
        date_string: The date from the email header
                     (e.g., "Fri, 06 Mar 2026 10:30:00 +0000")

    Returns:
        A datetime object, or None if parsing failed.
    """
    if not date_string:
        return None

    # List of common email date formats to try
    date_formats = [
        "%a, %d %b %Y %H:%M:%S %z",    # "Fri, 06 Mar 2026 10:30:00 +0000"
        "%d %b %Y %H:%M:%S %z",          # "06 Mar 2026 10:30:00 +0000"
        "%a, %d %b %Y %H:%M:%S",         # "Fri, 06 Mar 2026 10:30:00"
        "%Y-%m-%dT%H:%M:%S",             # "2026-03-06T10:30:00" (ISO format)
        "%Y-%m-%d %H:%M:%S",             # "2026-03-06 10:30:00"
    ]

    # Clean up the date string (remove extra spaces, parenthetical timezone names)
    clean_date = re.sub(r"\(.*?\)", "", date_string).strip()

    for fmt in date_formats:
        try:
            return datetime.strptime(clean_date, fmt)
        except ValueError:
            continue  # This format didn't work, try the next one

    # None of the formats worked
    logger.warning(f"Could not parse date: {date_string}")
    return None


def create_email_summary(email_data, classification):
    """
    Create a human-readable summary of an email and its classification.

    This is useful for displaying or logging what happened to an email.

    Args:
        email_data: Dictionary with email info (sender, subject, etc.)
        classification: Dictionary with classification info (category, priority, etc.)

    Returns:
        A formatted string summary.
    """
    summary = (
        f"Email Summary:\n"
        f"  From    : {email_data.get('sender', 'Unknown')}\n"
        f"  Subject : {truncate_text(email_data.get('subject', 'No Subject'), 60)}\n"
        f"  Date    : {email_data.get('date_str', 'Unknown')}\n"
        f"  Size    : {format_file_size(email_data.get('size', 0))}\n"
        f"  Attach. : {'Yes' if email_data.get('has_attach') else 'No'}\n"
        f"  ---\n"
        f"  Category: {classification.get('category', 'Unknown')}\n"
        f"  Priority: {classification.get('priority', 'N/A')}/5\n"
        f"  Action  : {classification.get('action', 'None')}\n"
        f"  Folder  : {classification.get('folder', 'INBOX')}\n"
        f"  Reason  : {classification.get('reason', 'N/A')}\n"
    )
    return summary
