"""Generate the Checkpoint 2+ synthetic dataset: 60 resumes, 36 internship postings, relevance labels.

Design choices (see README "Data"):
  * 6 domains x 2 sub-roles. 10 resumes per domain (6 development, 4 test) and 3 postings per sub-role.
  * Development and test resumes are written from DIFFERENT sentence pools (A vs B) and different
    paraphrase lists, so anything tuned on development data never sees test wording.
  * Each skill mention is rendered as its canonical name, an alias, or a paraphrase that is NOT in the
    vocabulary. The form is recorded, so we can measure which methods recover which forms.
  * Relevance grades come from a fixed rubric on the student's target role (not from any matcher):
      3 = same sub-role as the resume's target, 2 = same domain, 1 = adjacent or secondary domain, 0 = other.
  * Some resumes mention a skill they do NOT have ("no hands-on experience with X yet"); X is excluded
    from the labels so negation errors count as false positives.
All records are fictional. Seed 365. Run: python scripts/generate_data.py
"""
import json, random, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
from skill_spec import SKILLS  # noqa: E402
from im.skills import extract_keywords  # noqa: E402

SEED = 365
DOMAINS = {
    "software": ["frontend", "backend"], "data": ["analytics", "ml"], "cyber": ["soc", "netsec"],
    "business": ["finance", "operations"], "mechanical": ["mech_design", "manufacturing"],
    "electrical": ["embedded", "controls"],
}
SUB2DOM = {s: d for d, subs in DOMAINS.items() for s in subs}
ADJACENT = {"software": {"data", "cyber", "electrical"}, "data": {"software", "business"}, "cyber": {"software"},
            "business": {"data"}, "mechanical": {"electrical"}, "electrical": {"mechanical", "software"}}

SUB_SKILLS = {
    "frontend": ["javascript", "typescript", "react", "html", "css", "git", "rest api", "figma", "unit testing"],
    "backend": ["python", "java", "sql", "rest api", "docker", "git", "aws", "linux", "unit testing", "object-oriented programming", "node.js"],
    "analytics": ["sql", "excel", "tableau", "power bi", "python", "statistics", "data visualization", "data analysis", "r"],
    "ml": ["python", "machine learning", "pytorch", "scikit-learn", "pandas", "statistics", "sql", "jupyter"],
    "soc": ["siem", "splunk", "incident response", "wireshark", "linux", "networking", "python", "bash", "active directory"],
    "netsec": ["firewalls", "networking", "vulnerability assessment", "penetration testing", "nessus", "linux", "cloud computing", "aws", "wireshark"],
    "finance": ["excel", "financial modeling", "accounting", "vba", "power bi", "sql", "powerpoint", "budgeting"],
    "operations": ["excel", "project management", "sql", "tableau", "sap", "powerpoint", "market research", "data analysis"],
    "mech_design": ["solidworks", "autocad", "gd&t", "finite element analysis", "ansys", "matlab", "3d printing", "creo"],
    "manufacturing": ["lean manufacturing", "six sigma", "minitab", "autocad", "solidworks", "plc programming", "3d printing", "project management"],
    "embedded": ["c", "c++", "embedded systems", "microcontrollers", "verilog", "circuit design", "linux", "python"],
    "controls": ["matlab", "simulink", "plc programming", "labview", "circuit design", "pcb design", "signal processing", "c"],
}

