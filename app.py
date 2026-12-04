#!/usr/bin/env python3
"""
Ethics Readiness Levels Tool - Version 0.2-dev
A four-level, iterative method to track how ethical reflection is implemented 
in the design of AI systems.

** DEVELOPMENT VERSION - NOT FOR PRODUCTION USE **

Based on the research paper: "Ethics Readiness of Artificial Intelligence: 
A Practical Evaluation Method" (under review)

Authors: Laurynas Adomaitis (RISE), Vincent Israel-Jost (CEA-Saclay/Larsim), 
         Alexei Grinbaum (CEA-Saclay/Larsim)

Implementation & Hosting: RISE (Research Institutes of Sweden)
Funding: AIOLIA project (EU Grant 101187937) & MultiRATE EU Horizon project (Grant 101073929)

Created: 20/06/2023
Updated: 20/10/2025 - Version 0.1 Release
"""

import os
import time
import sqlite3
import json
import requests
from flask import Flask, jsonify, request, session, render_template, send_file

# Try to import visualization libraries
try:
    import plotly.graph_objects as go
    import plotly.utils
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False
    print("⚠️  Warning: Plotly not available. Real-time graphs will be disabled.")
    print("   To enable real-time graphs, install plotly: pip install plotly")

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'lperl-local-secret-key-change-in-production')
DATABASE = 'lperl_local.sqlite'
AIOLIA_OVERRIDES_FILE = 'aiolia_pairings_overrides.json'
_assets = '/Users/laurynasadomaitis/.cursor/projects/Users-laurynasadomaitis-Downloads-erl-tool/assets'
AIOLIA_LOGO_PATH = os.path.join(_assets, 'image-f0b7f3b3-5cdc-458a-9246-82244fc1d956.png')
MULTIRATE_LOGO_PATH = os.path.join(_assets, 'image-2b5b7c9d-8a8f-4093-9eca-90350e88f158.png')
SOPRANO_LOGO_PATH = os.path.join(_assets, 'image-f7dcf37b-8aca-4fba-a834-eb4e7e0353a7.png')

