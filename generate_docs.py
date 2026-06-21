"""
generate_docs.py — Creates 5 realistic sample documents for the /data folder.

Documents:
  1. climate_change_report.pdf      (PDF, 4 pages)
  2. ai_in_healthcare.pdf           (PDF, 4 pages)
  3. renewable_energy_overview.txt  (TXT, ~700 words)
  4. space_exploration_summary.txt  (TXT, ~700 words)
  5. tech_startup_business_plan.docx (DOCX, 3 sections)

Run: python generate_docs.py
"""

import os
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

# ──────────────────────────────────────────────
# 1 & 2 — PDF documents via reportlab
# ──────────────────────────────────────────────
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.units import inch
from reportlab.lib import colors

styles = getSampleStyleSheet()

def heading(text, level=1):
    size = 16 if level == 1 else 13
    style = ParagraphStyle(
        f"H{level}",
        parent=styles["Heading1"],
        fontSize=size,
        spaceAfter=8,
        textColor=colors.HexColor("#1a237e") if level == 1 else colors.HexColor("#283593"),
    )
    return Paragraph(text, style)

def body(text):
    return Paragraph(text, styles["BodyText"])

def spacer():
    return Spacer(1, 0.2 * inch)

# ── PDF 1: Climate Change Report ──────────────────────────────
def make_climate_pdf():
    path = DATA_DIR / "climate_change_report.pdf"
    doc = SimpleDocTemplate(str(path), pagesize=A4,
                            topMargin=0.8*inch, bottomMargin=0.8*inch)
    story = []

    story += [heading("Global Climate Change: 2024 Assessment Report"),
              body("Published by: International Climate Research Consortium | Edition: 2024"),
              spacer()]

    story += [heading("Executive Summary", 2),
              body("Global average surface temperatures have risen by approximately 1.15°C above "
                   "pre-industrial levels as of 2024, according to data aggregated from 47 national "
                   "meteorological agencies. The rate of warming has accelerated since 2000, with "
                   "the last decade (2014–2024) recording the ten hottest years in modern instrumental "
                   "history. This report synthesises peer-reviewed findings across atmospheric science, "
                   "oceanography, and ecology to present a unified picture of current climate trajectories."),
              spacer()]

    story += [heading("1. Temperature Trends and Attribution", 2),
              body("Multiple independent attribution studies confirm that at least 93% of the observed "
                   "warming since 1950 is attributable to anthropogenic greenhouse gas emissions — "
                   "primarily carbon dioxide (CO₂), methane (CH₄), and nitrous oxide (N₂O). "
                   "CO₂ concentrations reached 424 ppm in April 2024, the highest level in at least "
                   "3 million years. Methane concentrations have more than doubled since pre-industrial "
                   "times, driven by livestock agriculture, landfills, and fossil fuel extraction."),
              spacer(),
              body("Regional variation is significant. The Arctic is warming at four times the global "
                   "average rate — a phenomenon called Arctic Amplification — causing rapid sea ice loss "
                   "and permafrost thaw. Permafrost thaw releases previously frozen organic carbon, "
                   "creating a dangerous feedback loop that could add an additional 0.3°C of warming "
                   "by 2100 even under aggressive emissions reduction scenarios."),
              PageBreak()]

    story += [heading("2. Sea Level Rise and Ocean Impacts", 2),
              body("Global mean sea level has risen by 21–24 cm since 1880, with the rate of rise "
                   "accelerating from 1.4 mm/year in the 20th century to 3.7 mm/year between 2006 "
                   "and 2024. Thermal expansion of warming oceans accounts for approximately 42% of "
                   "this rise; mass loss from glaciers contributes 21%; and the Greenland and Antarctic "
                   "ice sheets contribute the remaining 37%. Under a high-emissions scenario (SSP5-8.5), "
                   "sea levels could rise by 0.6–1.0 m by 2100, threatening 410 million people living "
                   "in coastal zones below 10 metres elevation."),
              spacer(),
              body("Ocean acidification has progressed in parallel with atmospheric CO₂ accumulation. "
                   "Surface ocean pH has dropped from 8.2 to approximately 8.1 — a 26% increase in "
                   "acidity in hydrogen ion terms. Coral reef bleaching events, once rare, now occur "
                   "on annual cycles in many tropical regions. The Great Barrier Reef experienced "
                   "mass bleaching in 2016, 2017, 2020, 2022, and 2024."),
              PageBreak()]

    story += [heading("3. Extreme Weather and Societal Impacts", 2),
              body("The frequency and intensity of extreme weather events have increased measurably. "
                   "Heatwave events that were statistically expected once every 50 years in the "
                   "pre-industrial era now occur every 5–10 years. The economic cost of weather-related "
                   "disasters reached USD 380 billion in 2023, up from an inflation-adjusted average "
                   "of USD 140 billion per year in the 1980s. Agricultural yield projections suggest "
                   "a 2–6% reduction per decade for major staple crops (wheat, maize, rice) in "
                   "tropical and sub-tropical regions without adaptation measures."),
              spacer(),
              body("Food insecurity is projected to affect an additional 80–130 million people by 2050 "
                   "under mid-range warming scenarios. Water stress — defined as demand exceeding 40% "
                   "of renewable supply — will affect over 4 billion people annually by 2050, up from "
                   "3.6 billion today. Climate-driven displacement has already contributed to the "
                   "relocation of an estimated 21.5 million people per year since 2010."),
              PageBreak()]

    story += [heading("4. Mitigation Pathways and Policy Recommendations", 2),
              body("Limiting warming to 1.5°C requires reducing global net CO₂ emissions by 45% from "
                   "2010 levels by 2030 and reaching net zero by approximately 2050. This demands an "
                   "annual clean energy investment of USD 4–6 trillion through 2030. Key mitigation "
                   "levers include: rapid decarbonisation of the electricity sector (achievable by "
                   "expanding solar and wind capacity 4–7 fold by 2030); electrification of transport "
                   "and heating; reduction of methane emissions from agriculture by 30% by 2030; and "
                   "halting net deforestation by 2025."),
              spacer(),
              body("Carbon capture and storage (CCS) technologies will be necessary to offset residual "
                   "emissions in hard-to-abate sectors such as cement and steel production. However, "
                   "current global CCS capacity captures approximately 45 million tonnes of CO₂ per "
                   "year — less than 0.1% of annual emissions. Scaling CCS to the levels required "
                   "by net-zero scenarios presents significant engineering, economic, and governance challenges."),
              spacer(),
              body("Conclusion: The science is unequivocal. Without immediate and deep emissions "
                   "reductions across all sectors of the global economy, limiting warming to 1.5°C "
                   "is no longer feasible. The 2.0°C threshold can still be met with sustained "
                   "policy action, international cooperation, and accelerated technology deployment. "
                   "The window for effective mitigation is narrowing; every fraction of a degree "
                   "of warming avoided translates to measurable reductions in risk for millions of people.")]

    doc.build(story)
    print(f"  ✓ Created: {path.name}")