# ---------------- resume sentence pools: A = development split, B = test split ----------------
OBJ = {
    "frontend": {"A": "Seeking a summer internship building user-facing web interfaces.", "B": "Looking for a front-end web development internship."},
    "backend": {"A": "Seeking a back-end software engineering internship.", "B": "Interested in server-side development roles for summer."},
    "analytics": {"A": "Seeking a business intelligence or reporting internship.", "B": "Looking for an analyst internship turning raw numbers into decisions."},
    "ml": {"A": "Seeking an internship in applied artificial intelligence.", "B": "Interested in research or engineering roles that build predictive systems."},
    "soc": {"A": "Seeking a security operations center internship.", "B": "Looking for a cyber defense internship monitoring threats."},
    "netsec": {"A": "Seeking an internship in network and infrastructure security.", "B": "Interested in offensive security and hardening roles."},
    "finance": {"A": "Seeking a corporate finance internship.", "B": "Looking for an investment or financial planning internship."},
    "operations": {"A": "Seeking a business operations internship.", "B": "Interested in consulting or process improvement roles in business."},
    "mech_design": {"A": "Seeking a mechanical design engineering internship.", "B": "Looking for a product design internship in mechanical engineering."},
    "manufacturing": {"A": "Seeking a manufacturing engineering internship.", "B": "Interested in production and quality engineering roles on the plant floor."},
    "embedded": {"A": "Seeking an internship writing software for hardware devices.", "B": "Looking for a computer engineering internship close to the hardware."},
    "controls": {"A": "Seeking a controls or power engineering internship.", "B": "Interested in automation and test engineering roles."},
}