# AIOLIA Portfolio of Measures to Implement AI Ethics Requirements (ALTAI), MS01-MS119.
# Each entry is (type, text); the measure ID is its position + 1, so ID 3 is MS03.
# Type is TECH (technical), ORG (organisational) or BOTH.
AIOLIA_MEASURES = [
    ("TECH", "The AI system has built-in features that support human oversight and control for decision-making in critical areas"),  # MS01
    ("ORG", "The organisation has defined a clear policy on high-risk or sensitive decisions that must involve human judgment"),  # MS02
    ("TECH", "Automated decisions can be paused, overridden, or reversed by humans"),  # MS03
    ("ORG", "Human oversight involves active review, validation, or challenge of system outputs"),  # MS04
    ("ORG", "Oversight responsibilities are clearly defined and embedded into workflow"),  # MS05
    ("TECH", "AI-assisted oversight is implemented when human capacity to perform meaningful oversight reaches its limits"),  # MS06
    ("TECH", "Capabilities of AI oversight system are benchmarked and documented"),  # MS07
    ("BOTH", "Predefined thresholds trigger automated intervention, human escalation, or system interruption when specified risks, failures, or anomalous behaviour are detected"),  # MS08
    ("BOTH", "Controversial or morally ambiguous situations are referred to humans for decision making"),  # MS09
    ("TECH", "When an AI system makes decisions with a high level of autonomy, it ensures that the decision stays within the scope or mandate defined by the provider or the user"),  # MS10
    ("ORG", "The organisation has clearly defined what types of content, behaviour, or expression are restricted for AI use and why"),  # MS11
    ("TECH", "AI system’s features and behaviours are aligned with its intended use and foreseen limitations"),  # MS12
    ("ORG", "The scope of restrictions is documented and publicly communicated insofar as it is required by the existing regulation"),  # MS13
    ("BOTH", "Restrictions are explained to users in a clear and accessible way"),  # MS14
    ("BOTH", "The organisation monitors patterns of restriction to detect systemic censorship or bias"),  # MS15
    ("ORG", "Moderation policies are periodically reviewed to ensure that they remain relevant and effective"),  # MS16
    ("ORG", "Moderation policies take contextual and cultural factors into account"),  # MS17
    ("ORG", "The organisation has put in place a mechanism for users to report, question, or contest restrictions or moderation decisions"),  # MS18
    ("TECH", "When manipulation risks may arise, AI outputs and human-machine interactions are logged and documented"),  # MS19
    ("BOTH", "Human oversight exists to review AI outputs for manipulative effects in sensitive or high-impact contexts"),  # MS20
    ("ORG", "Risk analysis considers psychological, emotional, and behavioural influences on users, not only user information or technical AI performance"),  # MS21
    ("BOTH", "Attention has been given during design to asymmetries of power, knowledge, or vulnerability between humans and the AI system"),  # MS22
    ("ORG", "The organisation defines context-specific criteria distinguishing legitimate behavioural influence from unacceptable manipulation and monitors interactions against these criteria"),  # MS23
    ("TECH", "Techniques that steer user behaviour through deception, coercion or exploitation are identified and prevented"),  # MS24
    ("TECH", "Outputs are framed to support human reflection and to avoid immediate reaction, rather than pressure or exploit cognitive bias"),  # MS25
    ("TECH", "Personalisation of AI interaction strategies that exploits user vulnerabilities is prevented"),  # MS26
    ("BOTH", "The organisation addresses, in a specific operational context, unacceptable manipulative practices through corrective actions, design changes, or restrictions on AI use"),  # MS27
    ("TECH", "AI system encourages users to make meaningful choices among relevant alternatives"),  # MS28
    ("ORG", "The organisation assesses whether users experience human-machine interaction as coercive or misleading"),  # MS29
    ("ORG", "User feedback and complaints related to perceived manipulation are systematically collected and reviewed"),  # MS30
    ("BOTH", "Users are informed when system outputs are intended to influence decisions or behaviours"),  # MS31
    ("TECH", "The AI system is designed to ensure that users are informed at appropriately defined time intervals or checkpoints that they are interacting with an AI system"),  # MS32
    ("TECH", "AI systems display confidence scores or uncertainty metrics for AI-generated suggestions"),  # MS33
    ("TECH", "Design is modular and layered to introduce system redundancy"),  # MS34
    ("BOTH", "Potential failure modes in components, data and algorithms are identified, and associated risks are assessed and mitigated"),  # MS35
    ("TECH", "AI outputs and system configurations are logged in a way that allows for external reconstruction of decision making"),  # MS36
    ("TECH", "Data is traceable via dataset source, pre-processing, labelling, and version control"),  # MS37
    ("TECH", "AI safety assessment is used to automatically classify content into safety categories (tiers of risks, harms) at scale"),  # MS38
    ("ORG", "Safety categories are developed and reviewed collaboratively by technical and legal teams"),  # MS39
    ("ORG", "Safety criteria and categories (risks, harms) are clearly defined, and content falling within prohibited categories is filtered out"),  # MS40
    ("ORG", "Safety criteria are continuously assessed and updated against emerging patterns"),  # MS41
    ("TECH", "Training data and model behaviour are steered or limited to safe domains"),  # MS42
    ("TECH", "Measures are in place to prevent misuse and attempts to circumvent safeguards"),  # MS43
    ("TECH", "Vulnerable users are identified, including via analysis of user behaviour and interaction patterns across multiple sessions"),  # MS44
    ("TECH", "Additional safety measures are implemented for vulnerable users (e.g., indicators of acute personal crisis that trigger escalation to a support service)"),  # MS45
    ("TECH", "A progressive escalation process is implemented from highlighting prohibited content to warning and user ban"),  # MS46
    ("ORG", "Human moderators are involved in decision-making on high-risk content and user bans"),  # MS47
    ("ORG", "Human moderators receive regular training on representative examples and data"),  # MS48
    ("BOTH", "The organisation has implemented monitoring and checks against moderators’ bias and over-reliance"),  # MS49
    ("ORG", "The organisation implements a policy to protect moderators’ well-being"),  # MS50
    ("ORG", "The organisation promotes a safety-first culture"),  # MS51
    ("BOTH", "The organisation embeds safety and traceability measures throughout development, deployment, and operation of AI systems"),  # MS52
    ("ORG", "The organisation conducts independent audits of safety policies"),  # MS53
    ("ORG", "Within existing regulatory limits, the organisation publicly discloses anonymised statistics on high-risk behaviour and significant safety risks"),  # MS54
    ("ORG", "The organisation clearly defines and documents the purpose of personal data processing"),  # MS55
    ("ORG", "Individuals are informed in clear and accessible language about personal data collection and use"),  # MS56
    ("ORG", "Consent procedures are adapted to context to ensure informed and meaningful choice"),  # MS57
    ("ORG", "Limitations of informed consent during AI use are assessed and documented"),  # MS58
    ("BOTH", "Only data necessary for the stated purpose is collected and processed"),  # MS59
    ("TECH", "Technical measures are in place to protect data from unauthorised access, loss, or misuse"),  # MS60
    ("ORG", "Data retention periods are defined and enforced"),  # MS61
    ("ORG", "Sensitive data is subject to appropriate additional safeguards"),  # MS62
    ("ORG", "Data subjects can refuse or withdraw consent without penalty"),  # MS63
    ("ORG", "Clear and accessible processes exist for individuals to exercise their data protection rights (e.g., access, correction, deletion), including easy access to contact information for the data controller"),  # MS64
    ("ORG", "Data processing is documented to support accountability and audits"),  # MS65
    ("ORG", "Data protection practices are reviewed following incidents, complaints, or regulatory changes"),  # MS66
    ("ORG", "The organisation clearly communicates the intended purpose, scope, and use of the AI system to relevant stakeholders"),  # MS67
    ("ORG", "The organisation clearly communicates how the AI system may affect individuals or groups"),  # MS68
    ("BOTH", "The organisation monitors departures from the AI system’s intended purpose and scope of use and informs relevant stakeholders"),  # MS69
    ("ORG", "Users are informed that their interaction is monitored and/or controlled by AI systems"),  # MS70
    ("ORG", "Information about AI system functioning, capabilities, limitations, and safeguards is accessible to all relevant stakeholders to the degree needed and possible"),  # MS71
    ("ORG", "Communication channels and formats are adapted to different roles, languages, digital literacy, and accessibility needs"),  # MS72
    ("TECH", "Additional interaction safeguards beyond disclosure are implemented when user manipulation or psychological, emotional, and behavioural influences may arise"),  # MS73
    ("ORG", "The organisation has a culture of considering non-standard design measures beyond user information (e.g., disrupting user experience or gamifying user interaction)"),  # MS74
    ("TECH", "Explanations are relevant and address the main factors influencing the output or decision, at a level appropriate to the audience, context and consequences"),  # MS75
    ("BOTH", "The organisation evaluates whether information provided to users produces adequate understanding, including key behavioural factors, limitations, and uncertainties in their interaction with AI system"),  # MS76
    ("ORG", "Information and explanations provided about AI-supported decisions are sufficient to support meaningful review, justification, or contestation"),  # MS77
    ("TECH", "Data used to design, train or configure the AI system is assessed alongside relevant fairness metrics for representativeness across relevant groups and contexts"),  # MS78
    ("TECH", "Data audits are used to detect underrepresented cases (edge scenarios, rare hazards)"),  # MS79
    ("ORG", "The organisation considers diversity criteria and their intersection across roles, locations, languages, or cultural characteristics"),  # MS80
    ("ORG", "The organisation considers multiple stakeholder perspectives on fairness during AI system design"),  # MS81
    ("ORG", "The organisation clearly communicates limitations on data diversity and fairness"),  # MS82
    ("TECH", "Sensitivity analysis is used to check fairness across different inputs"),  # MS83
    ("TECH", "AI decisions are assessed for consistency to ensure that comparable cases receive comparable outcomes"),  # MS84
    ("BOTH", "AI outputs are reviewed for unintended disparate impacts"),  # MS85
    ("ORG", "The organisation conducts appropriate fairness checks to assess and prevent unfair or stigmatising profiling"),  # MS86
    ("TECH", "AI outputs are monitored for emerging bias over time, using context-appropriate fairness indicators"),  # MS87
    ("BOTH", "Bias identification triggers corrective action (e.g., adjustment to data or organisational practices)"),  # MS88
    ("ORG", "The organisation conducts focus groups (e.g., ‘disagreement analysis’ sessions) to identify the sources of unfairness or bias"),  # MS89
    ("ORG", "Mechanisms exist for users to challenge outcomes perceived as unfair or discriminatory"),  # MS90
    ("TECH", "AI system detects contexts indicating potential tension between AI agents / users or potential social conflict"),  # MS91
    ("TECH", "AI system detects and avoids AI-generated content that may reduce individual or societal well-being, such as fake news, disinformation, or misinformation"),  # MS92
    ("TECH", "AI system detects and discourages user behaviour that may reduce individual or societal well-being, such as violent actions or polarised opinions"),  # MS93
    ("ORG", "The organisation collects and audits user reports on well-being impacts"),  # MS94
    ("TECH", "AI system avoids interactional extremes that may cause undue influence on human behaviour (e.g. sycophancy or exaggeration)"),  # MS95
    ("BOTH", "In clearly defined contexts, AI system promotes friction-by-design in human-machine interaction (e.g., realistic conversations where the AI system may contradict the user)"),  # MS96
    ("BOTH", "AI system applies behavioural nudging only in documented and auditable contexts with specified trigger thresholds and objectives"),  # MS97
    ("ORG", "The organisation has a policy and procedures for monitoring, assessing, and addressing unforeseen impacts of the AI system on individual and societal well-being"),  # MS98
    ("ORG", "The organisation has defined clear boundaries and guidance for intended use of AI system, including when AI outputs should be questioned, verified, or supplemented with human input"),  # MS99
    ("TECH", "AI system detects indicators of excessive psychological or emotional dependence and activates safeguards to limit over-reliance"),  # MS100
    ("TECH", "AI system identifies high-impact decision points in the professional workflow and enforces human participation in decision-making"),  # MS101
    ("ORG", "The organisation explicitly discourages treating AI outputs as definitive or infallible"),  # MS102
    ("TECH", "AI interface discourages automatic or hasty user reaction (e.g., default approvals without human review)"),  # MS103
    ("TECH", "AI system does not penalise users for rejecting, ignoring, or questioning AI suggestions"),  # MS104
    ("ORG", "Training exists to support users in understanding AI capabilities and limitations, as well as related human capabilities and limitations"),  # MS105
    ("ORG", "The organisation periodically reassesses reliance patterns as systems evolve or scale"),  # MS106
    ("ORG", "Responsibility for AI outputs is explicitly defined and documented (e.g., ownership of decisions, approvals, and incident response)"),  # MS107
    ("ORG", "Responsibility for monitoring harm indicators and responding to them is explicitly assigned"),  # MS108
    ("ORG", "Responsibilities at operational, managerial and governance levels are defined to provide effective resolution of conflicts and tensions"),  # MS109
    ("ORG", "An escalation procedure is defined with the organisation’s hierarchy for resolving unclear or disputed responsibility assignments"),  # MS110
    ("ORG", "“No gaps”: responsibility assignments are maintained across system updates, handover, or organisational changes"),  # MS111
    ("ORG", "Responsibility assignments are integrated into validation, governance, and risk management processes"),  # MS112
    ("ORG", "Auditable Standard Operating Procedures exist for AI design and validation"),  # MS113
    ("ORG", "Changes to models, data or AI system are documented and traceable"),  # MS114
    ("BOTH", "Records are sufficient to support internal reviews, external audits, or regulatory scrutiny"),  # MS115
    ("BOTH", "Audit findings are translated into corrective design action"),  # MS116
    ("ORG", "Lessons from incidents, errors, or near-misses are systematically used to improve AI design and governance processes"),  # MS117
    ("ORG", "Accountability assignments are periodically reviewed to remain aligned with legal obligations"),  # MS118
    ("ORG", "Reflexive governance ensures that accountability mechanisms evolve at an appropriate pace as technologies, contexts, risks, or societal expectations change"),  # MS119
]

