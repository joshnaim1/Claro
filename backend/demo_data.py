"""Pre-built demo documents for the Claro hackathon demo flow.

Contains two demo documents with intentional accessibility problems:
- CHEM 202: Molecular Orbital Theory (primary) — chemistry, ~23/100 score
- HIST 101: The Industrial Revolution (secondary) — history/humanities

Kept SHORT (~500 words each) so Bedrock transforms complete in <15 seconds.
"""

import uuid
from datetime import datetime, timezone

from models import IngestionResult, Section, TraceEntry


# ---------------------------------------------------------------------------
# Primary Demo: CHEM 202 — Molecular Orbital Theory (SHORT version)
# ---------------------------------------------------------------------------
# Intentional accessibility problems:
#   - Title as bold text, heading fields empty
#   - 4 figure references with no alt text
#   - Dense paragraphs with long sentences (30+ words)
#   - 1 data table with no header markup
#   - Jargon without definitions (LCAO, antibonding, nodal plane, sigma-star)

DEMO_PRIMARY = {
    "title": "CHEM 202: Molecular Orbital Theory — Supplemental Reading",
    "source_type": "demo",
    "sections": [
        {
            "heading": "",  # Intentionally missing heading
            "content": (
                "**CHEM 202: Molecular Orbital Theory — Supplemental Reading**\n\n"
                "Molecular orbital theory, which was originally developed by Friedrich Hund and "
                "Robert S. Mulliken in the early twentieth century as an alternative to the valence "
                "bond approach championed by Linus Pauling, provides a comprehensive quantum mechanical "
                "framework for understanding the electronic structure of molecules by constructing "
                "molecular orbitals as linear combinations of atomic orbitals, commonly abbreviated as "
                "LCAO, wherein each molecular orbital extends over the entire molecule rather than being "
                "localized between specific pairs of atoms. The LCAO approximation assumes that when two "
                "atomic orbitals of comparable energy and appropriate symmetry overlap, they combine to "
                "form two molecular orbitals — one bonding orbital at lower energy that concentrates "
                "electron density in the internuclear region, and one antibonding orbital at higher "
                "energy that features a nodal plane perpendicular to the bond axis, conventionally "
                "designated with an asterisk notation such as sigma-star or pi-star."
            ),
        },
        {
            "heading": "",  # Missing heading
            "content": (
                "[Figure 1: Molecular orbital energy diagram for homonuclear diatomic molecules]\n\n"
                "[Figure 2: Contour plots of bonding and antibonding molecular orbitals from 2p atomic orbitals]\n\n"
                "The molecular orbital energy level diagram reveals a critically important phenomenon "
                "known as s-p mixing that fundamentally alters the expected energy ordering of the "
                "molecular orbitals for the lighter elements lithium through nitrogen, causing the "
                "sigma-2p bonding orbital to rise above the pi-2p bonding orbitals in energy, a reversal "
                "that does not occur for oxygen and fluorine because the larger effective nuclear charge "
                "contracts the 2s orbitals sufficiently to reduce the s-p energy gap. Students should "
                "note that the bond order, calculated as one-half the difference between bonding and "
                "antibonding electrons, provides a quantitative measure of bond strength where a bond "
                "order of zero indicates instability and three corresponds to a triple bond as in N2."
            ),
        },
        {
            "heading": "",  # Missing heading — table section
            "content": (
                "The following data summarizes molecular orbital configurations for second-period "
                "homonuclear diatomic molecules:\n\n"
                "Li2 | (sigma-2s)^2 | 1 | 267 kJ/mol | 110 pm | Diamagnetic\n"
                "B2 | ...(pi-2p)^2 | 1 | 290 kJ/mol | 159 pm | Paramagnetic\n"
                "C2 | ...(pi-2p)^4 | 2 | 620 kJ/mol | 124 pm | Diamagnetic\n"
                "N2 | ...(sigma-2p)^2(pi-2p)^4 | 3 | 945 kJ/mol | 110 pm | Diamagnetic\n"
                "O2 | ...(pi-star-2p)^2 | 2 | 498 kJ/mol | 121 pm | Paramagnetic\n"
                "F2 | ...(pi-star-2p)^4 | 1 | 155 kJ/mol | 142 pm | Diamagnetic\n\n"
                "The paramagnetic behavior of molecular oxygen, which was one of the earliest successes "
                "of molecular orbital theory, arises because the two highest-energy electrons in O2 "
                "occupy degenerate pi-star-2p antibonding orbitals with parallel spins per Hund's rule, "
                "resulting in two unpaired electrons that interact with external magnetic fields."
            ),
        },
        {
            "heading": "",  # Missing heading
            "content": (
                "[Figure 3: Photoelectron spectrum of N2 showing ionization energies]\n\n"
                "[Figure 4: Comparison of sigma and pi orbital overlap geometries]\n\n"
                "Photoelectron spectroscopy provides direct experimental evidence for the molecular "
                "orbital energy level ordering by measuring ionization energies required to remove "
                "electrons from each occupied molecular orbital, where each peak corresponds to a "
                "specific orbital and vibrational fine structure reveals whether the electron was "
                "removed from a bonding orbital or nonbonding orbital. Students preparing for the "
                "midterm should be able to construct MO energy level diagrams, determine bond orders, "
                "predict magnetic properties, and explain the physical basis of s-p mixing."
            ),
        },
    ],
}