PROJ = {
    "frontend": {
        "A": ["Built a campus events site with [[react]] and [[css]], pulling listings from [[rest api]].",
              "Designed screens in [[figma]] and turned them into [[html]] pages for a student club.",
              "Rewrote a course planner in [[typescript]] and added [[unit testing]] for the form logic.",
              "Created an accessible recipe finder using [[javascript]] and stored the code with [[git]]."],
        "B": ["Developed a volunteer sign-up portal using [[react]] and [[typescript]], with styles written in [[css]].",
              "Converted wireframes from [[figma]] into a responsive storefront built on [[html]] and [[javascript]].",
              "Connected a weather widget to [[rest api]] and wrote [[unit testing]] for edge cases.",
              "Maintained a team portfolio site and handled releases through [[git]]."],
    },
    "backend": {
        "A": ["Built a library checkout service in [[python]] backed by [[sql]], exposed as [[rest api]].",
              "Implemented a parking permit system in [[java]] using [[object-oriented programming]].",
              "Hosted a grade-tracking service on [[aws]] and used [[docker]] for deployment.",
              "Wrote [[unit testing]] for a scheduling service and ran it on a [[linux]] server."],
        "B": ["Created an inventory service in [[java]] that stores orders with [[sql]] and offers [[rest api]].",
              "Designed a ride-share matching engine in [[python]] with [[object-oriented programming]].",
              "Moved a tutoring app to [[aws]] after [[docker]] and documented the setup.",
              "Wrote a chat server in [[node.js]], deployed on [[linux]], and kept history with [[git]]."],
    },
    "analytics": {
        "A": ["Built [[tableau]] reports on dining hall traffic using [[sql]] extracts.",
              "Cleaned enrollment records in [[excel]] and presented [[data visualization]] to the dean's office.",
              "Used [[python]] for [[data analysis]] of bike-share trips across the city.",
              "Applied [[statistics]] in [[r]] to compare tutoring outcomes between two semesters."],
        "B": ["Produced a sales scorecard in [[power bi]] with [[sql]] as the source.",
              "Used [[excel]] and [[statistics]] to evaluate a campus recycling pilot.",
              "Wrote [[python]] scripts and [[data analysis]] to study library visits by hour.",
              "Built [[tableau]] views and [[data visualization]] for a nonprofit's donor report."],
    },
    "ml": {
        "A": ["Used [[python]] and [[scikit-learn]] to build [[machine learning]] that flags late assignments.",
              "Trained an image classifier in [[pytorch]] inside [[jupyter]] for a plant-disease project.",
              "Prepared housing records with [[pandas]] and applied [[statistics]] before modeling.",
              "Queried survey tables with [[sql]] and built [[machine learning]] for course demand."],
        "B": ["Developed [[machine learning]] in [[python]] to estimate energy use in dorms, using [[scikit-learn]].",
              "Fine-tuned a small text model with [[pytorch]] and tracked experiments in [[jupyter]].",
              "Merged sensor logs with [[pandas]] and checked results with [[statistics]].",
              "Pulled training records via [[sql]] and compared [[machine learning]] against a simple average."],
    },
    "soc": {
        "A": ["Monitored a home lab with [[splunk]] and practiced [[incident response]] playbooks.",
              "Captured traffic with [[wireshark]] to explain [[networking]] behavior in a lab report.",
              "Wrote [[bash]] and [[python]] scripts to parse login records on [[linux]].",
              "Configured [[active directory]] users for a mock company and sent events to [[siem]]."],
        "B": ["Built alert searches in [[splunk]] and documented [[incident response]] steps for a club exercise.",
              "Investigated a capture file in [[wireshark]] during a capture-the-flag event, using [[networking]].",
              "Automated log cleanup with [[bash]] on [[linux]] hosts.",
              "Fed lab events into [[siem]] and wrote [[python]] to enrich alerts."],
    },
    "netsec": {
        "A": ["Set up [[firewalls]] for a lab network and documented [[networking]] choices.",
              "Ran [[nessus]] as part of [[vulnerability assessment]] on a virtual lab.",
              "Completed [[penetration testing]] against a practice range running [[linux]].",
              "Hardened a web server on [[aws]] and reviewed [[cloud computing]] access settings."],
        "B": ["Wrote [[firewalls]] for a small office network and validated them with [[wireshark]].",
              "Led [[vulnerability assessment]] of club laptops using [[nessus]].",
              "Performed [[penetration testing]] in a sandbox and reported fixes for [[networking]] issues.",
              "Locked down storage buckets on [[aws]] following [[cloud computing]] guidance."],
    },
    "finance": {
        "A": ["Built [[financial modeling]] in [[excel]] for a student investment fund.",
              "Handled [[accounting]] for a campus organization and reported results in [[powerpoint]].",
              "Automated a monthly report with [[vba]] and helped with [[budgeting]].",
              "Pulled transaction history with [[sql]] and built a [[power bi]] summary for treasurers."],
        "B": ["Prepared [[financial modeling]] for a case competition and presented it with [[powerpoint]].",
              "Kept the books for a small business using [[accounting]] and tracked [[budgeting]] in [[excel]].",
              "Wrote [[vba]] to speed up reconciliation for a church office.",
              "Built a [[power bi]] report of spending trends sourced from [[sql]]."],
    },
    "operations": {
        "A": ["Ran [[project management]] for a campus food drive and reported progress in [[excel]].",
              "Conducted [[market research]] for a startup idea and summarized it in [[powerpoint]].",
              "Used [[sql]] and [[tableau]] to review delivery delays for a local shop.",
              "Entered purchase orders in [[sap]] during a part-time job and did [[data analysis]] on lead times."],
        "B": ["Used [[project management]] to launch a peer mentoring program and kept a tracker in [[excel]].",
              "Performed [[market research]] on campus coffee demand for a business class.",
              "Built a [[tableau]] view of warehouse throughput using [[sql]].",
              "Practiced order processing in [[sap]] and presented findings in [[powerpoint]] after [[data analysis]]."],
    },
    "mech_design": {
        "A": ["Modeled a bike rack in [[solidworks]] and produced drawings with [[gd&t]].",
              "Ran [[finite element analysis]] in [[ansys]] on a drone arm.",
              "Prototyped a phone stand with [[3d printing]] after drafting it in [[autocad]].",
              "Used [[matlab]] to size springs for a capstone fixture."],
        "B": ["Designed a gearbox housing in [[creo]] and checked it with [[finite element analysis]].",
              "Produced shop drawings with [[gd&t]] from a [[solidworks]] assembly.",
              "Simulated airflow over a heat sink using [[ansys]] and post-processed in [[matlab]].",
              "Built a robot gripper using [[3d printing]]."],
    },
    "manufacturing": {
        "A": ["Applied [[lean manufacturing]] on a student assembly line and tracked results in [[minitab]].",
              "Supported a [[six sigma]] project to cut scrap on a molding press.",
              "Programmed a sorting station with [[plc programming]] in a lab course.",
              "Updated plant layouts in [[autocad]] and fixtures in [[solidworks]]."],
        "B": ["Led [[lean manufacturing]] for a machine shop and used [[project management]] to schedule changes.",
              "Analyzed defect data in [[minitab]] as part of [[six sigma]] coursework.",
              "Built a conveyor demo with [[plc programming]] and parts made by [[3d printing]].",
              "Redrew a work cell in [[autocad]] to improve operator reach."],
    },
    "embedded": {
        "A": ["Wrote [[embedded systems]] code in [[c]] for a weather station using [[microcontrollers]].",
              "Built a motor driver with [[c++]] and documented the [[circuit design]].",
              "Implemented a UART module in [[verilog]] for a digital logic course.",
              "Ran sensor fusion in [[python]] on a [[linux]] single-board computer."],
        "B": ["Developed [[embedded systems]] for a wearable step counter in [[c]].",
              "Programmed [[microcontrollers]] in [[c++]] to drive an LED matrix.",
              "Synthesized a simple processor in [[verilog]] and verified it on an FPGA.",
              "Completed [[circuit design]] for a battery monitor and logged readings with [[python]]."],
    },
    "controls": {
        "A": ["Tuned a motor speed loop in [[simulink]] and validated it in [[matlab]].",
              "Built a test bench in [[labview]] that records voltage and current.",
              "Wrote [[plc programming]] for a mixing tank trainer.",
              "Completed [[pcb design]] for a solar charge controller and its [[circuit design]]."],
        "B": ["Modeled a pendulum controller with [[matlab]] and [[simulink]].",
              "Automated a lab measurement with [[labview]] and [[signal processing]].",
              "Wrote [[plc programming]] for a traffic light trainer and documented the wiring.",
              "Did [[pcb design]] for a sensor shield and firmware in [[c]]."],
    },
}