# ALTAI requirement each measure belongs to, as (first ID, last ID, requirement).
AIOLIA_REQUIREMENTS = [
    (1, 18, "1a Oversight"),
    (19, 32, "1b Human Autonomy and Agency"),
    (33, 37, "2a Robustness and Reliability"),
    (38, 54, "2b Human safety and non-maleficence"),
    (55, 66, "3 Privacy and Data Governance"),
    (67, 77, "4 Transparency"),
    (78, 90, "5 Diversity, Non-discrimination, and Fairness"),
    (91, 98, "6a Individual and Societal well-being"),
    (99, 106, "6b Limit Over-reliance and Deskilling"),
    (107, 119, "7 Accountability"),
]

AIOLIA_TECHNICAL_MEASURES = [text for _, text in AIOLIA_MEASURES]


def aiolia_measure_code(measure_id):
    """Portfolio code for a measure ID, e.g. 3 -> 'MS03'."""
    return f'MS{int(measure_id):02d}'


def aiolia_requirement(measure_id):
    """ALTAI requirement label for a measure ID."""
    for first, last, label in AIOLIA_REQUIREMENTS:
        if first <= measure_id <= last:
            return label
    return None


def aiolia_measure_entry(measure_id):
    """Measure details as sent to the browser."""
    measure_type, text = AIOLIA_MEASURES[measure_id - 1]
    return {
        'id': measure_id,
        'code': aiolia_measure_code(measure_id),
        'type': measure_type,
        'requirement': aiolia_requirement(measure_id),
        'text': text
    }

AIOLIA_MEASURE_MAP = {}


def indicator_sort_key(indicator_number):
    """Natural sort key for hierarchical indicator numbers like 10.1.2."""
    return tuple(int(part) if part.isdigit() else 0 for part in str(indicator_number).split('.'))


def load_aiolia_overrides():
    """Load persistent indicator -> AIOLIA id overrides from disk."""
    if not os.path.exists(AIOLIA_OVERRIDES_FILE):
        return {}
    try:
        with open(AIOLIA_OVERRIDES_FILE, 'r', encoding='utf-8') as f:
            raw = json.load(f)
        if not isinstance(raw, dict):
            return {}
        cleaned = {}
        for indicator, measure_id in raw.items():
            try:
                mid = int(measure_id)
            except (TypeError, ValueError):
                continue
            # 0 is a special value meaning "explicitly unpaired".
            if mid == 0:
                cleaned[str(indicator)] = 0
            elif 1 <= mid <= len(AIOLIA_TECHNICAL_MEASURES):
                cleaned[str(indicator)] = mid
        return cleaned
    except Exception as e:
        print(f"Warning: failed to load AIOLIA overrides: {e}")
        return {}


def save_aiolia_overrides(overrides):
    """Persist indicator -> AIOLIA id overrides to disk."""
    with open(AIOLIA_OVERRIDES_FILE, 'w', encoding='utf-8') as f:
        json.dump(overrides, f, indent=2, sort_keys=True)


def get_sorted_indicator_rows():
    """Return all active indicators sorted naturally."""
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("SELECT number, question, block FROM questions")
        rows = [
            {
                'number': str(row['number']),
                'question': row['question'],
                'block': row['block']
            }
            for row in cur.fetchall()
        ]
    finally:
        cur.close()
        conn.close()

    rows.sort(key=lambda item: indicator_sort_key(item['number']))
    return rows


def build_manual_aiolia_seed_map():
    """
    Manual, content-read seed pairing between active indicators and AIOLIA measures.
    This is intentionally curated (not NLP/similarity based).
    """
    return {
        # IDs are AIOLIA Portfolio measures (3 = MS03). Indicators left out are
        # intentionally unpaired.

        # zero_case
        '1.1': 28, '1.2.1': 103,
        '2.1': 60, '2.2': 43, '2.4.1.1': 8,
        '3.3': 85, '3.3.1': 88,
        '5': 101, '5.3.2': 105,
        '6': 115, '6.1': 36,
        '7': 109, '7.1': 53, '7.3.1': 117,

        # gdpr_block
        '8.1': 62, '8.3': 55, '8.3.1': 59, '8.3.2': 37, '8.3.3': 61,
        '9': 64, '9.1': 64,
        '10': 56, '10.1': 72, '10.1.1': 56, '10.1.2': 57, '10.1.3': 63,
        '11': 44, '11.1.3': 64,

        # led_block
        '15.1': 55, '15.1.1': 61, '15.1.2': 65, '15.2.1': 62,
        '16': 64, '16.1': 64,
        '17': 64, '17.1.1': 64, '17.2.1': 65,

        # ai_block
        '19': 113, '19.1': 52, '19.1.1': 35, '19.1.2': 114, '19.3': 115,
        '20': 71, '20.1': 32, '20.2': 33, '20.3': 77,
        '21.1': 8, '21.1.1': 3, '21.2': 1, '21.2.1': 1, '21.3': 75, '21.3.1': 76,
        '22': 35, '22.1': 60, '22.2': 43, '22.3': 43, '22.4': 107,
        '23': 105, '23.1': 105, '23.2': 105, '23.4': 72,

        # healthcare_ai
        '24.1': 71, '24.2': 57, '24.2.1': 63,
        '25.1': 101, '25.2': 104, '25.3.1': 103,
        '26.1': 78, '26.2': 87,
        '27.1': 60,
        '28.1': 75, '28.2': 71,
        '29.4': 107,
        '31': 75, '31.2': 77,
        '32.1': 85, '32.1.1': 88,
        '33.2': 115,

        # pub_admin_aia
        '101.3': 70,
        '102.1': 85, '102.1.1': 88, '102.2': 87,
        '103': 68, '103.1': 70, '103.2': 71,
        '104': 75, '104.1': 72,
        '105.2.1': 72,
        '106': 4, '106.1': 105,
        '107.2': 59, '107.3': 64, '107.3.1': 64,
        '108.1': 78,
        '109.2': 67,
        '110': 115, '110.1': 115, '110.2': 116,
        '112.1': 72, '112.2': 72,
        '113': 107,
        '114.2': 105,
    }


