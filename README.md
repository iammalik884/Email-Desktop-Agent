<div align="center">

<img src="assets/banner.svg" alt="Email Desktop Agent Banner" width="100%"/>

<br/>

# 📧 Email Desktop Agent

### AI-Powered Email Automation using Expert Systems

[![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Experta](https://img.shields.io/badge/Experta-Expert_System-764ba2?style=for-the-badge&logo=probot&logoColor=white)](https://github.com/nilp0inter/experta)
[![Tkinter](https://img.shields.io/badge/Tkinter-GUI-2980b9?style=for-the-badge&logo=qt&logoColor=white)](https://docs.python.org/3/library/tkinter.html)
[![License](https://img.shields.io/badge/License-MIT-27ae60?style=for-the-badge)](LICENSE)

**An intelligent Desktop Agent that automatically classifies, organizes, and manages your emails using a rule-based Expert System (Agentic AI).**

[📖 Full Documentation (HTML)](project_documentation.html) · [🚀 Quick Start](#-quick-start) · [🧠 How It Works](#-how-the-agent-works)

</div>

---

## 🎯 What is This Project?

Imagine you have a **super smart mail sorter** sitting at your desk. Every time a new email arrives, this sorter:

1. **📬 Reads** the email (who sent it, what's the subject, what does it say).
2. **🧠 Thinks** about it using a set of rules you gave it (like "emails from my boss are important").
3. **⚡ Acts** on it (moves spam to the Spam folder, flags important stuff, sends auto-replies).
4. **💻 Watches** your computer to make sure it doesn't use too much memory or slow things down.

That's exactly what this **Email Desktop Agent** does! It uses an **Expert System** (a type of Agentic AI) to do the thinking.

---

## ✨ Key Features

| Feature | Description |
|---------|-------------|
| 🏷️ **Smart Classification** | Automatically labels emails as Spam, Important, Newsletter, or General |
| 📁 **Auto-Organize** | Moves emails to the correct folders (Spam, Important, Newsletters) |
| ⭐ **VIP Detection** | Flags emails from priority senders with stars |
| ✉️ **Auto-Reply** | Sends "I received your email" replies to important senders |
| 💻 **System Safety** | Monitors RAM & CPU — pauses if computer is overloaded |
| 🖥️ **GUI Dashboard** | Beautiful visual window with 4 tabs: Dashboard, Emails, Log, Settings |
| 📊 **Live Statistics** | Tracks total processed, spam detected, important flagged, errors |
| 💾 **Data Persistence** | Saves results & statistics to JSON file |
| 📝 **Full Logging** | Keeps a complete diary of all agent actions |

---

## 🧠 How The Agent Works

### Expert System (The Brain)

An **Expert System** is one of the oldest and most reliable types of AI. Think of it like this:

> **A doctor's checklist:**
> - IF the patient has a fever AND a cough THEN they might have the flu.
> - IF the patient has a rash AND itching THEN they might have an allergy.

Our Email Agent works the same way:
> - IF the email contains "win a prize" AND "click here" THEN it's **spam**.
> - IF the email is from "boss@company.com" THEN it's **important**.
> - IF the email contains "unsubscribe" THEN it's a **newsletter**.

The library we use for this is called **Experta** (a Python expert system framework).

### Processing Flow

```
📬 Fetch unread emails → 📝 Create Facts → 🧠 Run Rules → 🏷️ Classify → ⚡ Act → 💾 Save → ⏳ Wait → 🔁 Repeat
```

### Experta Framework — 3 Building Blocks

### 1. Facts (What the Agent Knows)
A **Fact** is a piece of information. Like a card with details on it.

```
EmailFact:
  sender = "boss@company.com"
  subject = "Meeting Tomorrow"
  body = "Please attend the meeting at 3 PM."
```

### 2. Rules (How the Agent Thinks)
A **Rule** is an IF-THEN statement that tells the agent what to do.

```
IF sender is in my VIP list
THEN mark email as IMPORTANT and move to Important folder
```

### 3. Knowledge Engine (The Agent's Brain)
The **KnowledgeEngine** is the brain that:
- Receives Facts.
- Checks which Rules match.
- Fires (executes) the matching Rules.

---

## 📂 Project Structure

```
Desktop Agent/
├── 🧠 email_desktop_agent.py    # THE BRAIN — Agent rules + email connection + controller
├── 🖥️ gui_agent.py              # THE FACE — Visual GUI window with tabs & buttons
├── ⚙️ config.py                  # SETTINGS — Email, passwords, keywords, limits
├── 🔧 email_utils.py             # TOOLBOX — Helper utility functions
├── 📦 requirements.txt           # DEPENDENCIES — Libraries to install
├── 📖 README.md                  # THIS FILE — Documentation
├── 🌐 project_documentation.html # FULL DOCS — Comprehensive HTML documentation
├── 🎨 assets/banner.svg          # BANNER — Project thumbnail
├── 📝 email_agent.log            # AUTO-CREATED — Agent activity log
└── 💾 email_agent_data.json      # AUTO-CREATED — Saved statistics & results
```

### What Each File Does

| File | Purpose | Edit? |
|------|---------|-------|
| `email_desktop_agent.py` | Main agent with expert system rules, email I/O, controller | Only if adding rules |
| `gui_agent.py` | GUI window with 4 tabs: Dashboard, Emails, Log, Settings | No |
| `config.py` | All settings (email, password, keywords, etc.) | **✅ YES — Edit first!** |
| `email_utils.py` | Helper functions (email validation, formatting) | No |
| `requirements.txt` | Python libraries to install | No |
| `project_documentation.html` | Full project documentation in beautiful HTML | No |

---

## 🖥️ GUI Mode (Visual Window)

The agent also has a **GUI (Graphical User Interface)** version with a visual window. This is the recommended way to use the agent as a beginner.

### How to Launch the GUI

```bash
python gui_agent.py
```

### What You Will See

A window with **4 tabs**:

**Tab 1: Dashboard**
- 6 statistic cards showing: Total Processed, Spam, Important, Newsletters, Auto-Replies, Errors
- Live resource bars: Memory, CPU, and Disk usage with color indicators (green/orange/red)

**Tab 2: Emails**
- A color-coded table of all classified emails:
  - Red rows = Spam
  - Green rows = Important
  - Blue rows = Newsletter
  - White rows = General
- Click any row to see full details (sender, reason for classification)

**Tab 3: Actions Log**
- A dark terminal-style live log showing everything the agent does
- Color-coded messages: green for important, red for spam/errors, blue for newsletters

**Tab 4: Settings**
- Change settings without editing config.py:
  - Check Interval (how often to check for emails)
  - Batch Size (how many emails to process per cycle)
  - Max Memory % (safety limit)
  - Auto-Reply toggle
  - Priority Senders list
- Click "Apply Settings" to save changes for the current session

### How to Use the GUI

1. Click **Connect** -- connects to your Gmail account (dot turns green)
2. Click **Start Agent** -- begins checking and classifying emails
3. Watch the **Dashboard** tab for statistics updating in real time
4. Switch to **Emails** tab to see classified emails with colors
5. Switch to **Actions Log** to see the live feed of agent activity
6. Click **Stop Agent** when you want to pause
7. Close the window to shut down safely

---

## ⚙️ How the Agent Works (Step by Step)

Here's what happens when you run the agent:

### Step 1: Startup
```
You run: python email_desktop_agent.py
   |
   v
Agent checks: "Is my computer healthy?" (memory and CPU check)
   |
   v
Agent connects to your email server (like logging into Gmail)
   |
   v
Agent says: "I'm ready! Starting to watch for emails..."
```

### Step 2: Email Processing Cycle (Repeats Every 2 Minutes)
```
Agent checks: "Any new unread emails?"
   |
   v
If YES: Fetches up to 10 emails (batch processing to save memory)
   |
   v
For EACH email, creates an EmailFact (stores all info about it)
   |
   v
Expert System runs ALL rules against ALL EmailFacts:
   |
   |-- Rule: "Is it from a VIP sender?"    --> YES: Mark as IMPORTANT
   |-- Rule: "Does it look like spam?"      --> YES: Move to Spam folder
   |-- Rule: "Is it a newsletter?"          --> YES: Move to Newsletters folder
   |-- Rule: "None of the above?"           --> Keep in Inbox as General
   |
   v
Execute Actions (move emails, flag them, send auto-replies)
   |
   v
Clean up memory and wait 2 minutes
   |
   v
REPEAT from the top
```

### Step 3: Shutdown (When You Press Ctrl+C)
```
Agent saves statistics to a file
   |
   v
Agent disconnects from email server
   |
   v
Agent prints a summary (how many emails processed, spam caught, etc.)
   |
   v
Program ends cleanly (no crashes!)
```

---

## 🌟 Features in Detail

### 1. Email Classification
The agent sorts your emails into categories:

| Category | What It Means | What Happens |
|----------|---------------|--------------|
| **Important** | From VIP senders or has urgent words | Flagged/starred + moved to Important folder |
| **Spam** | Contains spam keywords (2+ matches) | Moved to Spam folder |
| **Newsletter** | Contains newsletter patterns | Moved to Newsletters folder |
| **General** | Everything else | Stays in Inbox |

### 2. Smart Auto-Replies
When enabled, the agent automatically replies to important emails saying "I got your message." It's smart enough to:
- Only reply to important emails (not spam or newsletters).
- Skip "noreply" addresses (they can't receive mail).

### 3. Memory Safety
The agent constantly monitors your computer:
- **Before each cycle**: Checks memory and CPU.
- **If memory > 70%**: Pauses and cleans up.
- **If still too high**: Stops processing completely.
- **Batch processing**: Only handles 10 emails at a time (not thousands).

### 4. Logging
Everything the agent does is written to `email_agent.log`:
- When it started and stopped.
- Each email it classified and why.
- Any errors that occurred.
- System resource usage.

---

## 🚀 Quick Start

### Step 1: Install Python
Make sure you have Python 3.7 or newer installed.
- Download from: https://www.python.org/downloads/
- During install, CHECK the box that says **"Add Python to PATH"**

To verify Python is installed, open a terminal/command prompt:
```bash
python --version
```
You should see something like: `Python 3.10.12`

### Step 2: Install Required Libraries
Open a terminal/command prompt and navigate to the project folder:
```bash
cd "c:/Users/itsos/OneDrive/Desktop/Desktop Agent"
```

Install the required libraries:
```bash
pip install -r requirements.txt
```

If `experta` fails to install, try this instead:
```bash
pip install frozendict
pip install git+https://github.com/nilp0inter/experta.git
```

### Step 3: Set Up Your Email (Gmail Example)

**Important: You need an "App Password" for Gmail. Here's how:**

1. Go to https://myaccount.google.com/
2. Click **Security** in the left menu.
3. Under "Signing in to Google", click **2-Step Verification** (enable it if not already).
4. At the bottom of the 2-Step Verification page, click **App passwords**.
5. Select **Mail** and **Windows Computer**.
6. Click **Generate**.
7. Copy the 16-character password shown.

### Step 4: Edit config.py

Open `config.py` in any text editor and change these lines:

```python
# Change this to your real email address
EMAIL_ADDRESS = "your_real_email@gmail.com"

# Change this to the App Password from Step 3
EMAIL_PASSWORD = "abcd efgh ijkl mnop"

# Add email addresses of people you consider important
PRIORITY_SENDERS = [
    "your_boss@company.com",
    "your_professor@university.edu",
]
```

### Step 5: Run the Agent

```bash
python email_desktop_agent.py
```

You should see:
```
============================================================
     EMAIL DESKTOP AGENT (Experta Expert System)
============================================================
     An intelligent email automation agent that:
     - Classifies emails (spam, important, newsletter)
     - Auto-organizes into folders
     - Sends smart auto-replies
     - Monitors system resources for safety
============================================================

[2026-03-06 10:00:00] INFO - Agent is waking up... Initializing knowledge base.
[2026-03-06 10:00:00] INFO - System check: Memory=45.2%, CPU=12.3%
[2026-03-06 10:00:01] INFO - Connecting to IMAP server: imap.gmail.com:993...
[2026-03-06 10:00:02] INFO - IMAP connection successful!
[2026-03-06 10:00:02] INFO - Agent is now running! Press Ctrl+C to stop.
```

### Step 6: Stop the Agent
Press **Ctrl+C** to stop. The agent will:
1. Finish its current task.
2. Save statistics.
3. Disconnect from email.
4. Print a session summary.

---

## 📚 Understanding the Expert System Rules

### How the Rule Priority System Works

Each rule has a **salience** (priority number). Higher number = runs first.

```
Priority 80: Important Email Detection  (runs FIRST)
Priority 50: Spam Detection             (runs SECOND)
Priority 40: Newsletter Detection       (runs THIRD)
Priority 20: Auto-Reply                 (runs FOURTH)
Priority 10: General Classification     (runs LAST - only if nothing else matched)
```

This order matters. For example:
- An email from your boss with "unsubscribe" in it gets classified as **important** (not newsletter) because the important rule has **higher priority** (80 > 40).

### How Rules Prevent Double-Processing

Each rule uses this pattern:
```python
NOT(ProcessingComplete(msg_id=MATCH.msg_id))
```

This means: "Only run this rule if we haven't already classified this email."

Once a rule classifies an email, it declares:
```python
self.declare(ProcessingComplete(msg_id=msg_id))
```

This prevents other rules from also trying to classify the same email.

---

## 🛡️ How the Memory Safety Works

### The Three Safety Layers

**Layer 1: Before Starting**
```python
# Check system resources before even starting
if not self._check_system_resources():
    logger.error("System resources too low to start. Exiting.")
    return
```

**Layer 2: During Processing**
```python
# Before each cycle, check resources again
if not self._check_system_resources():
    logger.warning("System resources low. Skipping this cycle.")
    gc.collect()  # Clean up memory
    return
```

**Layer 3: Expert System Rule**
```python
@Rule(SystemStatus(memory_percent=P(lambda x: x > MAX_MEMORY_PERCENT)))
def memory_overload_protection(self):
    # Force garbage collection
    gc.collect()
    # Pause processing
    time.sleep(2)
```

### Batch Processing
Instead of loading ALL emails at once (which could crash your computer), the agent only loads a small batch at a time:
```python
BATCH_SIZE = 10  # Only 10 emails per cycle
```

### Email Body Truncation
Long emails are trimmed to save memory:
```python
body[:2000]  # Only keep first 2000 characters
```

---

## 📖 Key Concepts Explained Simply

### What is IMAP?
**IMAP** (Internet Message Access Protocol) is how your computer **reads** emails from a server. Think of it like a key to your mailbox - it lets you open and look at your letters.

### What is SMTP?
**SMTP** (Simple Mail Transfer Protocol) is how your computer **sends** emails. Think of it like the outgoing mail slot at the post office.

### What is SSL/TLS?
**SSL** and **TLS** are encryption methods that protect your data. Think of them like a locked envelope - even if someone intercepts your mail, they can't read it.

### What is Garbage Collection (gc)?
**Garbage collection** is Python's way of cleaning up unused memory. Think of it like cleaning your room - throwing away things you no longer need to make space for new things.

### What is a Fact (in Experta)?
A **Fact** is a piece of information stored in the expert system's memory. Like writing something on a card and putting it on a bulletin board.

### What is a Rule (in Experta)?
A **Rule** is an IF-THEN condition. Like a recipe: "IF you have flour, eggs, and sugar THEN you can make a cake."

### What is Salience?
**Salience** is a rule's priority number. Rules with higher salience fire first. Like a queue at a hospital: emergencies (salience=80) go before regular checkups (salience=10).

---

## 🔧 Customization Guide

### Adding a New Rule (Example: Detect Meeting Invitations)

To add a new rule, open `email_desktop_agent.py` and add this inside the `EmailDesktopAgent` class:

```python
@Rule(
    EmailFact(
        msg_id=MATCH.msg_id,
        subject=MATCH.subject,
        body=MATCH.body,
        sender=MATCH.sender,
    ),
    NOT(ProcessingComplete(msg_id=MATCH.msg_id)),
    salience=60,  # Higher than spam (50) but lower than important (80)
)
def detect_meeting_invitation(self, msg_id, subject, body, sender):
    """Detect calendar/meeting invitations."""
    combined = f"{subject} {body}".lower()
    meeting_keywords = ["meeting", "invite", "calendar", "schedule",
                        "conference", "agenda", "rsvp"]

    if any(kw in combined for kw in meeting_keywords):
        logger.info(f"MEETING: '{subject[:50]}' from {sender}")

        self.classifications[msg_id] = {
            "category": "meeting",
            "priority": 2,
            "action": "flag_and_notify",
            "folder": "Meetings",
            "reason": "Meeting/calendar invitation detected",
        }

        self.pending_actions.append({
            "type": "move_email",
            "msg_id": msg_id,
            "folder": "Meetings",
            "category": "meeting",
        })

        self.stats["total_processed"] += 1
        self.declare(ProcessingComplete(msg_id=msg_id))
```

### Adding Spam Keywords

Open `config.py` and add to the `SPAM_KEYWORDS` list:
```python
SPAM_KEYWORDS = [
    # ... existing keywords ...
    "your new keyword here",
    "another spam phrase",
]
```

### Adding VIP Senders

Open `config.py` and add to the `PRIORITY_SENDERS` list:
```python
PRIORITY_SENDERS = [
    "boss@company.com",
    "new_important_person@example.com",
]
```

### Changing Check Frequency

Open `config.py` and change:
```python
CHECK_INTERVAL = 300  # Check every 5 minutes instead of 2
```

---

## Troubleshooting

### "experta not found" Error
```bash
pip install frozendict
pip install git+https://github.com/nilp0inter/experta.git
```

### "IMAP login failed" Error
- Double-check your email and password in `config.py`.
- Make sure you're using an **App Password** (not your regular password).
- For Gmail: Enable 2-Step Verification first, then create an App Password.
- For Gmail: Make sure "IMAP" is enabled in Gmail Settings > Forwarding and POP/IMAP.

### "Connection refused" Error
- Check your internet connection.
- Make sure the IMAP_SERVER and SMTP_SERVER are correct in `config.py`.
- Some firewalls block IMAP/SMTP ports. Check your firewall settings.

### "Memory too high" Warning
- Close some other programs to free up memory.
- Reduce `BATCH_SIZE` in `config.py` (try 5 instead of 10).
- Increase `MAX_MEMORY_PERCENT` in `config.py` (try 80 instead of 70).

### Agent Stops After One Cycle
- Check `email_agent.log` for error messages.
- Make sure your email credentials are correct.
- Check if your email provider is blocking the connection.

---

## What This Project Teaches You (For MPhil Research)

### 1. Expert Systems (Rule-Based AI)
- How to represent knowledge as Facts and Rules.
- How forward-chaining inference engines work.
- Conflict resolution using salience (priority).

### 2. Agentic AI Concepts
- **Perception**: Reading emails (sensing the environment).
- **Reasoning**: Applying rules to classify emails (thinking).
- **Action**: Moving emails, sending replies (acting on decisions).
- **Autonomy**: Running continuously without human intervention.
- **Safety**: Self-monitoring to prevent system issues.

### 3. Software Engineering
- Modular design (separate files for config, utilities, main logic).
- Error handling (try/except blocks for robustness).
- Logging (keeping records of what happened).
- Resource management (memory safety, batch processing).

### 4. Email Protocols
- IMAP for reading emails.
- SMTP for sending emails.
- SSL/TLS for security.
- Email message structure (headers, body, attachments).

---

## Architecture Diagram

```
+--------------------------------------------------+
|              AGENT CONTROLLER                     |
|  (The Manager - coordinates everything)           |
|                                                   |
|   +------------------+    +-------------------+   |
|   | Email Connection |    | EmailDesktopAgent |   |
|   | Manager          |    | (Expert System)   |   |
|   |                  |    |                   |   |
|   | - connect_imap() |    | FACTS:            |   |
|   | - connect_smtp() |    |  - EmailFact      |   |
|   | - fetch_emails() |    |  - SystemStatus   |   |
|   | - move_email()   |    |                   |   |
|   | - flag_email()   |    | RULES:            |   |
|   | - send_email()   |    |  - detect_spam    |   |
|   | - disconnect()   |    |  - detect_import. |   |
|   +------------------+    |  - detect_news.   |   |
|                           |  - auto_reply     |   |
|   +------------------+    |  - general_class. |   |
|   | System Monitor   |    |  - memory_safety  |   |
|   | - check_memory() |    +-------------------+   |
|   | - check_cpu()    |                            |
|   +------------------+    +-------------------+   |
|                           | Data Persistence  |   |
|   +------------------+    | - save stats      |   |
|   | email_utils.py   |    | - save log        |   |
|   | (Helper tools)   |    +-------------------+   |
|   +------------------+                            |
+--------------------------------------------------+
```

---

## Quick Command Reference

| Command | What It Does |
|---------|--------------|
| `pip install -r requirements.txt` | Install required libraries |
| `python email_desktop_agent.py` | Start the agent |
| `Ctrl+C` | Stop the agent gracefully |
| `cat email_agent.log` | View the agent's log (Linux/Mac) |
| `type email_agent.log` | View the agent's log (Windows) |
| `cat email_agent_data.json` | View saved statistics (Linux/Mac) |
| `type email_agent_data.json` | View saved statistics (Windows) |

---

## 🔐 Security Reminders

1. **NEVER** share your `config.py` file with your real password.
2. **ALWAYS** use App Passwords instead of your real account password.
3. **NEVER** commit `config.py` to a public Git repository.
4. Add `config.py` to your `.gitignore` file if using Git.
5. The agent only reads and organizes your emails — it never deletes them permanently.

---

## 🛠️ Tech Stack

| Category | Technology | Purpose |
|----------|-----------|---------|
| Language | Python 3.8+ | Core programming language |
| AI Framework | Experta | Expert system rules engine |
| Email (Read) | imaplib + IMAP | Read emails from server |
| Email (Send) | smtplib + SMTP | Send auto-reply emails |
| GUI | Tkinter (ttk) | Visual desktop window |
| Monitoring | psutil | RAM, CPU, Disk monitoring |
| Security | SSL / TLS | Encrypted email connections |
| Data | JSON | Statistics & results storage |
| Logging | Python logging | Activity diary / debug log |
| Concurrency | threading + queue | Background agent processing |

---

## 📄 License

This project is created for educational purposes as part of an MPhil research program in Agentic AI. Feel free to use, modify, and learn from it.

---

<div align="center">

**Made with ❤️ using Python & Experta Expert System**

⭐ Star this repo if you found it useful!

</div>