EXP = {
    "software": {"A": ["Teaching assistant for intro programming; helped students debug [[python]].", "Web assistant for the campus newspaper; updated pages with [[html]]."],
                 "B": ["Peer tutor for data structures in [[java]].", "IT help desk student worker; reset accounts and kept notes in [[git]]."]},
    "data": {"A": ["Research assistant in the economics department; maintained [[excel]] workbooks.", "Student assistant in institutional research using [[sql]]."],
             "B": ["Lab assistant in public health, organizing survey files in [[r]].", "Intern at a county office preparing [[excel]] summaries."]},
    "cyber": {"A": ["Help desk technician supporting [[active directory]] accounts.", "Member of the cyber defense club practicing [[linux]] administration."],
              "B": ["Student network technician at the residence halls, troubleshooting [[networking]].", "Volunteer at a capture-the-flag event writing [[bash]] helpers."]},
    "business": {"A": ["Treasurer of the marketing club managing [[excel]] records.", "Retail shift lead handling [[powerpoint]] briefings for staff."],
                 "B": ["Front office assistant tracking invoices in [[excel]].", "Campus bookstore associate preparing [[powerpoint]] slides for training."]},
    "mechanical": {"A": ["Machine shop monitor helping students with [[solidworks]] files.", "Formula racing team member drafting parts in [[autocad]]."],
                   "B": ["Makerspace assistant running [[3d printing]] jobs.", "Engineering tutor for statics using [[matlab]]."]},
    "electrical": {"A": ["Electronics lab assistant maintaining [[labview]] stations.", "Robotics club member writing [[c]] for sensors."],
                   "B": ["Teaching assistant for circuits lab using [[matlab]].", "Solar car team member writing [[c++]] for the battery system."]},
}