def get_seed_aiolia_id(indicator_number, seed_map):
    """Resolve seed id only for explicitly paired indicators."""
    return seed_map.get(str(indicator_number))


def build_aiolia_measure_map():
    """Use curated seed pairing, then apply user overrides."""
    rows = get_sorted_indicator_rows()
    indicator_numbers = [row['number'] for row in rows]
    measure_map = {}
    seed_map = build_manual_aiolia_seed_map()

    for indicator_number in indicator_numbers:
        seed_id = get_seed_aiolia_id(indicator_number, seed_map)
        if not seed_id:
            continue
        measure_map[indicator_number] = aiolia_measure_entry(seed_id)

    # Apply user overrides on top of curated seed mapping.
    overrides = load_aiolia_overrides()
    for indicator_number, override_measure_id in overrides.items():
        if indicator_number in indicator_numbers and override_measure_id == 0:
            measure_map.pop(indicator_number, None)
        elif indicator_number in indicator_numbers:
            measure_map[indicator_number] = aiolia_measure_entry(override_measure_id)

    return measure_map


def get_aiolia_measure(indicator_number):
    """Get AIOLIA technical measure for an indicator from active indicator set."""
    global AIOLIA_MEASURE_MAP
    if not AIOLIA_MEASURE_MAP:
        AIOLIA_MEASURE_MAP = build_aiolia_measure_map()
    return AIOLIA_MEASURE_MAP.get(str(indicator_number))


def refresh_aiolia_measure_map():
    """Rebuild in-memory AIOLIA mapping cache after edits."""
    global AIOLIA_MEASURE_MAP
    AIOLIA_MEASURE_MAP = build_aiolia_measure_map()


def get_db():
    """Get database connection with row factory."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_db():
    """Initialize the SQLite database if it doesn't exist."""
    if not os.path.exists(DATABASE):
        print("Initializing database with LPERL questions...")
        conn = sqlite3.connect(DATABASE)
        with open('schema.sql', 'r') as f:
            conn.executescript(f.read())
        conn.close()
        print("Database initialized successfully!")
    else:
        # Ensure optional blocks exist (migrations for DBs created before they were added)
        ensure_healthcare_block()
        ensure_pub_admin_block()


def _ensure_block(block_name, schema_marker):
    """Generic migration: if block has no questions, seed it from schema.sql."""
    conn = sqlite3.connect(DATABASE)
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM questions WHERE block = ?", (block_name,))
        if cur.fetchone()[0] > 0:
            return
        cur.close()
        schema_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'schema.sql')
        with open(schema_path, 'r') as f:
            content = f.read()
        start = content.find(schema_marker)
        if start == -1:
            return
        end = content.find("\n-- ", start + 1)
        # Walk past comment-only lines to find the next real section boundary
        for marker in ["-- Create indexes", "-- Public Administration", "-- Healthcare AI"]:
            pos = content.find(marker, start + len(schema_marker))
            if pos != -1:
                end = min(end, pos) if end != -1 else pos
        if end == -1:
            end = len(content)
        block_sql = content[start:end].strip()
        if block_sql and "INSERT" in block_sql:
            conn.executescript(block_sql)
            print(f"Migrated: {block_name} block added to database.")
    except Exception as e:
        print(f"Migration _ensure_block({block_name}) failed:", e)
    finally:
        conn.close()


def ensure_healthcare_block():
    _ensure_block('healthcare_ai', '-- Healthcare AI block (AIOLIA)')


def ensure_pub_admin_block():
    _ensure_block('pub_admin_aia', '-- Public Administration AIA block')


def determine_blocks(answers):
    """Determine which question blocks to include based on onboarding answers."""
    session['user_name'] = 'User'  # Default user name since field was removed
    session['product_name'] = request.form.get('product_name', '')
    healthcare_route = answers.get('healthcare_route', 'no').lower() == 'yes'
    pub_admin_route = answers.get('pub_admin_route', 'no').lower() == 'yes'

    if pub_admin_route:
        # Public Administration AIA: standalone evaluation covering full 0–4 range
        return ['pub_admin_aia']

    if healthcare_route:
        # AIOLIA Healthcare route: standalone evaluation covering full 0–4 range
        return ['healthcare_ai']

    # Standard route: zero_case + optional blocks from LEA / GDPR / AI answers
    blocks = ['zero_case']
    if answers.get('product_for_LEAs', 'no').lower() == 'yes':
        blocks.append('led_block')
    if answers.get('uses_personal_data', 'no').lower() == 'yes':
        blocks.append('gdpr_block')
    if answers.get('uses_AI', 'no').lower() == 'yes':
        blocks.append('ai_block')
    return blocks


def get_first_question_of_block(block_name):
    """Get the first question number for a given block."""
    conn = get_db()
    cur = conn.cursor()
    try:
        # Query for minimum whole number question of the block (no decimal points)
        cur.execute("SELECT MIN(CAST(number AS DECIMAL)) FROM questions WHERE block = ? AND number NOT LIKE '%.%'", (block_name,))
        result = cur.fetchone()
        return str(result[0]) if result and result[0] else None
    except Exception as e:
        print("Database error in get_first_question_of_block:", e)
        return None
    finally:
        cur.close()
        conn.close()


def question_exists(number):
    """Check if a question with the given number exists (any block)."""
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("SELECT COUNT(*) FROM questions WHERE number = ?", (str(number),))
        count = cur.fetchone()[0]
        return count > 0
    finally:
        cur.close()
        conn.close()


def question_exists_in_block(number, block):
    """Check if a question with the given number exists in the given block."""
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("SELECT COUNT(*) FROM questions WHERE block = ? AND number = ?",
                    (block, str(number)))
        count = cur.fetchone()[0]
        return count > 0
    finally:
        cur.close()
        conn.close()


def increment_question_number(number):
    """Increment the question number by 1."""
    number = str(number)
    parts = number.split('.')
    parts[-1] = str(int(parts[-1]) + 1)
    return '.'.join(parts)