# ── PDF 2: AI in Healthcare ───────────────────────────────────
def make_ai_healthcare_pdf():
    path = DATA_DIR / "ai_in_healthcare.pdf"
    doc = SimpleDocTemplate(str(path), pagesize=A4,
                            topMargin=0.8*inch, bottomMargin=0.8*inch)
    story = []

    story += [heading("Artificial Intelligence in Healthcare: Applications and Challenges"),
              body("Authors: Dr. Priya Nair, Dr. Samuel Okonkwo, Dr. Mei-Ling Chen | Journal of Medical Informatics, Vol. 12, 2024"),
              spacer()]

    story += [heading("Abstract", 2),
              body("Artificial intelligence (AI) is transforming the delivery of healthcare across diagnosis, "
                   "treatment planning, drug discovery, and operational management. This paper reviews "
                   "evidence from 214 peer-reviewed studies published between 2019 and 2024, examining "
                   "AI performance benchmarks, regulatory frameworks, equity concerns, and implementation "
                   "barriers. We find that while AI diagnostic tools achieve clinician-level accuracy in "
                   "several narrow domains, widespread clinical integration remains limited by data quality "
                   "issues, algorithmic bias, and the absence of standardised validation protocols."),
              spacer()]

    story += [heading("1. Diagnostic Imaging and Pathology", 2),
              body("Convolutional neural networks (CNNs) have demonstrated remarkable performance in "
                   "medical image analysis. A landmark 2019 Nature Medicine study showed that a deep "
                   "learning algorithm detected diabetic retinopathy from fundus photographs with 90.3% "
                   "sensitivity and 98.1% specificity — exceeding the average performance of six "
                   "ophthalmologists. Similarly, AI-assisted mammography screening studies report a "
                   "15–20% reduction in false negatives compared to single-reader human assessment."),
              spacer(),
              body("In pathology, AI models trained on digitised histopathology slides have shown "
                   "diagnostic concordance rates of 91–96% with expert pathologists for several "
                   "cancer types including colorectal, prostate, and breast cancer. Google's PathAI "
                   "platform and Philips IntelliSite Pathology Solution have received FDA clearance "
                   "for clinical use as decision support tools, not autonomous diagnostic systems."),
              PageBreak()]

    story += [heading("2. Natural Language Processing in Clinical Documentation", 2),
              body("Large language models (LLMs) are being deployed to reduce physician documentation "
                   "burden — a leading contributor to clinician burnout. AI-powered ambient scribes "
                   "(e.g., Nuance DAX, Abridge) listen to patient-physician conversations and "
                   "automatically draft clinical notes, reducing documentation time by 50–70% in "
                   "pilot studies. Microsoft and Epic Systems integrated GPT-4 into EHR workflows "
                   "in 2023, enabling natural language queries against patient records."),
              spacer(),
              body("However, LLM hallucination in clinical contexts poses patient safety risks. "
                   "A 2024 Stanford study found that GPT-4 fabricated medication dosage information "
                   "in 3.8% of clinical queries — a rate unacceptable in high-stakes settings. "
                   "Retrieval-augmented generation (RAG) architectures, which ground LLM outputs "
                   "in verified clinical guidelines and patient records, are emerging as a safer "
                   "deployment pattern for clinical NLP applications."),
              PageBreak()]

    story += [heading("3. Drug Discovery and Genomics", 2),
              body("AI is compressing drug discovery timelines significantly. DeepMind's AlphaFold 2 "
                   "predicted the 3D structures of over 200 million proteins with high accuracy, "
                   "releasing the full human proteome database publicly in 2022 — an achievement "
                   "that took decades of experimental work to partially replicate. Insilico Medicine "
                   "used AI to design a novel fibrosis drug candidate (INS018_055) that entered "
                   "Phase 2 clinical trials in 2023, with the entire discovery-to-candidate "
                   "timeline compressed to 18 months at a cost of USD 2.6 million."),
              spacer(),
              body("In genomics, AI models are improving polygenic risk score accuracy, enabling "
                   "earlier identification of individuals at elevated risk for conditions such as "
                   "coronary artery disease, Type 2 diabetes, and schizophrenia. However, "
                   "the preponderance of training data from populations of European ancestry "
                   "limits the transferability of these models to diverse populations — a "
                   "critical equity challenge that the field must address."),
              PageBreak()]

    story += [heading("4. Ethical Considerations and Regulatory Framework", 2),
              body("The FDA has cleared over 521 AI/ML-enabled medical devices as of October 2024, "
                   "the majority in radiology. The EU AI Act, which came into force in 2024, "
                   "classifies medical AI as high-risk, requiring conformity assessments, "
                   "transparency obligations, and post-market monitoring. The WHO's 2021 "
                   "guidance on AI ethics in health emphasises six principles: transparency, "
                   "inclusiveness, responsibility, impartiality, reliability, and security."),
              spacer(),
              body("Algorithmic bias remains a critical concern. A 2019 Science study demonstrated "
                   "that a widely-used healthcare algorithm systematically underestimated the "
                   "severity of illness in Black patients due to using healthcare cost as a "
                   "proxy for need. Re-training the algorithm to correct this bias would increase "
                   "the percentage of Black patients identified as high-risk by 26.3 percentage points."),
              spacer(),
              body("Conclusion: AI offers transformative potential in healthcare but requires "
                   "rigorous validation, diverse training datasets, transparent regulatory pathways, "
                   "and inclusive stakeholder engagement to be deployed safely and equitably. "
                   "Clinical AI should augment, not replace, clinician judgment — particularly "
                   "in high-stakes diagnostic and therapeutic decisions.")]

    doc.build(story)
    print(f"  ✓ Created: {path.name}")