NEG = {"A": "No hands-on experience with [[{k}]] yet, but planning to learn it.",
       "B": "Have not used [[{k}]] in a project so far."}

MAJORS = {"software": ["Computer Science", "Software Engineering"], "data": ["Data Science", "Applied Mathematics", "Economics"],
          "cyber": ["Cybersecurity", "Information Technology"], "business": ["Finance", "Business Administration", "Supply Chain Management"],
          "mechanical": ["Mechanical Engineering", "Industrial Engineering"], "electrical": ["Electrical Engineering", "Computer Engineering"]}
COURSES = {
    "software": [("Data Structures", []), ("Web Programming", []), ("Software Engineering", []), ("Database Systems", []), ("Operating Systems", [])],
    "data": [("Probability", []), ("Database Systems", []), ("Linear Algebra", []), ("Econometrics", []), ("Intro to Data Science", [])],
    "cyber": [("Network Security", []), ("Operating Systems", []), ("Digital Forensics", []), ("Cryptography", []), ("Ethical Hacking", [])],
    "business": [("Corporate Finance", []), ("Managerial Economics", []), ("Operations Management", []), ("Quantitative Methods", []), ("Marketing Principles", [])],
    "mechanical": [("Statics", []), ("Machine Design", []), ("Thermodynamics", []), ("Manufacturing Processes", []), ("Fluid Mechanics", [])],
    "electrical": [("Digital Logic", []), ("Signals and Systems", []), ("Electronics I", []), ("Control Systems", []), ("Computer Architecture", [])],
}

TITLES = {
    "frontend": ["Front-End Developer Intern", "Web UI Engineering Intern", "User Interface Developer Intern"],
    "backend": ["Back-End Software Engineering Intern", "Platform Services Intern", "Software Engineer Intern (Server)"],
    "analytics": ["Data Analyst Intern", "Business Intelligence Intern", "Reporting Analyst Intern"],
    "ml": ["Applied AI Engineering Intern", "Data Science Intern (Modeling)", "AI Research Intern"],
    "soc": ["Security Operations Center Intern", "Cyber Defense Analyst Intern", "Threat Monitoring Intern"],
    "netsec": ["Network Security Intern", "Security Engineering Intern", "Infrastructure Security Intern"],
    "finance": ["Corporate Finance Intern", "Financial Analyst Intern", "FP&A Intern"],
    "operations": ["Business Operations Intern", "Management Consulting Intern", "Supply Chain Analyst Intern"],
    "mech_design": ["Mechanical Design Engineering Intern", "Product Design Engineering Intern", "CAE Analysis Intern"],
    "manufacturing": ["Manufacturing Engineering Intern", "Quality Engineering Intern", "Process Improvement Intern"],
    "embedded": ["Device Software Intern", "Firmware Engineering Intern", "Hardware Design Intern"],
    "controls": ["Controls Engineering Intern", "Power Electronics Intern", "Test and Automation Engineering Intern"],
}
RESP = {
    "frontend": ["Build pages customers use to manage their accounts.", "Turn design mockups into working screens.", "Improve page speed and accessibility."],
    "backend": ["Write services that process orders and payments.", "Improve reliability of internal tools.", "Help design data storage for new features."],
    "analytics": ["Create recurring reports for regional managers.", "Answer business questions with company records.", "Track weekly performance indicators."],
    "ml": ["Prototype predictive features for our product.", "Evaluate model accuracy and fairness.", "Prepare training sets from raw logs."],
    "soc": ["Watch alerts and escalate real threats.", "Write runbooks for common security events.", "Review login activity for unusual behavior."],
    "netsec": ["Review network designs for weaknesses.", "Help test our defenses before attackers do.", "Harden servers and remote access."],
    "finance": ["Support month-end close and forecasting.", "Prepare analysis for leadership reviews.", "Compare actual spending to plan."],
    "operations": ["Map current processes and find delays.", "Support client engagements with research.", "Coordinate cross-team initiatives."],
    "mech_design": ["Design brackets, housings, and fixtures.", "Check parts for strength and fit.", "Prepare drawings for suppliers."],
    "manufacturing": ["Reduce scrap and downtime on the line.", "Support new equipment start-up.", "Lead small improvement projects with operators."],
    "embedded": ["Write software that runs on our sensor products.", "Bring up new boards in the lab.", "Debug timing and memory issues."],
    "controls": ["Develop and test control logic for equipment.", "Build automated test stations.", "Analyze measurements from prototype hardware."],
}
ORGS = ["a regional logistics company", "a health-care technology startup", "a state agency", "a consumer products manufacturer",
        "a credit union", "an engineering consulting firm", "a utility company", "a university research center", "an automotive supplier"]