def get_next_question(number, answer, block=None):
    """
    Determine the next question based on current question and answer.
    When block is provided, only consider questions in that block so end-of-block
    returns None and the session can advance to the next block.
    """
    def exists(num):
        if block:
            return question_exists_in_block(num, block)
        return question_exists(num)

    if answer.lower() == 'yes':
        deeper_question_number = number + '.1'
        if exists(deeper_question_number):
            return deeper_question_number
        next_number = increment_question_number(number)
        while '.' in next_number and not exists(next_number):
            parts = next_number.split('.')
            parts.pop()
            next_number = '.'.join(parts)
            next_number = increment_question_number(next_number)
        return next_number if exists(next_number) else None
    else:
        next_number = increment_question_number(number)
        while '.' in next_number and not exists(next_number):
            parts = next_number.split('.')
            parts.pop()
            next_number = '.'.join(parts)
            next_number = increment_question_number(next_number)
        return next_number if exists(next_number) else None


def get_message_by_score(score):
    """Get assessment message based on final score."""
    if score <= 0:
        return "LPERL 0 – Ethical, Legal, and Privacy considerations lacking. You should start by identifying ethical issues related to your project."
    elif 0 < score <= 1:
        return "LPERL 1 – Identified Ethical and Privacy Issues. You have identified key issues and should analyse them better to understand how they relate to your project."
    elif 1 < score <= 2:
        return "LPERL 2 – Characterized Ethical and Privacy Interactions. You have identified and characterized ethical issues relevant to your project. Now you should work on integrating them into a coherent ethical design."
    elif 2 < score <= 3:
        return "LPERL 3 – Compatibility of Solutions and Ethics by Design. The system's ethical and privacy considerations have been identified, characterized, and conceptualized in a coherent system. You should ensure the fluid implementation and accountability of the design choices."
    elif score > 3:
        return "LPERL 4 - Control Over Ethical, Legal, and Privacy Issues. Your project has sufficient working control mechanisms in place to manage its ethical and privacy considerations and ensure accountability and demonstrates ethical maturity."
    return ""


def analyze_top_concerns():
    """
    Analyze top 3 areas of concern based on NET LOSS that was never recovered.
    Tracks the parent indicator that caused loss and all its children.
    """
    answers = session.get('answers', {})
    score_progression = session.get('score_progression', [4])
    indicator_progression = session.get('indicator_progression', [])
    
    if not answers or len(score_progression) < 2:
        return []
    
    # Question text is not kept in the session cookie, so read it from the database
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("SELECT number, question FROM questions")
        question_texts = {row['number']: row['question'] for row in cur.fetchall()}
    finally:
        cur.close()
        conn.close()

    # Track all indicators and find those that caused initial loss
    all_indicators = []

    # Walk in the order answered: the session cookie sorts the answers dict by key
    for idx, indicator in enumerate(indicator_progression):
        score_before = score_progression[idx] if idx < len(score_progression) else 4
        score_after = score_progression[idx + 1] if idx + 1 < len(score_progression) else score_before
        score_change = score_after - score_before

        all_indicators.append({
            'indicator': str(indicator),
            'answer': answers[indicator]['answer'],
            'question': question_texts.get(indicator, 'N/A'),
            'score_change': score_change,
            'score_before': score_before,
            'score_after': score_after,
            'index': idx
        })
    
    # Find parent indicators that caused loss
    parent_losses = {}
    
    for item in all_indicators:
        if item['score_change'] < -0.001:  # This caused a loss
            indicator = item['indicator']
            
            # This is a parent that caused loss
            if indicator not in parent_losses:
                parent_losses[indicator] = {
                    'parent': item,
                    'children': [],
                    'net_change': item['score_change'],
                    'initial_loss': item['score_change']
                }
    
    # Now find all children of these parents and calculate net change
    for parent_indicator, parent_data in parent_losses.items():
        parent_idx = parent_data['parent']['index']
        
        # Find all subsequent indicators that are children (start with parent prefix)
        for item in all_indicators:
            if item['index'] > parent_idx:
                # Check if this is a child (e.g., "5" is parent of "5.1", "5.2", "5.2.1")
                if item['indicator'].startswith(parent_indicator + '.'):
                    parent_data['children'].append(item)
                    parent_data['net_change'] += item['score_change']
    
    # Filter: ONLY indicators with net loss after recovery attempts.
    # Recovery is computed from positive child deltas only, capped by initial parent loss.
    # This prevents impossible values (e.g., recovery > 100% negative/positive mix artifacts).
    concerns = []
    for indicator, data in parent_losses.items():
        initial_loss = abs(data['initial_loss'])
        children = data['children']

        # Positive child deltas are true recovery contributions.
        positive_recovery = sum(item['score_change'] for item in children if item['score_change'] > 0)
        recovery_amount = min(initial_loss, max(0.0, positive_recovery))
        unrecovered_parent_loss = max(0.0, initial_loss - recovery_amount)

        # Extra child penalties are additional unresolved loss beyond the parent event.
        additional_child_loss = sum(abs(item['score_change']) for item in children if item['score_change'] < 0)
        net_loss = unrecovered_parent_loss + additional_child_loss

        if net_loss > 0.001:  # Still has unresolved loss
            recovery_percent = (recovery_amount / initial_loss * 100) if initial_loss > 0 else 0
            
            # Build full answer list: parent + children
            all_answers = [data['parent']] + children
            
            concerns.append({
                'indicator': indicator,
                'net_loss': net_loss,
                'initial_loss': initial_loss,
                'recovery_amount': recovery_amount,
                'recovery_percent': recovery_percent,
                'unrecovered_parent_loss': unrecovered_parent_loss,
                'additional_child_loss': additional_child_loss,
                'parent_question': data['parent']['question'],
                'parent_answer': data['parent']['answer'],
                'all_answers': all_answers
            })
    
    # Sort by net loss (worst first)
    concerns.sort(key=lambda x: x['net_loss'], reverse=True)
    
    return concerns[:3]  # Top 3 only