# ──────────────────────────────────────────────
# 3 — TXT: Renewable Energy
# ──────────────────────────────────────────────
def make_renewable_energy_txt():
    path = DATA_DIR / "renewable_energy_overview.txt"
    content = """RENEWABLE ENERGY: GLOBAL OVERVIEW AND TECHNOLOGY OUTLOOK
A Technical Summary — International Energy Agency Perspective, 2024
================================================================

INTRODUCTION

The global energy transition is accelerating at an unprecedented pace. Renewable energy
sources — solar photovoltaic (PV), wind, hydropower, geothermal, and biomass — accounted
for 30% of global electricity generation in 2023, up from 22% in 2015. The cost
reductions achieved in solar and wind technology over the past decade represent one of
the most dramatic deflationary trends ever observed in an energy technology.

SOLAR PHOTOVOLTAIC (PV)

Solar PV is now the cheapest source of new electricity generation in history. The
levelised cost of electricity (LCOE) for utility-scale solar fell from USD 0.37/kWh in
2010 to USD 0.049/kWh in 2023 — a decline of 87% in thirteen years. This cost collapse
was driven by: manufacturing scale (global panel production capacity exceeded 1,000 GW
in 2023); efficiency improvements (commercial monocrystalline silicon cells now achieve
22–24% efficiency, up from 15% in 2010); and the learning rate of approximately 23%
per doubling of cumulative capacity.

Global installed solar PV capacity reached 1,419 GW at the end of 2023. China is the
dominant manufacturer, producing approximately 80% of global solar panels, and the
dominant installer, accounting for 48% of new capacity additions in 2023. India has
emerged as the third-largest market, targeting 500 GW of renewable energy capacity by 2030.

Perovskite solar cells represent the most promising emerging technology. Laboratory
efficiencies have reached 29.1% for perovskite-silicon tandem cells as of 2024.
Commercial deployment is expected by 2026–2028, pending resolution of stability
and lead content challenges.

WIND ENERGY

Wind power supplied approximately 2,300 TWh of electricity globally in 2023 — about
7% of world electricity demand. Onshore wind remains the most cost-competitive renewable
technology in resource-rich regions, with LCOE as low as USD 0.024/kWh in Brazil,
Texas, and parts of northern Europe.

Offshore wind is growing rapidly despite higher costs (LCOE: USD 0.08–0.14/kWh).
The United Kingdom has the world's largest installed offshore wind capacity (14.7 GW),
followed by China (13.4 GW) and Germany (8.5 GW). Floating offshore wind platforms
unlock access to deeper waters where fixed-bottom installations are infeasible,
potentially multiplying the addressable resource by a factor of three globally.

Turbine capacity continues to scale upward. Commercial offshore turbines now routinely
reach 12–15 MW nameplate capacity, with swept diameters exceeding 220 metres. Vestas,
Siemens Gamesa, and CSSC-Haizhuang are the leading manufacturers for offshore applications.

GRID INTEGRATION AND STORAGE

The intermittent nature of solar and wind generation creates grid integration challenges
at high penetration levels. Battery energy storage systems (BESS), primarily lithium-ion,
have become the primary short-duration balancing mechanism. Global installed BESS capacity
reached 185 GW/h in 2023, with costs falling below USD 150/kWh for grid-scale systems.

Pumped hydroelectric storage remains the dominant long-duration storage technology,
accounting for 92% of global installed energy storage capacity (1,392 GW). However,
geographic constraints limit expansion potential. Emerging long-duration storage
technologies — iron-air batteries, compressed air energy storage, and green hydrogen —
are progressing through pilot and demonstration phases.

Green hydrogen, produced via electrolysis powered by renewable electricity, is gaining
attention as a seasonal storage medium and decarbonisation pathway for hard-to-electrify
sectors (steel, cement, shipping, aviation). Current green hydrogen production costs of
USD 4–8/kg are projected to fall to USD 1–2/kg by 2030 at scale, at which point
competitiveness with natural gas-derived hydrogen becomes achievable.

POLICY LANDSCAPE

The US Inflation Reduction Act (2022) committed USD 369 billion to clean energy over
a decade — the largest climate investment in US history. The EU's REPowerEU plan
targets 42.5% renewable electricity by 2030. India's Production Linked Incentive scheme
for solar manufacturing aims to establish 65 GW of domestic module production capacity.

CONCLUSION

The economics of renewable energy are now decisively favourable over new fossil fuel
generation in most markets. The remaining challenges are primarily systemic: grid
infrastructure modernisation, long-duration storage deployment, supply chain
diversification, and policy consistency. Meeting the IEA's Net Zero Emissions by 2050
scenario requires tripling global renewable capacity to 11,000 GW by 2030.
"""
    path.write_text(content, encoding="utf-8")
    print(f"  ✓ Created: {path.name}")