TOKEN = re.compile(r"\[\[([^\]]+)\]\]")


def render(skill, split, rng, allow_para=True, alias_p=0.60):
    """Pick a surface form for a skill. Returns (text, form)."""
    s = SKILLS[skill]
    para = s["para_dev"] if split == "development" else s["para_test"]
    alias_pool = s["aliases"] + [e for e in s["onet"] if e.lower() != s["label"].lower()]
    r = rng.random()
    if allow_para and para and r < 0.30:
        return rng.choice(para), "paraphrase"
    if alias_pool and r < alias_p:
        return rng.choice(alias_pool), "alias"
    return s["label"], "literal"


def fill(template, split, rng, mentions, allow_para=True, alias_p=0.60):
    def sub(m):
        k = m.group(1)
        text, form = render(k, split, rng, allow_para, alias_p)
        mentions.append({"skill": k, "form": form, "text": text})
        return text
    return TOKEN.sub(sub, template)


def make_resume(i, domain, sub, split, rng, secondary=None, negated=None):
    pool = "A" if split == "development" else "B"
    mentions, lines = [], [f"Resume {i:03d}"]
    if rng.random() < 0.7:
        lines.append("Objective: " + OBJ[sub][pool])
    major = rng.choice(MAJORS[domain])
    courses = [c for c, _ in rng.sample(COURSES[domain], 3)]
    lines.append(f"Education: B.S. {major}, State University, expected {rng.choice([2027, 2028])}. "
                 f"Coursework: {', '.join(courses)}.")
    projs = rng.sample(PROJ[sub][pool], 2)
    if secondary:
        projs.append(rng.choice(PROJ[secondary][pool]))
    lines.append("Projects:")
    lines += ["- " + fill(p, split, rng, mentions) for p in projs]
    lines.append("Experience: " + fill(rng.choice(EXP[domain][pool]), split, rng, mentions))
    if rng.random() < 0.65:
        extra = rng.sample(SUB_SKILLS[sub], 3)
        lines.append("Skills: " + ", ".join(fill(f"[[{k}]]", split, rng, mentions, allow_para=False) for k in extra) + ".")
    neg_rec = []
    if negated:
        held = {m["skill"] for m in mentions}
        options = [k for k in SUB_SKILLS[sub] if k not in held]
        if options:
            k = rng.choice(options)
            neg_mentions = []
            lines.append(fill(NEG[pool].format(k=k), split, rng, neg_mentions, allow_para=False))
            neg_rec = [k]
    text = "\n".join(lines)
    skills = sorted({m["skill"] for m in mentions})
    return {"id": f"R{i:03d}", "domain": domain, "target_subrole": sub, "secondary_domain": SUB2DOM.get(secondary),
            "split": split, "text": text, "expected_skills": skills, "negated_skills": neg_rec, "mentions": mentions,
            "source": "synthetic resume generated for COMP 365 Team 4; no real person",
            "label_method": "skills = mentions written by the generator; relevance = fixed target-role rubric"}


