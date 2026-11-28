"""Hand-authored skill specification for the Internship Match Tool (Checkpoint 2+).

Each canonical skill lists:
  onet     - exact O*NET 30.0 Technology Skills "Example" names that refer to it (verified by build_vocabulary.py)
  aliases  - team-curated alternative spellings the alias matcher may recognize
  para_dev / para_test - paraphrases that are NOT in the vocabulary. They are used only by the data
             generator to write resumes, so keyword methods cannot see them. Dev resumes use para_dev,
             test resumes use para_test, so nothing tuned on dev sees the test wording.
  case     - True means match case-sensitively (single letters such as C and R, or React vs "react to").
"""

SKILLS = {
    # ---------------- programming / software ----------------
    "python": dict(label="Python", onet=["Python"], aliases=["Python3"], para_dev=[], para_test=[]),
    "java": dict(label="Java", onet=["Oracle Java"], aliases=[], para_dev=[], para_test=[]),
    "javascript": dict(label="JavaScript", onet=["JavaScript"], aliases=["JS", "ECMAScript"], para_dev=[], para_test=[]),
    "typescript": dict(label="TypeScript", onet=["TypeScript"], aliases=[], para_dev=[], para_test=[]),
    "react": dict(label="React", onet=["React"], aliases=["React.js", "ReactJS"], case=True, para_dev=[], para_test=[]),
    "node.js": dict(label="Node.js", onet=["Node.js"], aliases=["NodeJS", "Express.js"], para_dev=[], para_test=[]),
    "html": dict(label="HTML", onet=["Hypertext markup language HTML"], aliases=["HTML5"], para_dev=[], para_test=[]),
    "css": dict(label="CSS", onet=["Cascading style sheets CSS"], aliases=["CSS3", "Sass"], para_dev=[], para_test=[]),
    "sql": dict(label="SQL", onet=["Structured query language SQL"], aliases=["PostgreSQL", "MySQL", "T-SQL"], para_dev=["relational database queries"], para_test=["queried tables with joins and aggregations"]),
    "git": dict(label="Git", onet=["Git", "GitHub"], aliases=["version control"], para_dev=["tracked code changes with branches and pull requests"], para_test=["managed code history with commits and merges"]),
    "rest api": dict(label="REST API", onet=[], aliases=["RESTful", "REST APIs", "web APIs"], para_dev=["HTTP endpoints"], para_test=["web service endpoints returning JSON"]),
    "docker": dict(label="Docker", onet=["Docker"], aliases=["containerization"], para_dev=["packaged the service into portable containers"], para_test=["shipped the app as a container image"]),
    "aws": dict(label="AWS", onet=["Amazon Web Services AWS software"], aliases=["Amazon Web Services", "EC2", "Amazon S3"], para_dev=[], para_test=[]),
    "linux": dict(label="Linux", onet=["Linux", "UNIX"], aliases=["Ubuntu", "Unix"], para_dev=[], para_test=[]),
    "unit testing": dict(label="unit testing", onet=["JUnit"], aliases=["unit tests", "pytest", "JUnit"], para_dev=["automated tests for each function"], para_test=["test cases that check individual modules"]),
    "object-oriented programming": dict(label="object-oriented programming", onet=[], aliases=["OOP", "object-oriented design"], para_dev=["classes, inheritance, and interfaces"], para_test=["encapsulated logic in reusable classes"]),
    "figma": dict(label="Figma", onet=["Figma"], aliases=["FigJam"], para_dev=[], para_test=[]),
    "c": dict(label="C", onet=["C"], aliases=["ANSI C"], case=True, para_dev=[], para_test=[]),
    "c++": dict(label="C++", onet=["C++"], aliases=["CPP"], para_dev=[], para_test=[]),
    # ---------------- data ----------------
    "excel": dict(label="Excel", onet=["Microsoft Excel"], aliases=["spreadsheets", "pivot tables"], para_dev=[], para_test=[]),
    "tableau": dict(label="Tableau", onet=["Tableau"], aliases=[], para_dev=[], para_test=[]),
    "power bi": dict(label="Power BI", onet=["Microsoft Power BI"], aliases=["PowerBI"], para_dev=[], para_test=[]),
    "r": dict(label="R", onet=["R"], aliases=["RStudio", "tidyverse"], case=True, para_dev=[], para_test=[]),
    "statistics": dict(label="statistics", onet=[], aliases=["statistical analysis", "regression analysis"], para_dev=["hypothesis tests and regression models"], para_test=["significance tests and confidence intervals"]),
    "data visualization": dict(label="data visualization", onet=[], aliases=["data viz", "data visualisation"], para_dev=["charts that summarize trends"], para_test=["visual summaries of key metrics"]),
    "data analysis": dict(label="data analysis", onet=[], aliases=["data analytics", "analyzing data"], para_dev=["analyzed large datasets to find trends"], para_test=["examined survey records to uncover patterns"]),
    "machine learning": dict(label="machine learning", onet=[], aliases=["ML", "predictive modeling"], case_aliases=["ML"], para_dev=["trained a classification model"], para_test=["fit a supervised model that predicts outcomes from historical records"]),
    "pytorch": dict(label="PyTorch", onet=["PyTorch"], aliases=[], para_dev=[], para_test=[]),
    "scikit-learn": dict(label="scikit-learn", onet=["Scikit-learn"], aliases=["sklearn"], para_dev=[], para_test=[]),
    "pandas": dict(label="pandas", onet=["pandas"], aliases=["DataFrames"], para_dev=[], para_test=[]),
    "jupyter": dict(label="Jupyter", onet=["Jupyter Notebook"], aliases=["JupyterLab"], para_dev=[], para_test=[]),
    # ---------------- cybersecurity ----------------
    "siem": dict(label="SIEM", onet=[], aliases=["security information and event management"], para_dev=["centralized log monitoring platform"], para_test=["security event correlation console"]),
    "splunk": dict(label="Splunk", onet=["Splunk Enterprise"], aliases=[], para_dev=[], para_test=[]),
    "incident response": dict(label="incident response", onet=[], aliases=["incident handling"], para_dev=["triaged security alerts and contained compromised hosts"], para_test=["investigated suspicious activity and coordinated containment"]),
    "wireshark": dict(label="Wireshark", onet=["Wireshark"], aliases=["tshark"], para_dev=[], para_test=[]),
    "networking": dict(label="networking", onet=[], aliases=["computer networking", "TCP/IP", "network protocols"], para_dev=["subnetting and routing tables"], para_test=["configured switches, VLANs, and IP addressing"]),
    "bash": dict(label="Bash", onet=["Bash", "Shell script"], aliases=["shell scripting", "shell scripts"], para_dev=[], para_test=[]),
    "active directory": dict(label="Active Directory", onet=["Microsoft Active Directory"], aliases=["Entra ID"], para_dev=[], para_test=[]),
    "firewalls": dict(label="firewalls", onet=[], aliases=["firewall", "firewall rules"], para_dev=["packet-filtering rules on network gateways"], para_test=["access-control rules on the perimeter gateway"]),
    "vulnerability assessment": dict(label="vulnerability assessment", onet=[], aliases=["vulnerability scanning", "vulnerability management"], para_dev=["scanned hosts for known weaknesses"], para_test=["identified unpatched software and ranked security weaknesses"]),
    "penetration testing": dict(label="penetration testing", onet=["Metasploit"], aliases=["pen testing", "pentesting", "Metasploit"], para_dev=["ethical hacking exercises"], para_test=["simulated attacks against a lab web application"]),
    "nessus": dict(label="Nessus", onet=["Tenable Nessus"], aliases=[], para_dev=[], para_test=[]),
    "cloud computing": dict(label="cloud computing", onet=[], aliases=["cloud platforms", "cloud services"], para_dev=["deployed services on hosted infrastructure"], para_test=["provisioned virtual servers from a public provider"]),
    # ---------------- business / finance ----------------
    "financial modeling": dict(label="financial modeling", onet=[], aliases=["financial models", "financial modelling"], para_dev=["three-statement projections"], para_test=["discounted cash flow valuation"]),
    "accounting": dict(label="accounting", onet=["Intuit QuickBooks"], aliases=["bookkeeping", "QuickBooks", "GAAP"], para_dev=["journal entries and reconciliations"], para_test=["recorded ledger transactions and prepared trial balances"]),
    "vba": dict(label="VBA", onet=["Microsoft Visual Basic for Applications VBA"], aliases=["Visual Basic for Applications", "Excel macros"], para_dev=[], para_test=[]),
    "powerpoint": dict(label="PowerPoint", onet=["Microsoft PowerPoint"], aliases=["slide decks"], para_dev=[], para_test=[]),
    "budgeting": dict(label="budgeting", onet=[], aliases=["budget planning", "budget forecasting"], para_dev=["planned departmental spending"], para_test=["forecasted expenses against allocated funds"]),
    "project management": dict(label="project management", onet=["Microsoft Project"], aliases=["project planning", "PMP"], para_dev=["coordinated timelines and deliverables for a team"], para_test=["led scheduling and milestone tracking"]),
    "sap": dict(label="SAP", onet=["SAP software"], aliases=["SAP ERP", "S/4HANA"], case=True, para_dev=[], para_test=[]),
    "market research": dict(label="market research", onet=[], aliases=["market analysis", "competitive analysis"], para_dev=["surveyed customers about preferences"], para_test=["studied competitor pricing and consumer demand"]),
    # ---------------- mechanical / manufacturing ----------------
    "solidworks": dict(label="SolidWorks", onet=["Dassault Systemes SolidWorks"], aliases=[], para_dev=[], para_test=[]),
    "autocad": dict(label="AutoCAD", onet=["Autodesk AutoCAD"], aliases=["AutoCAD Mechanical"], para_dev=[], para_test=[]),
    "gd&t": dict(label="GD&T", onet=[], aliases=["geometric dimensioning and tolerancing"], para_dev=["tolerance callouts on engineering drawings"], para_test=["specified datums and feature control frames"]),
    "finite element analysis": dict(label="finite element analysis", onet=[], aliases=["FEA", "stress analysis"], para_dev=["stress simulation of a bracket"], para_test=["meshed the part and simulated loads"]),
    "ansys": dict(label="ANSYS", onet=["ANSYS simulation software", "Ansys Fluent"], aliases=["Ansys Workbench"], para_dev=[], para_test=[]),
    "matlab": dict(label="MATLAB", onet=["The MathWorks MATLAB"], aliases=[], para_dev=[], para_test=[]),
    "3d printing": dict(label="3D printing", onet=[], aliases=["additive manufacturing", "3-D printing"], para_dev=["rapid prototyping with layer-by-layer fabrication"], para_test=["printed prototype parts on an FDM machine"]),
    "creo": dict(label="Creo", onet=["PTC Creo Parametric"], aliases=["Pro/ENGINEER"], para_dev=[], para_test=[]),
    "lean manufacturing": dict(label="lean manufacturing", onet=[], aliases=["lean principles", "5S"], para_dev=["waste reduction and value stream mapping"], para_test=["kaizen events to cut cycle time"]),
    "six sigma": dict(label="Six Sigma", onet=[], aliases=["Green Belt"], para_dev=["DMAIC process improvement"], para_test=["reduced process variation using control charts"]),
    "minitab": dict(label="Minitab", onet=["Minitab"], aliases=[], para_dev=[], para_test=[]),
    "plc programming": dict(label="PLC programming", onet=[], aliases=["PLC", "PLCs", "programmable logic controllers"], para_dev=["ladder logic for automated conveyors"], para_test=["programmed industrial controllers for a packaging line"]),
    # ---------------- electrical / embedded ----------------
    "embedded systems": dict(label="embedded systems", onet=[], aliases=["firmware development", "embedded software"], para_dev=["firmware for a sensor board"], para_test=["low-level code running on a custom hardware device"]),
    "microcontrollers": dict(label="microcontrollers", onet=[], aliases=["microcontroller", "Arduino", "STM32"], para_dev=["single-chip computers"], para_test=["programmed an ATmega chip"]),
    "verilog": dict(label="Verilog", onet=["Verilog"], aliases=["SystemVerilog", "VHDL"], para_dev=[], para_test=[]),
    "circuit design": dict(label="circuit design", onet=[], aliases=["circuit analysis", "schematic design"], para_dev=["designed analog amplifier stages"], para_test=["laid out schematics for a power regulator"]),
    "pcb design": dict(label="PCB design", onet=["Altium Designer"], aliases=["PCB layout", "printed circuit board", "Altium Designer", "KiCad"], para_dev=["board layout and trace routing"], para_test=["designed a two-layer board for fabrication"]),
    "simulink": dict(label="Simulink", onet=["MathWorks Simulink"], aliases=[], para_dev=[], para_test=[]),
    "labview": dict(label="LabVIEW", onet=["National Instruments LabVIEW"], aliases=["NI LabVIEW"], para_dev=[], para_test=[]),
    "signal processing": dict(label="signal processing", onet=[], aliases=["DSP", "digital signal processing"], para_dev=["filtered noisy sensor waveforms"], para_test=["applied FFT-based filtering to audio"]),
}