# ──────────────────────────────────────────────
# 4 — TXT: Space Exploration
# ──────────────────────────────────────────────
def make_space_exploration_txt():
    path = DATA_DIR / "space_exploration_summary.txt"
    content = """SPACE EXPLORATION: MILESTONES, MISSIONS, AND FUTURE TRAJECTORIES
A Comprehensive Summary — Prepared by the Aerospace Research Foundation, 2024
================================================================

INTRODUCTION

The 21st century has seen a renaissance in space exploration driven by a convergence
of government ambition and commercial innovation. The entry of private companies —
SpaceX, Blue Origin, Rocket Lab, and others — has dramatically reduced launch costs,
democratising access to orbit and enabling a new era of scientific and commercial missions.

THE COMMERCIAL LAUNCH REVOLUTION

SpaceX's Falcon 9 rocket has become the workhorse of the modern launch industry, achieving
303 consecutive successful missions as of mid-2024. The reusable first-stage booster —
a technology that was widely considered impractical before SpaceX demonstrated it — has
reduced launch costs from approximately USD 54,000/kg (Space Shuttle era) to under
USD 2,700/kg for Falcon 9. The Falcon Heavy, with a payload capacity of 63,800 kg to
low Earth orbit (LEO), remains the most capable operational rocket in the world.

Starship, SpaceX's next-generation fully reusable launch vehicle, is designed to carry
100–150 tonnes to LEO at a target marginal cost of under USD 100/kg. After two rapid
unscheduled disassemblies in 2023, the third integrated flight test in March 2024 achieved
all primary objectives including controlled splashdown of both the Super Heavy booster
and the Starship upper stage. Starship is central to NASA's Artemis programme for
lunar surface access.

ARTEMIS AND THE RETURN TO THE MOON

NASA's Artemis programme aims to return humans to the lunar surface for the first time
since Apollo 17 in 1972. Artemis I (2022) successfully flew the Space Launch System (SLS)
rocket and Orion spacecraft on an uncrewed lunar flyby, validating the architecture.
Artemis II, planned for late 2025, will carry four astronauts on a lunar flyby without
landing. Artemis III, targeting 2026, will land two astronauts at the lunar south pole —
a first for any crewed mission.

The lunar south pole is scientifically significant because permanently shadowed craters
contain water ice deposits confirmed by the LCROSS impact mission and the Chandrayaan-1
orbiter. In-situ resource utilisation (ISRU) — extracting water and converting it to
rocket propellant (liquid hydrogen and liquid oxygen) — could dramatically reduce the
cost and logistical complexity of sustained lunar operations.

China's CNSA is pursuing an independent lunar programme. Chang'e-6 (2024) successfully
collected and returned 1.9 kg of samples from the far side of the Moon — a historic first
that no other agency has achieved. China aims for a crewed lunar landing by 2030.

MARS EXPLORATION

Mars remains the primary destination for robotic scientific exploration. NASA's Perseverance
rover, operating in Jezero Crater since February 2021, has collected 23 rock core samples
with biosignature preservation potential. The Mars Sample Return (MSR) mission, a joint
NASA-ESA initiative, aims to retrieve these samples by 2040.

The Ingenuity helicopter, deployed from Perseverance, completed 72 flights before a
rotor blade failure in January 2024. Its success validated the concept of aerial
reconnaissance on Mars and has influenced the design of the Dragonfly mission to Titan.

SpaceX's long-term goal is Mars colonisation. Elon Musk has outlined a plan for
Starship to carry 100 passengers per trip to Mars, with the ambition of establishing
a self-sustaining city of one million people within 20–30 years. Independent engineers
estimate this timeline as optimistic by at least a factor of three, citing life support,
radiation shielding, and propellant production challenges.

JAMES WEBB SPACE TELESCOPE

Launched in December 2021, the James Webb Space Telescope (JWST) has transformed
observational astronomy. Operating at the Sun-Earth L2 Lagrange point, JWST's
6.5-metre primary mirror and infrared instruments enable observations of unprecedented
depth and resolution. Key early findings include: detection of CO₂ in the atmosphere of
exoplanet WASP-39b (the first definitive atmospheric carbon detection on an exoplanet);
imaging of the Cartwheel Galaxy revealing detailed ring structure; and photometric
identification of galaxy candidates at redshift z > 16, potentially pushing back
the epoch of first galaxy formation to within 300 million years of the Big Bang.

COMMERCIAL SPACE STATIONS AND LOW EARTH ORBIT

The International Space Station (ISS), continuously inhabited since November 2000,
is planned for deorbit by 2030. NASA has awarded contracts to Axiom Space, Voyager Space
(Starlab), and Blue Origin (Orbital Reef) to develop commercial successor stations.
Axiom has already attached a private module to the ISS and is developing its standalone
station for deployment in the late 2020s.

CONCLUSION

Space exploration is entering a period of extraordinary activity. The commercial sector
is driving cost reductions that are expanding access; international competition — particularly
between the US and China — is accelerating timelines; and scientific instruments like JWST
are delivering discoveries at a pace that is challenging theoretical models across cosmology,
planetary science, and astrobiology. The next decade will likely see humans return to the
Moon, the first Mars sample return, and the proliferation of commercial orbital infrastructure.
"""
    path.write_text(content, encoding="utf-8")
    print(f"  ✓ Created: {path.name}")