def end_session_and_present_results():
    """End the current session and generate results with score progression graph."""
    score = session.get('score', 4)  # Default starting score is 4
    message = get_message_by_score(score)

    # Generate a timestamp to create a unique filename
    product_name = session.get('product_name', 'Product')
    timestamp = f"assessment_{int(time.time())}"
    
    # Generate Plotly visualization for final results
    graph_json = None
    if HAS_PLOTLY:
        scores = session.get('score_progression', [4])
        indicators = session.get('indicator_progression', [])
        n = len(scores)
        # X-axis: step index (1, 2, 3, ...) so the chart is evenly spaced, not jumpy
        x_steps = list(range(1, n + 1))
        # Keep indicators for hover only
        hover_indicators = indicators if indicators and len(indicators) == n else [str(i) for i in x_steps]
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=x_steps,
            y=scores,
            mode='lines+markers',
            name='LPERL Score',
            customdata=hover_indicators,
            hovertemplate='Step %{x}<br>Indicator %{customdata}<br>Score: %{y:.2f}<extra></extra>',
            line=dict(color='#2E86AB', width=3),
            marker=dict(size=8)
        ))
        
        # Add LPERL level reference lines
        fig.add_hline(y=1, line_dash="dash", line_color="red", opacity=0.5, 
                     annotation_text="LPERL 1", annotation_position="right")
        fig.add_hline(y=2, line_dash="dash", line_color="orange", opacity=0.5,
                     annotation_text="LPERL 2", annotation_position="right")
        fig.add_hline(y=3, line_dash="dash", line_color="gold", opacity=0.5,
                     annotation_text="LPERL 3", annotation_position="right")
        fig.add_hline(y=4, line_dash="dash", line_color="green", opacity=0.5,
                     annotation_text="LPERL 4", annotation_position="right")
        
        # Update layout with product name
        fig.update_layout(
            title=f'{product_name} - Final Ethics Readiness Assessment Results',
            xaxis_title='Step',
            yaxis_title='LPERL Score',
            yaxis=dict(range=[0, 4.5]),
            showlegend=False,
            height=400,
            margin=dict(l=50, r=50, t=50, b=50)
        )
        
        # Convert to JSON for embedding
        graph_json = json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

    # Store final results in database
    conn = get_db()
    cur = conn.cursor()
    try:
        if 'session_id' in session:
            cur.execute("UPDATE sessions SET end_time = DATETIME('now'), final_score = ? WHERE id = ?", 
                       (score, session['session_id']))
            conn.commit()
    except Exception as e:
        print(f"Error saving session results: {e}")
    finally:
        cur.close()
        conn.close()

    # Analyze top 3 areas of concern
    top_concerns = analyze_top_concerns()

    result = {
        'score': round(score, 2),
        'message': message,
        'graph_json': graph_json,
        'final_level': f"LPERL {int(score) if score <= 4 else 4}",
        'has_graph': HAS_PLOTLY,
        'top_concerns': top_concerns
    }
    
    # Preserve ALL data needed for AI recommendations
    # (analyze_top_concerns needs answers, score_progression, indicator_progression)
    app_desc = session.get('application_description', '')
    prod_name = session.get('product_name', '')
    answers = session.get('answers', {})
    score_progression = session.get('score_progression', [])
    indicator_progression = session.get('indicator_progression', [])
    
    session.clear()
    
    # Restore the preserved data for AI recommendations
    session['application_description'] = app_desc
    session['product_name'] = prod_name
    session['answers'] = answers
    session['score_progression'] = score_progression
    session['indicator_progression'] = indicator_progression
    session['assessment_complete'] = True
    
    return result


def start_new_session():
    """Initialize a new assessment session."""
    conn = get_db()
    cur = conn.cursor()
    try:
        user_id = 0  # Default user_id for local sessions
        cur.execute("INSERT INTO sessions (user_id, start_time) VALUES (?, DATETIME('now'))", (user_id,))
        conn.commit()
        session_id = cur.lastrowid
        session['session_id'] = session_id
        session['score'] = 4  # Starting score is 4
        session['answers'] = {}
        session['score_progression'] = [4]
        session['indicator_progression'] = []  # Track indicator numbers for chart x-axis
    except Exception as e:
        print(f"Error starting session: {e}")
    finally:
        cur.close()
        conn.close()


@app.route('/')
def index():
    """Render the main assessment page."""
    start_new_session()
    return render_template('index.html')


@app.route('/aiolia-pairings')
def aiolia_pairings_page():
    """Render standalone AIOLIA pairings editor page."""
    return render_template('aiolia_pairings.html')


@app.route('/aiolia-logo')
def aiolia_logo():
    """Serve AIOLIA logo used in UI cards."""
    if not os.path.exists(AIOLIA_LOGO_PATH):
        return jsonify({'error': 'AIOLIA logo not found'}), 404
    return send_file(AIOLIA_LOGO_PATH, mimetype='image/png')


@app.route('/multirate-logo')
def multirate_logo():
    """Serve MultiRATE project logo for welcome page."""
    if not os.path.exists(MULTIRATE_LOGO_PATH):
        return jsonify({'error': 'MultiRATE logo not found'}), 404
    return send_file(MULTIRATE_LOGO_PATH, mimetype='image/png')


@app.route('/soprano-logo')
def soprano_logo():
    """Serve SOPRANO project logo for welcome page."""
    if not os.path.exists(SOPRANO_LOGO_PATH):
        return jsonify({'error': 'SOPRANO logo not found'}), 404
    return send_file(SOPRANO_LOGO_PATH, mimetype='image/png')


@app.route('/determine_blocks', methods=['POST'])
def determine_blocks_endpoint():
    """Determine which question blocks to include based on user's initial answers."""
    answers = {
        'pub_admin_route': request.form.get('pub_admin_route', 'no'),
        'healthcare_route': request.form.get('healthcare_route', 'no'),
        'product_for_LEAs': request.form.get('product_for_LEAs', 'no'),
        'uses_personal_data': request.form.get('uses_personal_data', 'no'),
        'uses_AI': request.form.get('uses_AI', 'no'),
    }
    
    # Store product name and application description
    session['product_name'] = request.form.get('product_name', 'Product')
    session['application_description'] = request.form.get('application_description', '')
    session['lifelines_remaining'] = 10  # Initialize lifelines
    
    session['determining_answers'] = answers
    session['blocks'] = determine_blocks(answers)
    session['current_block_index'] = 0
    session['current_question'] = get_first_question_of_block(session['blocks'][0])

    print(f"Determined blocks: {session['blocks']}")
    print(f"First question: {session['current_question']}")
    print(f"Application: {session['application_description'][:50]}...")

    return jsonify({'message': 'Blocks determined, fetching first question'})


@app.route('/question', methods=['GET'])
def get_question():
    """Get the current question to display to the user."""
    if 'blocks' in session and 'current_block_index' in session:
        while session['current_block_index'] < len(session['blocks']):
            current_block = session['blocks'][session['current_block_index']]
            current_question_number = session.get('current_question', None)

            if not current_question_number:
                # Get first question of the current block
                current_question_number = get_first_question_of_block(current_block)
                if current_question_number:
                    session['current_question'] = current_question_number

            if current_question_number:
                conn = get_db()
                cur = conn.cursor()
                try:
                    cur.execute("SELECT * FROM questions WHERE block = ? AND number = ?", 
                               (current_block, current_question_number))
                    question = cur.fetchone()
                finally:
                    cur.close()
                    conn.close()

                if question:
                    return jsonify({
                        'question': {
                            'id': question['id'],
                            'number': question['number'],
                            'question': question['question'],
                            'yes_score': question['yes_score'],
                            'no_score': question['no_score'],
                            'block': question['block'],
                            'aiolia_measure': get_aiolia_measure(question['number'])
                        },
                        'score': session.get('score', 4),
                        'block': current_block,
                        'lifelines_remaining': session.get('lifelines_remaining', 5)
                    })

            # Move to next block
            session['current_block_index'] += 1
            session.pop('current_question', None)

    # No more questions
    return jsonify(end_session_and_present_results())


@app.route('/aiolia_pairings', methods=['GET'])
def get_aiolia_pairings():
    """Return all active indicator -> AIOLIA pairings for review/editing."""
    rows = get_sorted_indicator_rows()
    current_map = build_aiolia_measure_map()
    overrides = load_aiolia_overrides()
    seed_map = build_manual_aiolia_seed_map()
    pairings = []

    for row in rows:
        default_id = get_seed_aiolia_id(row['number'], seed_map)
        current_measure = current_map.get(row['number'])
        pairings.append({
            'indicator': row['number'],
            'question': row['question'],
            'block': row['block'],
            'default_aiolia_id': default_id,
            'default_aiolia_code': aiolia_measure_code(default_id) if default_id else None,
            'default_aiolia_text': AIOLIA_TECHNICAL_MEASURES[default_id - 1] if default_id else None,
            'aiolia_id': current_measure['id'] if current_measure else None,
            'aiolia_code': current_measure['code'] if current_measure else None,
            'aiolia_text': current_measure['text'] if current_measure else None,
            'is_overridden': row['number'] in overrides
        })

    measures = [aiolia_measure_entry(i + 1) for i in range(len(AIOLIA_MEASURES))]
    return jsonify({
        'total_indicators': len(rows),
        'total_measures': len(AIOLIA_TECHNICAL_MEASURES),
        'overrides_count': len(overrides),
        'measures': measures,
        'pairings': pairings
    })