# ESCO skill titles chosen by hand from ESCO API search results. build_vocabulary.py resolves each
# title to its ESCO URI and adds the ESCO preferred label + short alternative labels as aliases.
ESCO_TITLES = {
    "machine learning": "utilise machine learning",
    "statistics": "statistics",
    "data visualization": "deliver visual presentation of data",
    "data analysis": "perform data analysis",
    "unit testing": "perform software unit testing",
    "vulnerability assessment": "perform security vulnerability assessments",
    "firewalls": "implement a firewall",
    "accounting": "accounting",
    "project management": "project management",
    "market research": "market research",
    "budgeting": "budgetary principles",
    "gd&t": "interpret geometric dimensions and tolerances",
    "lean manufacturing": "continuous improvement philosophies",
    "circuit design": "design circuits using CAD",
    "pcb design": "design circuit boards",
    "embedded systems": "embedded systems",
    "plc programming": "programmable logic controller",
    "object-oriented programming": "use object-oriented programming",
    "cloud computing": "cloud technologies",
    "signal processing": "signal processing",
}

# O*NET occupations used for "in-demand" hints and domain grounding
OCCUPATIONS = {
    "software": ["15-1252.00", "15-1254.00"],
    "data": ["15-2051.00", "15-2051.01"],
    "cyber": ["15-1212.00", "15-1244.00"],
    "business": ["13-2051.00", "13-1111.00"],
    "mechanical": ["17-2141.00", "17-2112.00"],
    "electrical": ["17-2071.00", "17-2061.00"],
}