def make_posting(j, sub, k, rng):
    domain = SUB2DOM[sub]
    req = rng.sample(SUB_SKILLS[sub], 5)
    pref = rng.sample([s for s in SUB_SKILLS[sub] if s not in req], 1)
    mentions = []
    def r(keys):
        return ", ".join(fill(f"[[{x}]]", "development", rng, mentions, allow_para=False, alias_p=0.25) for x in keys)
    title = TITLES[sub][k]
    text = (f"{title} at {rng.choice(ORGS)}.\n"
            f"What you will do: {' '.join(rng.sample(RESP[sub], 2))}\n"
            f"Required: {r(req)}.\nNice to have: {r(pref)}.\n"
            "Open to sophomores and juniors. Paid, 10-12 weeks.")
    return {"id": f"J{j:03d}", "domain": domain, "subrole": sub, "title": title, "text": text,
            "required_skills": sorted(req), "preferred_skills": sorted(pref),
            "source": "synthetic mock posting; not an employer or current vacancy"}


def grade(resume, posting):
    if posting["subrole"] == resume["target_subrole"]:
        return 3
    if posting["domain"] == resume["domain"]:
        return 2
    if posting["domain"] == resume["secondary_domain"] or posting["domain"] in ADJACENT[resume["domain"]]:
        return 1
    return 0


def validate():
    """Sentence frames must not contain unlabeled skill terms; paraphrases must be invisible to keywords."""
    problems = []
    frames = [t for d in PROJ.values() for p in d.values() for t in p] + \
             [t for d in EXP.values() for p in d.values() for t in p] + \
             [t for d in OBJ.values() for t in d.values()] + [x for v in RESP.values() for x in v] + \
             [c for v in COURSES.values() for c, _ in v] + [t for v in TITLES.values() for t in v] + ORGS + [m for v in MAJORS.values() for m in v] + \
             [NEG["A"].replace("[[{k}]]", ""), NEG["B"].replace("[[{k}]]", "")]
    for f in frames:
        hit = extract_keywords(TOKEN.sub(" ", f), "aliases")
        if hit:
            problems.append(f"frame mentions {sorted(hit)}: {f}")
    for k, s in SKILLS.items():
        for p in s["para_dev"] + s["para_test"]:
            hit = extract_keywords(p, "aliases")
            if hit:
                problems.append(f"paraphrase of {k} visible to keywords {sorted(hit)}: {p}")
    return problems


def main():
    problems = validate()
    if problems:
        print("\n".join(problems))
        raise SystemExit(f"{len(problems)} validation problems")
    rng = random.Random(SEED)
    resumes, i = [], 1
    for domain, subs in DOMAINS.items():
        others = [s for s in SUB_SKILLS if SUB2DOM[s] in ADJACENT[domain]]
        for n in range(10):
            split = "development" if n < 6 else "test"
            sub = subs[n % 2]
            secondary = rng.choice(others) if n in (2, 7) else None
            negated = n in (1, 4, 8)
            resumes.append(make_resume(i, domain, sub, split, rng, secondary, negated))
            i += 1
    postings, j = [], 1
    for sub in SUB_SKILLS:
        for k in range(3):
            postings.append(make_posting(j, sub, k, rng))
            j += 1
    rel = {r["id"]: {p["id"]: grade(r, p) for p in postings} for r in resumes}
    data = ROOT / "data"
    (data / "resumes.json").write_text(json.dumps(resumes, indent=1))
    (data / "postings.json").write_text(json.dumps(postings, indent=1))
    (data / "relevance.json").write_text(json.dumps(rel, indent=1))
    texts = {r["text"] for r in resumes}
    forms = {}
    for r in resumes:
        for m in r["mentions"]:
            forms[m["form"]] = forms.get(m["form"], 0) + 1
    print(f"{len(resumes)} resumes ({len(texts)} unique), {len(postings)} postings; mention forms {forms}")


if __name__ == "__main__":
    main()