# ---------------------------------------------------------------------------
# Secondary Demo: HIST 101 — The Industrial Revolution (SHORT version)
# ---------------------------------------------------------------------------

DEMO_SECONDARY = {
    "title": "HIST 101: The Industrial Revolution and Its Social Consequences",
    "source_type": "demo",
    "sections": [
        {
            "heading": "",  # Intentionally missing heading
            "content": (
                "**HIST 101: The Industrial Revolution — Lecture 9: Social Transformation**\n\n"
                "The Industrial Revolution, which historians generally date from approximately 1760 "
                "to 1840 in Britain, represented not merely a technological transformation but a "
                "fundamental restructuring of social relations and economic organization, driven by "
                "the convergence of the enclosure movement that displaced rural populations, the "
                "accumulation of merchant capital through colonial trade, cheap coal energy, and "
                "innovations in textile manufacturing — the spinning jenny, water frame, and power "
                "loom — that created what Karl Marx would characterize as the proletariat, workers "
                "who owned nothing but their labor power."
            ),
        },
        {
            "heading": "",  # Missing heading
            "content": (
                "[Figure 1: Map of industrialization spread across Britain, 1760-1840]\n\n"
                "[Figure 2: Child laborers in a Lancashire cotton mill, circa 1830]\n\n"
                "The social consequences were profound and contradictory, producing unprecedented "
                "wealth alongside human misery, as the factory system demanded disciplined workers "
                "operating on clock time, with children as young as five working sixteen-hour shifts "
                "in conditions Friedrich Engels documented as fundamentally dehumanizing in his 1845 "
                "work on Manchester's working-class neighborhoods. The laissez-faire philosophy "
                "provided justification for absent labor protections."
            ),
        },
        {
            "heading": "",  # Missing heading — table
            "content": (
                "Key economic indicators of British industrialization:\n\n"
                "1760 | 2.5M urban | 15% industrial | £12.7M exports | 6.2M tons coal\n"
                "1800 | 5.1M urban | 24% industrial | £31.5M exports | 11.0M tons coal\n"
                "1840 | 8.9M urban | 38% industrial | £102.3M exports | 33.7M tons coal\n\n"
                "Resistance took many forms, from the Luddites destroying machinery to Chartism "
                "demanding universal suffrage, and the early trade union movement which despite "
                "being illegal under the Combination Acts continued organizing clandestinely."
            ),
        },
        {
            "heading": "",  # Missing heading
            "content": (
                "[Figure 3: Diagram of a Watt steam engine]\n\n"
                "The legislative response was slow, from the unenforced 1802 Apprentices Act through "
                "the 1833 Factory Act establishing inspectors, the 1842 Mines Act prohibiting child "
                "labor underground, and the 1847 Ten Hours Act, each representing a compromise between "
                "industrial capitalists and humanitarian reformers that gradually established the "
                "principle of state regulation of employment conditions."
            ),
        },
    ],
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_demo_ingestion(demo_type: str) -> IngestionResult:
    """Return a pre-built IngestionResult for demo purposes."""
    now = datetime.now(timezone.utc).isoformat()

    if demo_type.lower() in ("secondary", "2"):
        data = DEMO_SECONDARY
        label = "HIST 101"
    else:
        data = DEMO_PRIMARY
        label = "CHEM 202"

    raw_text = "\n\n".join(s["content"] for s in data["sections"])
    word_count = len(raw_text.split())

    sections = [
        Section(heading=s["heading"], content=s["content"])
        for s in data["sections"]
    ]

    trace = [
        TraceEntry(agent="ingestion", action=f"Loading demo: {label}", timestamp=now, elapsed="0.0s"),
        TraceEntry(agent="ingestion", action=f"{len(sections)} sections, {word_count} words", timestamp=now, elapsed="0.1s"),
        TraceEntry(agent="ingestion", action="Done", timestamp=now, elapsed="0.2s"),
    ]

    return IngestionResult(
        document_id=str(uuid.uuid4()),
        title=data["title"],
        sections=sections,
        raw_text=raw_text,
        source_type="demo",
        page_count=0,
        word_count=word_count,
        trace=trace,
    )