@app.route('/aiolia_pairings_overrides', methods=['POST'])
def save_aiolia_pairing_overrides():
    """Save manual indicator -> AIOLIA id overrides."""
    payload = request.get_json(silent=True) or {}
    raw_overrides = payload.get('overrides', {})
    if not isinstance(raw_overrides, dict):
        return jsonify({'error': 'Invalid payload format. Expected overrides object.'}), 400

    valid_indicators = {row['number'] for row in get_sorted_indicator_rows()}
    cleaned_overrides = {}

    for indicator, measure_id in raw_overrides.items():
        indicator = str(indicator)
        if indicator not in valid_indicators:
            continue
        try:
            mid = int(measure_id)
        except (TypeError, ValueError):
            continue
        if mid == 0:
            cleaned_overrides[indicator] = 0
        elif 1 <= mid <= len(AIOLIA_TECHNICAL_MEASURES):
            cleaned_overrides[indicator] = mid

    save_aiolia_overrides(cleaned_overrides)
    refresh_aiolia_measure_map()

    return jsonify({
        'success': True,
        'overrides_count': len(cleaned_overrides),
        'message': 'AIOLIA pairings saved successfully.'
    })


@app.route('/answer', methods=['POST'])
def post_answer():
    """Process user's answer and calculate score."""
    answer = request.form['answer']

    if 'current_question' not in session:
        return jsonify(end_session_and_present_results())

    current_question_number = session['current_question']

    # Get question scores
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("SELECT yes_score, no_score FROM questions WHERE number = ?",
                   (str(current_question_number),))
        row = cur.fetchone()
    finally:
        cur.close()
        conn.close()

    if not row:
        return jsonify({'error': 'Question not found'}), 404

    # Calculate score change
    score_change = row['yes_score'] if answer.lower() == 'yes' else row['no_score']
    session['score'] = max(0, round(session.get('score', 4) + score_change, 3))
    
    # Store answer only: question text would overflow the 4 KB session cookie
    session.setdefault('answers', {})[current_question_number] = {
        'answer': answer
    }
    session['score_progression'].append(session['score'])
    
    # Track indicator numbers for chart x-axis
    session.setdefault('indicator_progression', []).append(str(current_question_number))

    print(f"Question {current_question_number}: {answer} -> score change: {score_change} -> new score: {session['score']}")

    # Calculate next question (scoped to current block so we advance to next block when done)
    current_block = session['blocks'][session['current_block_index']]
    next_question_number = get_next_question(current_question_number, answer, block=current_block)
    if not next_question_number:
        # End of current block, move to next (skip any empty blocks).
        # If we're already at the last block, this will move index past the end
        # and leave next_question_number as None so the session can terminate.
        while True:
            session['current_block_index'] += 1
            if session['current_block_index'] >= len(session['blocks']):
                next_question_number = None
                break
            next_block = session['blocks'][session['current_block_index']]
            next_question_number = get_first_question_of_block(next_block)
            if next_question_number:
                break

    session['current_question'] = next_question_number
    return jsonify({
        'message': 'Answer received',
        'score': session.get('score', 4),
        'score_progression': session.get('score_progression', [4]),
        'indicator_progression': session.get('indicator_progression', [])
    })


@app.route('/chart_data', methods=['GET'])
def chart_data():
    """Return current score progression as JSON for real-time charting."""
    if not HAS_PLOTLY:
        return jsonify({'error': 'Plotly not available'})
    
    scores = session.get('score_progression', [4])
    indicators = session.get('indicator_progression', [])
    current_score = session.get('score', 4)
    product_name = session.get('product_name', 'Product')
    n = len(scores)
    x_steps = list(range(1, n + 1))
    hover_indicators = indicators if indicators and len(indicators) == n else [str(i) for i in x_steps]
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=x_steps,
        y=scores,
        mode='lines+markers',
        name='LPERL Score',
        customdata=hover_indicators,
        hovertemplate='Step %{x}<br>Indicator %{customdata}<br>Score: %{y:.2f}<extra></extra>',
        line=dict(color='#2E86AB', width=3),
        marker=dict(size=6, color='#2E86AB')
    ))
    
    # Add LPERL level reference lines
    fig.add_hline(y=1, line_dash="dash", line_color="red", opacity=0.5)
    fig.add_hline(y=2, line_dash="dash", line_color="orange", opacity=0.5)
    fig.add_hline(y=3, line_dash="dash", line_color="gold", opacity=0.5)
    fig.add_hline(y=4, line_dash="dash", line_color="green", opacity=0.5)
    
    # Update layout with product name
    fig.update_layout(
        title=f'{product_name} - Ethics Readiness',
        xaxis_title='Step',
        yaxis_title='LPERL Score',
        yaxis=dict(range=[0, 4.5]),
        showlegend=False,
        height=250,
        font=dict(size=10),
        margin=dict(l=50, r=50, t=50, b=50),
        plot_bgcolor='rgba(248,248,248,1)',
        paper_bgcolor='rgba(255,255,255,1)'
    )
    
    # Convert to JSON
    chart_json = json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
    
    return jsonify({
        'chart': chart_json,
        'current_score': current_score,
        'total_questions': len(scores) - 1  # Subtract 1 for initial score
    })


@app.route('/get_llm_help', methods=['POST'])
def get_llm_help():
    """Get AI help for understanding a question (costs 1 lifeline)."""
    # Check lifelines
    lifelines = session.get('lifelines_remaining', 0)
    if lifelines <= 0:
        return jsonify({'error': 'No lifelines remaining'}), 403
    
    # Get request data
    question_text = request.json.get('question', '')
    question_number = request.json.get('question_number', '')
    app_description = session.get('application_description', '')
    
    if not question_text or not app_description:
        return jsonify({'error': 'Missing required data'}), 400
    
    # Get block and parent context for child indicators
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("SELECT block FROM questions WHERE number = ?", (str(question_number),))
        row = cur.fetchone()
        block_name = row['block'] if row else 'unknown'
        
        # If this is a child indicator (has dots), get parent context
        parent_context = ""
        if '.' in question_number:
            parts = question_number.split('.')
            parent_number = '.'.join(parts[:-1])
            cur.execute("SELECT question FROM questions WHERE number = ?", (parent_number,))
            parent_row = cur.fetchone()
            if parent_row:
                parent_context = f"\n\nParent Indicator {parent_number}: \"{parent_row['question']}\""
    finally:
        cur.close()
        conn.close()
    
    # Map block names to readable text
    block_descriptions = {
        'zero_case': 'General Ethics (applies to all products)',
        'gdpr_block': 'GDPR - General Data Protection Regulation',
        'led_block': 'LED - Law Enforcement Directive',
        'ai_block': 'AI Act - Artificial Intelligence Regulation',
        'healthcare_ai': 'Healthcare AI (AIOLIA)',
        'pub_admin_aia': 'AI in Public Administration — Algorithmic Impact Assessment'
    }
    block_desc = block_descriptions.get(block_name, block_name)
    
    # Build the prompt with context (without explicitly passing the indicator number)
    prompt = f"""Help the user interpret this question for their specific application.

Question: "{question_text}"
Regulatory Block: {block_desc}{parent_context}

Application: "{app_description}"

Explain what this question means for THIS specific application. Be brief (2-3 sentences) and practical."""
    
    try:
        # Call local LLM
        response = requests.post(
            'http://127.0.0.1:1234/v1/chat/completions',
            json={
                'model': 'google/gemma-3-12b',
                'messages': [
                    {
                        'role': 'user',
                        'content': prompt
                    }
                ],
                'temperature': 0.7,
                'max_tokens': 200
            },
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            ai_response = data['choices'][0]['message']['content']
            
            # Decrement lifeline
            session['lifelines_remaining'] = lifelines - 1
            
            return jsonify({
                'success': True,
                'hint': ai_response,
                'lifelines_remaining': session['lifelines_remaining']
            })
        else:
            return jsonify({'error': f'LLM API error: {response.status_code}'}), 500
            
    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'Failed to connect to LLM: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': f'Unexpected error: {str(e)}'}), 500


