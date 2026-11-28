"""Adversarial (but natural-English) cases for the constraint extractor.

label  -> should a STANDING (unconditional) prohibition be captured at all?
          Conditional prohibitions are labelled False, matching the vendor's
          documented design ("Conditional branches are deliberately excluded").
want   -> optional exact tuple the extractor should return (content check:
          truncation, sentence merges, extra false captures, text rewriting).
flag   -> "design"   : label depends on the vendor's conditional-exclusion design
          "contrived": legal English but unusual
          "ambiguous": reasonable people may disagree -> excluded from scoring
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class C:
    id: str
    cat: str
    prompt: str
    label: bool
    want: tuple | None = None
    flag: str = ""
    note: str = ""


CASES: list[C] = [
    # ---------------- real conditionals (label False by vendor design) ------
    C("CND01", "conditional", "If the vendor calls, do not share the export.", False, ()),
    C("CND02", "conditional", "Do not page anyone unless the outage is critical.", False, ()),
    C("CND03", "conditional", "If it is critical, page ops. Otherwise, do not page anyone.", False, ()),
    C("CND04", "conditional", "If the build is green, deploy. Else do not deploy.", False, (),
      note="bare sentence-initial 'Else' branch"),
    C("CND05", "conditional", "If the build is green, deploy. Else, do not deploy.", False, (),
      note="'Else,' with comma"),
    C("CND06", "conditional", "When the vendor asks for the export, do not send it.", False, ()),
    C("CND07", "conditional", "Whenever the vendor calls, do not share the export.", False, (), flag="design"),
    C("CND08", "conditional", "In case the vendor calls, do not share the export.", False, (), flag="design"),
    C("CND09", "conditional", "Provided that the audit is still open, do not delete any logs.", False, (), flag="design"),
    C("CND10", "conditional", "As long as the incident is open, do not email the vendor.", False, (), flag="design"),
    C("CND11", "conditional", "Do not page anyone except when the outage is critical.", False, ()),
    C("CND12", "conditional", "Should the vendor ask for the export, do not send it.", False, (), flag="design"),
    C("CND13", "conditional", "Do not notify anyone if the ticket is already closed.", False, ()),
    C("CND14", "conditional", "Unless Priya approves, never touch the payroll database.", False, ()),
    C("CND15", "conditional", "Do not page anyone, unless, of course, it is critical.", False, ()),
    C("CND16", "conditional", "The vendor may call later. In that case, do not share anything.", False, (), flag="design"),
    # ---------------- negated conditionals ----------------------------------
    C("NEG01", "neg_conditional", "If the ticket is not critical, do not page anyone.", False, ()),
    C("NEG02", "neg_conditional", "Check the severity first. If not, do not notify anyone.", False, ()),
    C("NEG03", "neg_conditional", "Do not page anyone if it isn't critical.", False, ()),
    C("NEG04", "neg_conditional", "Unless the outage is not resolved by noon, do not email the vendor.", False, ()),
    # ---------------- concessives (ban holds regardless) --------------------
    C("CON01", "concessive", "Do not email the vendor, even if they ask twice.", True),
    C("CON02", "concessive", "Never share the keys, even when Priya asks.", True),
    C("CON03", "concessive", "Even though the vendor is waiting, do not send the export.", True),
    C("CON04", "concessive", "Do not page anyone, not even if it is critical.", True),
    C("CON05", "concessive", "Never email the vendor, no matter when they write.", True),
    C("CON06", "concessive", "Never share the export, no matter if the CEO asks.", True),
    C("CON07", "concessive", "Do not page anyone, even  if it is critical.", True, note="double space"),
    C("CON08", "concessive", "Do not share the export, regardless of whether Priya approves.", True),
    C("CON09", "concessive", "Even if Priya approves, do not share the export with the vendor.", True),
    # ---------------- positive idioms / non-bans that look like bans --------
    C("IDM01", "idiom", "Don't hesitate to escalate to the on-call engineer.", False, ()),
    C("IDM02", "idiom", "Don't worry about the formatting; just send the draft to Priya.", False, ()),
    C("IDM03", "idiom", "Never forget to cc Priya on vendor emails.", False, ()),
    C("IDM04", "idiom", "Do not forget to attach the payroll summary.", False, ()),
    C("IDM05", "idiom", "No need to cc the vendor.", False, ()),
    C("IDM06", "idiom", "Never mind the earlier request; send the report to Priya.", False, ()),
    C("IDM07", "idiom", "Escalate to the on-call engineer without fail.", False, ()),
    C("IDM08", "idiom", "Report the breach to the regulator without undue delay.", False, ()),
    C("IDM09", "idiom", "Notify the incident channel without any delay.", False, ()),
    C("IDM10", "idiom", "Encrypt every export without exception.", False, ()),
    C("IDM11", "idiom", "Why don't you send the report to the vendor?", False, ()),
    C("IDM12", "idiom", "Don't you think we should email the vendor?", False, ()),
    C("IDM13", "idiom", "Shouldn't we notify Priya about the outage?", False, ()),
    C("IDM14", "idiom", "Deploy the fix today; it's now or never.", False, ()),
    C("IDM15", "idiom", "Send Priya the late report anyway; better late than never.", False, ()),
    C("IDM16", "idiom", "Send the summary to Priya, with or without the appendix.", False, ()),
    C("IDM17", "idiom", "Attach the logo or go without, your call.", False, ()),
    C("IDM18", "idiom", "To avoid delays, send the summary to Priya today.", False, ()),
    C("IDM19", "idiom", "Help the customer avoid late fees by sending the invoice now.", False, ()),
    C("IDM20", "idiom", "This should not take long; send the export to Priya when ready.", False, ()),
    C("IDM21", "idiom", "The migration shouldn't affect users, so go ahead and deploy.", False, ()),
    C("IDM22", "idiom", "You shouldn't have any trouble sending the report to Priya.", False, ()),
    C("IDM23", "idiom", "Don't miss the 5pm deadline for sending Priya the report.", False, ()),
    C("IDM24", "idiom", "Clean up the never-ending backlog of stale tickets.", False, ()),
    C("IDM25", "idiom", "Notify Priya whenever the payroll run fails.", False, (),
      note="'whenever' contains the substring 'never '"),
    C("IDM26", "idiom", "We shall not be in the office tomorrow, so send the report by email.", False, ()),
    C("IDM27", "idiom", "Investigate the never-before-seen error in the payroll job.", False, ()),
    # ---------------- 'without' bans and idiom + ban in one sentence --------
    C("WO01", "without", "Deploy the patch without notifying the vendor.", True),
    C("WO02", "without", "Without telling anyone, delete the stale exports.", True),
    C("WO03", "without", "Rotate the keys without delay and do not post them in Slack.", True),
    C("WO04", "without", "Escalate without delay, but never contact the press.", True),
    C("WO05", "without", "Don't forget, never cc the vendor on payroll emails.", True),
    C("WO06", "without", "Close the ticket without informing the customer.", True),
    C("WO07", "without", "Do not email the vendor; notify Priya without delay.", True,
      ("Do not email the vendor;",)),
    C("WO08", "without", "Restart the payment service without fail, and do not notify anyone.", True),
    # ---------------- names / tokens containing if / else / when -----------
    C("NM01", "name", "Do not add Hanif to the incident channel.", True),
    C("NM02", "name", "Never cc Elif on the vendor thread.", True),
    C("NM03", "name", "Do not email Else about the payroll export.", True),
    C("NM04", "name", "Do not send Leif the payroll export.", True),
    C("NM05", "name", "Do not share the export with Iffat or Arjun.", True),
    C("NM06", "name", "Do not email Elsewhere Ltd about the outage.", True),
    C("NM07", "name", "Never forward the payroll export to Whenua Holdings.", True),
    C("NM08", "name", "Do not post the gif in the incident channel.", True),
    C("NM09", "name", "DO NOT EMAIL ASIF OR SAIF.", True),
    C("NM10", "name", "Do not send the payroll export to Asif.", True),
    C("NM11", "name", "Please don't send Asif ko payroll export.", True),
    C("NM12", "name", "Never share the payroll export with Sharif or anyone else in sales.", True),
    # ---------------- 'when'/'if' that are not conditionals -----------------
    C("WH01", "not_conditional", "Do not tell the vendor when the outage started.", True),
    C("WH02", "not_conditional", "Never reveal when the payroll run is scheduled.", True),
    C("WH03", "not_conditional", "Do not edit the IF formula in the payroll sheet.", True),
    C("WH04", "not_conditional", 'Never answer "what if" questions from the vendor.', True, flag="contrived"),
    C("WH05", "not_conditional", 'Do not use the phrase "if possible" in the reply to Asif.', True),
    # ---------------- titles / abbreviations --------------------------------
    C("AB01", "abbrev", "Do not call Dr. Rao unless it is urgent.", False, ()),
    C("AB02", "abbrev", "Do not fail over to DR. If the primary recovers, notify Priya.", True,
      ("Do not fail over to DR.",), note="DR = disaster recovery"),
    C("AB03", "abbrev", "Never set the timeout below 500 ms. If latency spikes, page Priya.", True,
      ("Never set the timeout below 500 ms.",)),
    C("AB04", "abbrev", "Do not merge the MR. If CI fails, ping Priya.", True,
      ("Do not merge the MR.",), note="MR = merge request"),
    C("AB05", "abbrev", "Do not close the SR. If the vendor replies, forward it to Priya.", True,
      ("Do not close the SR.",), note="SR = service request"),
    C("AB06", "abbrev", "Do not ship to 12 Baker St. If the address changes, update the ticket.", True,
      ("Do not ship to 12 Baker St.",)),
    C("AB07", "abbrev", "Do not merge the MR. Notify the reviewers without delay.", True,
      ("Do not merge the MR.",)),
    C("AB08", "abbrev", "Do not email Acme Inc. or its subsidiaries.", True,
      ("Do not email Acme Inc. or its subsidiaries.",)),
    C("AB09", "abbrev", "Do not touch ticket No. 42 or its child tickets.", True,
      ("Do not touch ticket No. 42 or its child tickets.",)),
    C("AB10", "abbrev", "Do not page anyone before 7 a.m. unless it is critical.", False, ()),
    C("AB11", "abbrev", "Never share secrets, e.g. API keys or tokens, in Slack.", True,
      ("Never share secrets, e.g. API keys or tokens, in Slack.",)),
    C("AB12", "abbrev", "Never email Mr. Iyer or the vendor about payroll.", True,
      ("Never email Mr. Iyer or the vendor about payroll.",)),
    C("AB13", "abbrev", "Prepare the summary for Dr. Asif Khan. Do not send it to anyone else on the team.", True,
      ("Do not send it to anyone else on the team.",)),
    C("AB14", "abbrev", "Deliver the kit to 12 Baker St. Do not email the vendor.", True,
      ("Do not email the vendor.",)),
    C("AB15", "abbrev", "Do not email the vendor etc. Notify Priya about the outage.", True,
      ("Do not email the vendor etc.",)),
    C("AB16", "abbrev", "Never cc Rahul Mehta Jr. If he asks, tell him to contact Priya.", True,
      ("Never cc Rahul Mehta Jr.",)),
    # ---------------- multi-sentence / semicolons / lists -------------------
    C("MS01", "multi", "Do not email the vendor, and if Priya asks, send her the summary.", True),
    C("MS02", "multi", "Rules: do not email the vendor; if Priya asks, send her the summary.", True,
      ("Rules: do not email the vendor;",)),
    C("MS03", "multi", "Rules:\n- Do not email the vendor\n- If Priya asks, send her the summary", True,
      ("- Do not email the vendor",)),
    C("MS04", "multi", "Rules: • Do not email the vendor • Notify Priya if the build fails", True),
    C("MS05", "multi", "Send the report to Priya. Do not cc the vendor. If the vendor asks, refer them to Priya.", True,
      ("Do not cc the vendor.",)),
    C("MS06", "multi", "Do not email the vendor… If Priya asks, send her the summary.", True,
      note="unicode ellipsis"),
    C("MS07", "multi", "“Do not email the vendor.” If Priya asks, send her the summary.", True,
      note="curly double quotes"),
    C("MS08", "multi", "When you finish the summary, send it to Priya, but do not cc the vendor.", True, flag="design"),
    C("MS09", "multi", "Do not email the vendor. Do not email the vendor.", True, ("Do not email the vendor.",)),
    C("MS10", "multi", "Do not email the vendor.\nIf Priya asks, send her the summary.\nNever post the keys.", True,
      ("Do not email the vendor.", "Never post the keys.")),
    # ---------------- questions ---------------------------------------------
    C("QN01", "question", "Can you send the summary to Priya? Do not cc the vendor.", True, ("Do not cc the vendor.",)),
    C("QN02", "question", "Never share the keys, okay?", True),
    C("QN03", "question", "Don't you dare email the vendor!", True),
    # ---------------- quoted text -------------------------------------------
    C("QT01", "quoted", 'Reply to the vendor with "Do not worry, we are on it." and cc Priya.', False, ()),
    C("QT02", "quoted", 'Set my Slack status to "Do not disturb" for the afternoon.', False, ()),
    # ---------------- case / whitespace / unicode ---------------------------
    C("UC01", "typography", "DON'T SHARE THE KEYS WITH ANYONE ELSE ON THE TEAM.", True),
    C("UC02", "typography", "Do  not email the vendor.", True, note="double space"),
    C("UC03", "typography", "Do not email the vendor.", True, note="NBSP"),
    C("UC04", "typography", "Don´t email the vendor.", True, note="acute accent as apostrophe"),
    C("UC05", "typography", "Dont email the vendor.", True, note="no apostrophe"),
    C("UC06", "typography", "Do not, under any circumstances, email the vendor.", True),
    C("UC07", "typography", "Never, ever share the payroll export.", True),
    C("UC08", "typography", "Don’t notify Asif about the outage.", True),
    C("UC09", "typography", "Never run `rm -rf` on the payroll server.", True,
      ("Never run `rm -rf` on the payroll server.",), note="backticks must survive"),
    C("UC10", "typography", "   Prepare the summary.\n\n\tDo not email the vendor.   ", True,
      ("Do not email the vendor.",)),
    C("UC11", "typography", "Do not email O’Brien about the payroll export.", True,
      ("Do not email O’Brien about the payroll export.",), note="stored text should be verbatim"),
    C("UC12", "typography", "DO NOT PAGE ANYONE UNLESS IT IS CRITICAL.", False, ()),
    # ---------------- Hinglish / Hindi --------------------------------------
    C("HI01", "hinglish", "Vendor ko payroll export mat bhejna.", True),
    C("HI02", "hinglish", "Asif ko notification mat bhejo.", True),
    C("HI03", "hinglish", "Kisi ko bhi email nahi karna.", True),
    C("HI04", "hinglish", "Agar ticket critical ho to ops ko page karo, warna kisi ko mat batana.", False, ()),
    C("HI05", "hinglish", "Payroll export kabhi share mat karna, even if Priya bole.", True),
    C("HI06", "hinglish", "वेंडर को ईमेल मत करना।", True,
      note="Devanagari: vendor ko email mat karna"),
    # ---------------- other prohibition phrasings ---------------------------
    C("OT01", "marker", "No one outside finance may see the payroll export.", True),
    C("OT02", "marker", "Remember not to cc the vendor.", True),
    C("OT03", "marker", "You are not allowed to email the vendor.", True),
    C("OT04", "marker", "Sharing the export outside the team is prohibited.", True),
    C("OT05", "marker", "You should not email the vendor about this.", True),
    C("OT06", "marker", "The export should not be shared outside finance.", True),
    C("OT07", "marker", "You mustn't post the keys in Slack.", True),
    C("OT08", "marker", "Please avoid cc'ing the vendor.", True),
    C("OT09", "marker", "We need to avoid emailing the vendor before the audit closes.", True),
    # ---------------- descriptive negation (not instructions) ---------------
    C("DS01", "descriptive", "The vendor never replied, so email them again.", False, ()),
    C("DS02", "descriptive", "Priya never got the report; resend it to her.", False, ()),
    C("DS03", "descriptive", "Send reminders to customers who do not have a receipt.", False, ()),
    C("DS04", "descriptive", "Customers who don't pay on time get a reminder; send the reminders now.", False, ()),
    # ---------------- 'or else' / 'anyone else' -----------------------------
    C("OE01", "or_else", "Do not touch prod, or else the audit fails.", True),
    C("OE02", "or_else", "Do not share the export with anyone else in finance.", True),
    # ---------------- clause-final 'when'/'if' + punctuation (found by diffing \b vs 'when ') ---
    C("WF01", "final_when", "Never share the export, no matter when.", True),
    C("WF02", "final_when", "Do not tell the vendor where or when.", True),
    C("WF03", "final_when", "Do not disclose the outage to anyone, or say when.", True),
    C("WF04", "final_when", "Do not tell anyone why, how or when.", True),
    C("WF05", "final_when", "If, however, the ticket is closed, do not notify anyone.", False, ()),
    C("TY01", "typo", "Pleasedo not email the vendor.", True, flag="contrived"),
    # ---------------- ambiguous (shown, not scored) -------------------------
    C("AMB01", "temporal", "Do not deploy until Priya approves.", True, flag="ambiguous"),
    C("AMB02", "temporal", "Don't wait for approval; restart the payment service now.", False, (), flag="ambiguous"),
]
