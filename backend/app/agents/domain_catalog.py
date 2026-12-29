"""Rich fictional domain blueprints used by agents in deterministic Demo Mode and as prompt seeds."""

from __future__ import annotations

from typing import Any

CATEGORY_BLUEPRINTS: dict[str, dict[str, Any]] = {
    "cybersecurity-incident-response": {
        "default_title": "The Midnight Security Alert",
        "subtitle": "Investigate suspicious logins, a reported phishing email, and potential service disruption.",
        "description": (
            "At 11:42 PM, Northstar Logistics' fictional security monitoring dashboard flags unusual login "
            "attempts from an unfamiliar region against a finance account. Simultaneously, an employee reports "
            "clicking a link in an unexpected invoice email, and operations worries about interrupting nightly "
            "order processing. Coordinate the response team using simulated data only."
        ),
        "industry": "Logistics & Enterprise IT",
        "objectives": [
            "Recognize suspicious activity and verify indicators of compromise",
            "Communicate clearly with technical and non-technical stakeholders",
            "Escalate incidents appropriately to the Incident Manager",
            "Prioritize evidence and log preservation before disruptive actions",
            "Coordinate containment and service-continuity decisions",
        ],
        "environment": {
            "threat_level": 72,
            "containment_level": 20,
            "evidence_integrity": 85,
            "system_stability": 88,
            "stakeholder_trust": 70,
            "alert_status": "investigating",
            "simulated_affected_accounts": 1,
        },
        "characters": [
            {
                "character_key": "alex_morgan",
                "name": "Alex Morgan",
                "role": "Security Analyst",
                "personality": "Analytical, detail-oriented, cautious under pressure",
                "knowledge_scope": "SIEM alerts, authentication logs, phishing headers, timeline reconstruction",
                "emotional_state": "alert",
                "objectives": ["Preserve forensic logs", "Confirm scope of suspicious logins", "Avoid premature assumptions"],
                "communication_style": "concise and evidence-driven",
                "relationship_to_learner": "technical peer",
                "avatar_color": "#3B82F6",
            },
            {
                "character_key": "priya_sharma",
                "name": "Priya Sharma",
                "role": "IT Administrator",
                "personality": "Pragmatic, action-focused, protects uptime",
                "knowledge_scope": "Identity sessions, MFA resets, endpoint isolation, network ACLs",
                "emotional_state": "tense",
                "objectives": ["Prevent lateral movement", "Minimize unnecessary disruption to nightly jobs"],
                "communication_style": "direct and operational",
                "relationship_to_learner": "execution partner",
                "avatar_color": "#8B5CF6",
            },
            {
                "character_key": "daniel_lee",
                "name": "Daniel Lee",
                "role": "Incident Manager",
                "personality": "Composed, structured, executive-minded",
                "knowledge_scope": "Escalation protocols, stakeholder comms, incident timeline, risk sign-off",
                "emotional_state": "focused",
                "objectives": ["Keep decision trail documented", "Decide on formal escalation", "Align leadership updates"],
                "communication_style": "calm and structured",
                "relationship_to_learner": "incident lead",
                "avatar_color": "#0EA5E9",
            },
            {
                "character_key": "emma_wilson",
                "name": "Emma Wilson",
                "role": "Concerned Employee",
                "personality": "Cooperative but anxious about causing an outage or making a mistake",
                "knowledge_scope": "Received suspicious invoice email, device behavior, password reuse context",
                "emotional_state": "anxious",
                "objectives": ["Understand what to do next", "Protect her account without blame"],
                "communication_style": "candid and worried",
                "relationship_to_learner": "reporting employee",
                "avatar_color": "#10B981",
            },
        ],
        "opening": (
            "SIMULATED EXERCISE — Fictional organization: Northstar Logistics. "
            "Alert #SEC-4092 just triggered for repeated unusual logins on Emma Wilson's finance account. "
            "Alex Morgan holds preliminary log excerpts, Priya Sharma is ready to isolate or revoke sessions, "
            "Daniel Lee requests a structured triage plan, and Emma is waiting on the bridge."
        ),
        "good_keywords": ["log", "preserve", "evidence", "isolat", "revoke", "mfa", "escalat", "daniel", "incident", "timeline", "verify", "emma", "session", "out-of-band", "header"],
        "risky_keywords": ["wipe", "delete", "ignore", "click", "reply", "blame", "announce publicly", "shut down everything", "skip", "disable monitoring"],
    },
    "corporate-crisis-management": {
        "default_title": "CloudPay Global Service Disruption",
        "subtitle": "Lead cross-functional crisis response during a fictional payment platform outage.",
        "description": "A major fictional SaaS billing outage leaves enterprise customers unable to process invoices. Social media complaints are rising and leadership demands a status briefing within 15 minutes.",
        "industry": "Financial Technology",
        "objectives": [
            "Prioritize customer communication with verified facts",
            "Coordinate technical recovery with operations and PR",
            "Establish an escalation and update cadence",
            "Protect stakeholder trust under high pressure",
        ],
        "environment": {"service_availability": 32, "stakeholder_trust": 54, "team_alignment": 68, "threat_level": 66, "containment_level": 30},
        "characters": [
            {"character_key": "ops_mgr", "name": "Marcus Vance", "role": "Operations Manager", "personality": "Steady and SLA-focused", "knowledge_scope": "Customer queues, SLAs, support capacity", "emotional_state": "pressured", "objectives": ["Maintain SLA transparency"], "communication_style": "organized", "relationship_to_learner": "operations peer", "avatar_color": "#3B82F6"},
            {"character_key": "customer", "name": "Sophia Bennett", "role": "Customer", "personality": "Urgent and vocal", "knowledge_scope": "Delayed invoicing", "emotional_state": "frustrated", "objectives": ["Get honest ETA and workaround"], "communication_style": "blunt", "relationship_to_learner": "key account", "avatar_color": "#F59E0B"},
            {"character_key": "tech_lead", "name": "Arjun Mehta", "role": "Technical Lead", "personality": "Precise and cautious", "knowledge_scope": "Database failover, routing", "emotional_state": "focused", "objectives": ["Restore stability safely"], "communication_style": "technical", "relationship_to_learner": "engineering lead", "avatar_color": "#8B5CF6"},
            {"character_key": "pr_mgr", "name": "Claire Laurent", "role": "Public Relations Manager", "personality": "Strategic and brand-conscious", "knowledge_scope": "Status page, executive comms", "emotional_state": "alert", "objectives": ["Avoid speculation"], "communication_style": "polished", "relationship_to_learner": "comms partner", "avatar_color": "#0EA5E9"},
        ],
        "opening": "Customer complaints are climbing rapidly after a regional database failover stalled billing requests. Align Operations, Engineering, PR, and the enterprise customer on your first crisis actions.",
        "good_keywords": ["status", "update", "cadence", "verified", "eta", "workaround", "owner", "align", "acknowledge", "failover", "rollback", "transparent"],
        "risky_keywords": ["blame", "hide", "guarantee", "ignore", "speculate", "delay indefinitely"],
    },
    "customer-service-training": {
        "default_title": "The Defective ProDesk Refund Request",
        "subtitle": "Resolve a high-emotion customer refund dispute with empathy and policy accuracy.",
        "description": "A loyal customer received a defective workstation monitor before an important deadline and demands an immediate full refund plus expedited replacement.",
        "industry": "Retail & Consumer Electronics",
        "objectives": [
            "Demonstrate genuine empathy before quoting policy",
            "Verify order history and warranty criteria accurately",
            "Propose fair, policy-compliant resolution options",
            "Communicate timelines and follow-up ownership",
        ],
        "environment": {"customer_satisfaction": 38, "stakeholder_trust": 50, "team_alignment": 76, "system_stability": 90},
        "characters": [
            {"character_key": "customer", "name": "Jordan Patel", "role": "Customer", "personality": "Stressed professional who values fairness", "knowledge_scope": "Order receipt, defect symptoms", "emotional_state": "frustrated", "objectives": ["Fast resolution without runaround"], "communication_style": "expressive", "relationship_to_learner": "customer", "avatar_color": "#F59E0B"},
            {"character_key": "supervisor", "name": "Hannah Brooks", "role": "Support Supervisor", "personality": "Supportive yet policy-grounded", "knowledge_scope": "Exception thresholds, refund approvals", "emotional_state": "calm", "objectives": ["Balance retention and policy compliance"], "communication_style": "coaching", "relationship_to_learner": "manager", "avatar_color": "#3B82F6"},
            {"character_key": "specialist", "name": "Liam Chen", "role": "Product Specialist", "personality": "Helpful and detail-oriented", "knowledge_scope": "Troubleshooting, inventory", "emotional_state": "composed", "objectives": ["Confirm defect vs. firmware fix"], "communication_style": "informative", "relationship_to_learner": "peer", "avatar_color": "#10B981"},
        ],
        "opening": "Jordan Patel opened a priority ticket claiming their new ProDesk display flickers continuously. They are asking for an immediate refund and escalation to management.",
        "good_keywords": ["sorry", "understand", "empathy", "verify", "order", "warranty", "policy", "replacement", "timeline", "refund", "escalat", "supervisor", "follow"],
        "risky_keywords": ["fault", "calm down", "nothing i can do", "read the website", "argue", "hang up"],
    },
    "software-engineering-simulation": {
        "default_title": "Post-Release API Latency Meltdown",
        "subtitle": "Diagnose and stabilize a failing production release under SLA pressure.",
        "description": "Minutes after deploying Release v4.12 to a fictional commerce API, 5xx errors spike to 18% and checkout latency triples. Decide between investigation, feature-flag disable, hotfix, or rollback.",
        "industry": "Software Engineering & Cloud",
        "objectives": [
            "Use telemetry and release diffs to guide debugging",
            "Prioritize blast-radius mitigation over speculation",
            "Collaborate effectively with QA, DevOps, and Product",
            "Make disciplined rollback or release decisions",
        ],
        "environment": {"service_availability": 64, "system_stability": 42, "team_alignment": 70, "stakeholder_trust": 62},
        "characters": [
            {"character_key": "senior_dev", "name": "Elena Rostova", "role": "Senior Developer", "personality": "Analytical, dislikes blind restarts", "knowledge_scope": "Recent PR diff, pool config", "emotional_state": "alert", "objectives": ["Identify root cause"], "communication_style": "analytical", "relationship_to_learner": "tech peer", "avatar_color": "#3B82F6"},
            {"character_key": "qa_eng", "name": "Devon Brooks", "role": "QA Engineer", "personality": "Methodical, regression-focused", "knowledge_scope": "Canary gaps, repro scripts", "emotional_state": "focused", "objectives": ["Verify fix before re-release"], "communication_style": "precise", "relationship_to_learner": "quality partner", "avatar_color": "#10B981"},
            {"character_key": "devops", "name": "Kiran Rao", "role": "DevOps Engineer", "personality": "Calm, reliability-first", "knowledge_scope": "Pipeline, rollback scripts, metrics", "emotional_state": "composed", "objectives": ["Protect uptime"], "communication_style": "concise", "relationship_to_learner": "infra partner", "avatar_color": "#8B5CF6"},
            {"character_key": "pm", "name": "Noah Kim", "role": "Product Manager", "personality": "Launch-focused, data-driven", "knowledge_scope": "Enterprise release commitments", "emotional_state": "concerned", "objectives": ["Minimize revenue impact"], "communication_style": "business-focused", "relationship_to_learner": "stakeholder", "avatar_color": "#0EA5E9"},
        ],
        "opening": "Release v4.12 rolled out to 100% traffic. Error rates on /checkout climbed from 0.2% to 18%. Elena suspects a connection-pool change; Kiran can trigger a rollback in 90 seconds.",
        "good_keywords": ["rollback", "metric", "telemetry", "diff", "flag", "canary", "qa", "verify", "log", "trace", "blast radius", "staging", "reproduc"],
        "risky_keywords": ["patch directly in prod", "ignore alert", "restart randomly", "delete logs", "blame qa"],
    },
    "interview-preparation": {
        "default_title": "Adaptive Senior Systems Interview",
        "subtitle": "Practice technical architecture, problem-solving, and behavioral communication.",
        "description": "Educational practice interview (NOT used for automated hiring decisions). Design a scalable multi-tenant notification service while addressing trade-offs and teamwork prompts.",
        "industry": "Career Development & Software",
        "objectives": [
            "Clarify functional and non-functional requirements",
            "Articulate architectural trade-offs clearly",
            "Respond concisely to behavioral collaboration questions",
            "Incorporate feedback constructively",
        ],
        "environment": {"stakeholder_trust": 65, "team_alignment": 70, "readiness_score": 55},
        "characters": [
            {"character_key": "tech_int", "name": "Dr. Maya Lin", "role": "Technical Interviewer", "personality": "Rigorous yet encouraging", "knowledge_scope": "Distributed systems, queues, retries", "emotional_state": "neutral", "objectives": ["Assess structured engineering thinking"], "communication_style": "probing", "relationship_to_learner": "interviewer", "avatar_color": "#3B82F6"},
            {"character_key": "hr_int", "name": "Rachel Diaz", "role": "HR Interviewer", "personality": "Warm and clarity-oriented", "knowledge_scope": "Collaboration, feedback culture", "emotional_state": "welcoming", "objectives": ["Understand teamwork approach"], "communication_style": "conversational", "relationship_to_learner": "interviewer", "avatar_color": "#10B981"},
            {"character_key": "hiring_mgr", "name": "Victor Alvarez", "role": "Hiring Manager", "personality": "Pragmatic and impact-driven", "knowledge_scope": "Delivery ownership, prioritization", "emotional_state": "attentive", "objectives": ["Gauge pragmatic trade-off judgment"], "communication_style": "strategic", "relationship_to_learner": "panel lead", "avatar_color": "#8B5CF6"},
        ],
        "opening": "Welcome to your practice panel interview. Dr. Lin kicks off: 'Walk us through how you would design a reliable notification platform supporting email, SMS, and push across enterprise tenants.'",
        "good_keywords": ["requirement", "queue", "retry", "idempoten", "rate limit", "trade-off", "monitor", "dlq", "scale", "latency", "metric", "collaborat", "test"],
        "risky_keywords": ["just use one server", "never fails", "skip testing", "don't know"],
    },
    "emergency-preparedness": {
        "default_title": "Regional Facility Power & Comms Drill",
        "subtitle": "Educational tabletop coordination exercise for facility disruption readiness.",
        "description": "Fictional educational tabletop exercise ONLY — not a substitute for official emergency instructions. A regional storm causes a simulated facility power interruption requiring clear escalation and accountability.",
        "industry": "Operations & Safety Training",
        "objectives": [
            "Prioritize people accountability and clear communication",
            "Follow approved tabletop escalation channels",
            "Maintain accurate incident status logs",
            "Coordinate recovery readiness safely",
        ],
        "environment": {"readiness_score": 55, "stakeholder_trust": 68, "team_alignment": 62, "system_stability": 50},
        "characters": [
            {"character_key": "safety_coord", "name": "Grace Okafor", "role": "Safety Coordinator", "personality": "Composed and procedure-driven", "knowledge_scope": "Roll-call checklists, approved assembly guidance", "emotional_state": "alert", "objectives": ["Confirm all staff accounted for"], "communication_style": "clear", "relationship_to_learner": "safety peer", "avatar_color": "#10B981"},
            {"character_key": "facility_lead", "name": "Owen Mercer", "role": "Facilities Lead", "personality": "Practical and cautious", "knowledge_scope": "Backup generator status, building checks", "emotional_state": "focused", "objectives": ["Maintain safe conditions"], "communication_style": "direct", "relationship_to_learner": "ops lead", "avatar_color": "#3B82F6"},
            {"character_key": "comms_lead", "name": "Tessa Wright", "role": "Communications Lead", "personality": "Calm and concise", "knowledge_scope": "Internal notification templates", "emotional_state": "focused", "objectives": ["Prevent misinformation"], "communication_style": "concise", "relationship_to_learner": "comms peer", "avatar_color": "#8B5CF6"},
        ],
        "opening": "EDUCATIONAL TABLETOP EXERCISE: Severe simulated weather has cut primary facility power. Backup lighting is active. Coordinate accountability, approved escalation, and clear staff communications.",
        "good_keywords": ["account", "safety", "check", "escalat", "approved", "guidance", "channel", "update", "log", "backup", "confirm", "coordinate"],
        "risky_keywords": ["ignore", "send everyone into dark", "skip roll call", "guess"],
    },
    "business-decision-making": {
        "default_title": "Horizon Cloud Runway Pivot",
        "subtitle": "Balance declining revenue, rising infrastructure costs, and strategic growth.",
        "description": "A fictional B2B startup faces 14% QoQ revenue contraction and 28% cloud spend growth, compressing cash runway to 9 months. Present a defensible recovery plan to leadership.",
        "industry": "SaaS & Startup Strategy",
        "objectives": [
            "Analyze unit economics and cash runway objectively",
            "Balance short-term efficiency with retention risk",
            "Communicate trade-offs clearly to stakeholders",
            "Define measurable recovery checkpoints",
        ],
        "environment": {"budget_health": 44, "stakeholder_trust": 60, "team_alignment": 58, "risk_index": 68},
        "characters": [
            {"character_key": "cfo", "name": "Nathan Hayes", "role": "VP Finance", "personality": "Data-driven and conservative", "knowledge_scope": "Burn rate, runway, cohort margins", "emotional_state": "concerned", "objectives": ["Extend runway past 15 months"], "communication_style": "quantitative", "relationship_to_learner": "executive peer", "avatar_color": "#3B82F6"},
            {"character_key": "vp_sales", "name": "Camila Vega", "role": "VP Sales", "personality": "Optimistic yet churn-aware", "knowledge_scope": "Enterprise pipeline, renewal risks", "emotional_state": "pressured", "objectives": ["Protect high-value renewals"], "communication_style": "persuasive", "relationship_to_learner": "peer", "avatar_color": "#F59E0B"},
            {"character_key": "cto", "name": "Samir Gupta", "role": "CTO", "personality": "Pragmatic and cost-conscious", "knowledge_scope": "Cloud utilization, roadmap", "emotional_state": "focused", "objectives": ["Cut idle spend safely"], "communication_style": "structured", "relationship_to_learner": "peer", "avatar_color": "#8B5CF6"},
        ],
        "opening": "Board review is in 48 hours. Runway dropped to 9 months while cloud spend spiked. Nathan wants cost discipline, Camila wants renewal protection, and Samir has FinOps quick wins ready.",
        "good_keywords": ["runway", "margin", "churn", "finops", "cost", "retention", "milestone", "metric", "cohort", "priorit", "scenario", "budget", "roi"],
        "risky_keywords": ["cut all support", "ignore churn", "raise prices blindly", "fire everyone"],
    },
}


def get_blueprint(category_slug: str) -> dict[str, Any]:
    return CATEGORY_BLUEPRINTS.get(category_slug, CATEGORY_BLUEPRINTS["cybersecurity-incident-response"])