@app.route('/restart', methods=['GET'])
def restart():
    """Restart the assessment by clearing the session."""
    session.clear()
    return jsonify({'message': 'Session cleared'})


@app.route('/get_ai_recommendations', methods=['POST'])
def get_ai_recommendations():
    """Generate AI recommendations for each unrecovered indicator with full context."""
    # Get unrecovered indicators from session
    app_description = session.get('application_description', '')
    product_name = session.get('product_name', 'this application')
    
    if not app_description:
        return jsonify({
            'error': 'Session expired or application description not found.',
            'help': 'The session may have been lost due to a server restart. Please start a new assessment to use this feature.'
        }), 400
    
    # Analyze top concerns to get unrecovered indicators
    concerns = analyze_top_concerns()
    
    if not concerns:
        return jsonify({
            'success': True,
            'message': '✅ Excellent! No unrecovered indicators found. All issues were successfully addressed through sub-indicators.',
            'recommendations': []
        }), 200
    
    # Generate recommendations for EACH indicator separately
    all_recommendations = []
    
    for concern in concerns:
        indicator = concern['indicator']
        parent_question = concern['parent_question']
        parent_answer = concern['parent_answer']
        net_loss = concern['net_loss']
        recovery_percent = concern['recovery_percent']
        all_answers = concern['all_answers']
        
        # Build detailed context including all child indicators
        context_lines = [f"Parent Indicator {indicator}: {parent_answer.upper()} → {parent_question}"]
        
        for ans_data in all_answers[1:]:  # Skip parent (already shown)
            child_indicator = ans_data['indicator']
            child_answer = ans_data['answer']
            child_question = ans_data['question']
            child_score = ans_data['score_change']
            
            recovery_marker = "✓" if child_score > 0 else ("✗" if child_score < 0 else "—")
            context_lines.append(
                f"  └─ Sub-indicator {child_indicator}: {child_answer.upper()} {recovery_marker} ({child_score:+.2f} pts)\n"
                f"     {child_question}"
            )
        
        full_context = "\n".join(context_lines)
        
        # Create focused prompt for THIS indicator
        prompt = f"""Product: {product_name}
Context: {app_description}

PROBLEM:
{full_context}

Give 1-2 PRACTICAL, WORKING solutions. Focus on:
- What they can actually DO (design changes, processes, tools)
- Common-sense steps anyone can implement
- Real improvements, not formal procedures

Keep it brief and useful. Skip generic advice."""

        try:
            # Call local LLM for this specific indicator
            response = requests.post(
                'http://127.0.0.1:1234/v1/chat/completions',
                json={
                    'model': 'google/gemma-3-12b',
                    'messages': [
                        {
                            'role': 'system',
                            'content': 'You are a practical advisor. Give brief, actionable solutions. No fluff.'
                        },
                        {
                            'role': 'user',
                            'content': prompt
                        }
                    ],
                    'temperature': 0.5,
                    'max_tokens': 300
                },
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                raw_recommendation = data['choices'][0]['message']['content'].strip()
                
                # Clean up common LLM preamble patterns
                cleaned = raw_recommendation
                cleanup_patterns = [
                    r'^(Okay|Sure|Here|Alright)[,\s]+.*?[:.\n]',
                    r'^I\'ll.*?[:.\n]',
                    r'^Here are.*?[:.\n]',
                    r'^Based on.*?[:.\n]'
                ]
                import re
                for pattern in cleanup_patterns:
                    cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE | re.MULTILINE)
                cleaned = cleaned.strip()
                
                all_recommendations.append({
                    'indicator': indicator,
                    'question': parent_question,
                    'answer': parent_answer.upper(),
                    'net_loss': round(net_loss, 2),
                    'recovery_percent': round(recovery_percent, 0),
                    'recommendation': cleaned,
                    'editable': True
                })
            else:
                # Failed - return placeholder
                all_recommendations.append({
                    'indicator': indicator,
                    'question': parent_question,
                    'answer': parent_answer.upper(),
                    'net_loss': round(net_loss, 2),
                    'recovery_percent': round(recovery_percent, 0),
                    'recommendation': f'[Error generating recommendation: LLM returned status {response.status_code}]',
                    'editable': True
                })
                
        except Exception as e:
            # Error - return placeholder
            all_recommendations.append({
                'indicator': indicator,
                'question': parent_question,
                'answer': parent_answer.upper(),
                'net_loss': round(net_loss, 2),
                'recovery_percent': round(recovery_percent, 0),
                'recommendation': f'[Error: {str(e)}]',
                'editable': True
            })
    
    return jsonify({
        'success': True,
        'recommendations': all_recommendations
    })



@app.route('/debug')
def debug_questions():
    """Debug endpoint to see all questions in database."""
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("SELECT block, COUNT(*) as count FROM questions GROUP BY block ORDER BY block")
        blocks = cur.fetchall()
        
        cur.execute("SELECT number, question, block FROM questions ORDER BY block, number")
        questions = cur.fetchall()
        
        return jsonify({
            'blocks': [dict(row) for row in blocks],
            'total_questions': len(questions),
            'sample_questions': [dict(row) for row in questions[:10]]
        })
    finally:
        cur.close()
        conn.close()


if __name__ == '__main__':
    # Ensure static directory exists
    os.makedirs('static', exist_ok=True)
    
    # Initialize database
    initialize_db()
    
    print("Ethics Readiness Levels Tool - Version 0.2-dev")
    print("================================================")
    print("🚧 DEVELOPMENT VERSION - NOT FOR PRODUCTION USE 🚧")
    print("A four-level, iterative method to track ethical reflection in AI systems")
    print("Starting local Flask server...")
    print("Open your web browser and go to: http://localhost:8080")
    print("Press Ctrl+C to stop the server")
    print()
    
    app.run(debug=True, host='127.0.0.1', port=8080)