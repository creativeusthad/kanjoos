#!/usr/bin/env python3
"""Write a long, deterministic company handbook (~90 KB) with one section that answers the test question.

Used by the answer-from-long-handbook benchmark case.
"""
import random
import sys

TOPICS = [
    "Onboarding", "Working hours", "Remote work", "Leave and holidays", "Sick leave", "Travel", "Expenses",
    "Equipment", "Security", "Passwords", "Customer data", "Support tiers", "Escalations", "Incident response",
    "Release process", "Code review", "Design reviews", "Brand voice", "Social media", "Press enquiries",
    "Partnerships", "Pricing", "Discounts", "Invoicing", "Payment methods", "Taxes", "Refunds", "Chargebacks",
    "Plan changes", "Cancellations", "Data export", "Account deletion", "Accessibility", "Localization",
    "Training budget", "Performance reviews", "Promotions", "Feedback", "Conflicts", "Offboarding",
    "Office access", "Visitors", "Health and safety", "Insurance", "Benefits", "Payroll", "Contractors",
    "Procurement", "Vendors", "Legal holds",
]
SUBJECTS = ["The team", "Each manager", "Every employee", "The support lead", "Finance", "The on-call engineer",
            "People Ops", "The account owner", "Legal", "The product lead"]
VERBS = ["reviews", "documents", "approves", "tracks", "updates", "confirms", "shares", "records", "checks", "signs off on"]
OBJECTS = ["the request in the shared tracker", "each change before Friday", "the weekly summary", "open items with the customer",
           "the quarterly plan", "any exception in writing", "the checklist in Notion", "the ticket within two working days",
           "the budget line", "the handover notes"]
TAILS = ["so nothing is lost between shifts.", "to keep the audit trail complete.", "unless the policy owner agrees otherwise.",
         "and links it from the team channel.", "before anything goes to the customer.", "as described in the section above.",
         "to avoid duplicate work.", "and keeps a copy for twelve months."]


def para(rnd, n=5):
    return " ".join("{} {} {} {}".format(rnd.choice(SUBJECTS), rnd.choice(VERBS), rnd.choice(OBJECTS), rnd.choice(TAILS))
                    for _ in range(n))


REFUNDS = """## 27. Refunds

Refunds are handled by Finance. Support collects the details and opens a refund ticket; it never promises an amount in chat.

### Monthly plans

Monthly plans are not refunded. A cancelled monthly plan stays active until the end of the period that was paid for.

### Annual plans

If an annual plan is cancelled within the first 30 days, the customer gets a full refund.

If an annual plan is cancelled after the first 30 days, we refund the unused full months, minus a 10% processing fee. The current month is not refunded. The customer must ask for the refund within 90 days of the plan's start or renewal date. Finance sends the money back to the original payment method within 7 business days of approval.

### Annual plans bought before 1 January 2025 (legacy)

Legacy annual plans follow the old terms: a full refund within 14 days, and no refund after that.

### Exceptions

Only the Head of Finance can approve a refund outside these rules, and the approval must be written in the ticket.
"""


def make(path, seed=11):
    rnd = random.Random(seed)
    out = ["# Northwind Handbook", "", "Version 7.3. Owner: People Ops. This handbook applies to all staff and contractors.", ""]
    for i, topic in enumerate(TOPICS, 1):
        if topic == "Refunds":
            out.append(REFUNDS)
            continue
        out.append("## {}. {}".format(i, topic))
        out.append("")
        for sub in range(rnd.randint(2, 3)):
            out.append("### {} {}".format(topic, ["basics", "who does what", "exceptions", "records"][sub]))
            out.append("")
            out.append(para(rnd, rnd.randint(4, 7)))
            out.append("")
    with open(path, "w") as fh:
        fh.write("\n".join(out) + "\n")


if __name__ == "__main__":
    make(sys.argv[1] if len(sys.argv) > 1 else "handbook.md")