# ──────────────────────────────────────────────
# 5 — DOCX: Tech Startup Business Plan
# ──────────────────────────────────────────────
def make_business_plan_docx():
    from docx import Document
    from docx.shared import Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    path = DATA_DIR / "tech_startup_business_plan.docx"
    doc = Document()

    # Title
    title = doc.add_heading("NovaMind Technologies — Business Plan 2024", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph("Confidential | Prepared for Series A Investors | September 2024")
    doc.add_paragraph("")

    # Section 1
    doc.add_heading("1. Executive Summary", 1)
    doc.add_paragraph(
        "NovaMind Technologies is an early-stage artificial intelligence company developing "
        "enterprise-grade natural language processing tools for the legal and compliance industry. "
        "Founded in January 2023 by CEO Arjun Mehta and CTO Sofia Reyes, the company has grown "
        "to 18 full-time employees and secured USD 1.2 million in pre-seed funding from Bengaluru "
        "Angels Network and two strategic angel investors."
    )
    doc.add_paragraph(
        "NovaMind's flagship product, LexAI, is an AI-powered contract review platform that reduces "
        "contract due diligence time by 73% according to pilot data from three enterprise clients. "
        "The platform uses fine-tuned large language models combined with a proprietary clause "
        "classification engine to identify risk provisions, flag missing clauses, and benchmark "
        "contract terms against industry standards."
    )
    doc.add_paragraph(
        "The company is seeking USD 4.5 million in Series A funding to expand its engineering team, "
        "accelerate product development, and scale sales and marketing efforts across Southeast Asia "
        "and the Middle East. At current growth rates, NovaMind projects USD 2.1 million in annual "
        "recurring revenue (ARR) by the end of FY2025 and breakeven by Q3 FY2026."
    )

    # Section 2
    doc.add_heading("2. Market Opportunity", 1)
    doc.add_paragraph(
        "The global legal technology (LegalTech) market was valued at USD 29.7 billion in 2023 "
        "and is projected to reach USD 68.4 billion by 2030, growing at a CAGR of 12.8%. "
        "Within this market, contract lifecycle management (CLM) software represents a USD 6.7 "
        "billion segment, driven by increasing regulatory complexity, cross-border transactions, "
        "and demand for operational efficiency in corporate legal departments."
    )
    doc.add_paragraph(
        "The addressable market for NovaMind's initial focus — mid-to-large enterprises in the "
        "financial services, real estate, and technology sectors — is estimated at USD 1.3 billion "
        "annually across South Asia and the Gulf Cooperation Council (GCC) markets. NovaMind targets "
        "companies with annual legal spend exceeding USD 500,000 and in-house legal teams of five "
        "or more attorneys."
    )
    doc.add_paragraph(
        "Key market drivers include: (1) the explosion of contract volume driven by SaaS procurement, "
        "supply chain complexity, and M&A activity; (2) regulatory requirements such as GDPR, DPDP Act "
        "(India), and DIFC regulations mandating contractual data protection clauses; and (3) the "
        "growing acceptance of AI tools by legal professionals, with 67% of in-house counsel "
        "reporting willingness to use AI for routine contract review tasks (Thomson Reuters, 2024)."
    )

    # Section 3
    doc.add_heading("3. Product Overview — LexAI Platform", 1)
    doc.add_paragraph(
        "LexAI is a cloud-native SaaS platform accessible via web browser and API. The platform's "
        "core capabilities are:"
    )
    features = [
        "Automated Contract Ingestion: Supports PDF, DOCX, and TIFF formats. OCR-powered extraction "
        "achieves 98.3% text accuracy on standard legal documents.",
        "Clause Classification Engine: Identifies and labels 87 clause types (indemnification, "
        "limitation of liability, IP ownership, governing law, etc.) with 94.1% F1-score on the "
        "NovaMind Legal Benchmark dataset.",
        "Risk Scoring: Assigns a risk score (1–10) to each contract based on deviation from "
        "market-standard positions, with explanations in plain English.",
        "Comparative Benchmarking: Compares contract terms against a database of 12,000 executed "
        "agreements curated from public M&A disclosures.",
        "Negotiation Suggestions: Generates alternative clause language with legal justification, "
        "reducing back-and-forth with counterparties.",
        "Integration Layer: REST API and pre-built connectors for Salesforce, DocuSign, and SharePoint.",
    ]
    for f in features:
        doc.add_paragraph(f, style="List Bullet")

    # Section 4
    doc.add_heading("4. Financial Projections", 1)
    doc.add_paragraph(
        "NovaMind operates a subscription-based revenue model with three tiers: Starter "
        "(USD 999/month, up to 100 contracts), Professional (USD 2,499/month, unlimited contracts), "
        "and Enterprise (custom pricing, including API access, on-premise deployment, and dedicated support)."
    )
    doc.add_paragraph(
        "Current metrics (as of August 2024): 7 paying customers, USD 38,000 monthly recurring revenue "
        "(MRR), average contract value of USD 28,700 annually, net revenue retention of 112%, and "
        "customer acquisition cost of USD 4,200 against a lifetime value of USD 86,100 (LTV:CAC ratio of 20.5x)."
    )
    doc.add_paragraph(
        "Projected milestones with Series A funding: Q1 FY2025 — 25 enterprise clients, USD 115,000 MRR; "
        "Q3 FY2025 — UAE market launch, GCC partnerships signed; Q4 FY2025 — USD 2.1M ARR, "
        "Series B preparation begins; Q3 FY2026 — EBITDA breakeven at USD 4.8M ARR run rate."
    )

    # Section 5
    doc.add_heading("5. Team and Advisors", 1)
    doc.add_paragraph(
        "Arjun Mehta (CEO): 12 years in enterprise software. Previously VP Product at Zoho "
        "Corporation, where he led the launch of Zoho Contracts serving 14,000 business customers. "
        "MBA from IIM Ahmedabad."
    )
    doc.add_paragraph(
        "Sofia Reyes (CTO): Former Staff Engineer at Google DeepMind (London). PhD in Computational "
        "Linguistics from University of Edinburgh. 8 patents in NLP and document understanding. "
        "Led the research team that developed NovaMind's proprietary clause classification model."
    )
    doc.add_paragraph(
        "Advisory Board includes: Justice (Retd.) Anand Kumar (former High Court judge, legal "
        "domain credibility); Dr. Kavitha Rajan (Professor of AI, IISc Bengaluru); and Marcus "
        "Webb (General Partner, Sequoia Capital Southeast Asia — observer board seat)."
    )

    doc.add_heading("6. Use of Funds", 1)
    doc.add_paragraph(
        "The USD 4.5 million Series A will be deployed as follows: Engineering (45%) — hiring "
        "12 additional engineers to accelerate model training, infrastructure reliability, and "
        "enterprise integrations; Sales & Marketing (30%) — establishing a Dubai office, hiring "
        "4 enterprise sales representatives, and funding digital marketing campaigns; Product & "
        "Research (15%) — expanding the benchmark dataset and developing the next-generation "
        "multi-jurisdictional clause engine; Operations & G&A (10%) — legal, compliance, "
        "HR infrastructure."
    )

    doc.save(str(path))
    print(f"  ✓ Created: {path.name}")

# ──────────────────────────────────────────────
# Run all generators
# ──────────────────────────────────────────────
if __name__ == "__main__":
    print("\n📄  Generating 5 sample knowledge-base documents...\n")
    make_climate_pdf()
    make_ai_healthcare_pdf()
    make_renewable_energy_txt()
    make_space_exploration_txt()
    make_business_plan_docx()
    print("\n✅  All documents created in ./data/\n")
