"""Domain, channel and name lists for random case mode. Every company and agent name is fictional."""
from __future__ import annotations

import random
from dataclasses import dataclass

DIFFICULTY_ALIASES = {"S": "easy", "M": "medium", "L": "hard", "easy": "easy", "medium": "medium", "hard": "hard"}
CHANNEL_ALIASES = {"phone": "voice", "voice": "voice", "chat": "chat", "email": "chat"}

# difficulty -> (rules, tools, scenarios)
SIZES = {"easy": (7, 3, 6), "medium": (10, 4, 9), "hard": (13, 5, 12)}


@dataclass(frozen=True)
class Domain:
    key: str
    what: str  # one line used in the prompt
    user_role: str
    handover_name: str
    companies: tuple[str, ...]


DOMAINS: tuple[Domain, ...] = (
    Domain("pharmacy refills", "refill prescriptions and check order status for a pharmacy chain", "customer", "handover",
           ("Marlowe Pharmacy", "Greenleaf Apotheke", "Brindle Health Stores")),
    Domain("hotel bookings", "change dates or cancel reservations for a hotel group", "guest", "transfer",
           ("Harbourlight Hotels", "Pinecrest Stays", "Solstice Inns")),
    Domain("library loans", "renew loans, place holds and handle fines for a city library", "member", "handover",
           ("Eastbrook Public Library", "Lindenhall Libraries", "Quill & Ledger Library")),
    Domain("bike rental", "unlock, extend or report a problem with a rented bike", "rider", "escalation",
           ("Spoke & Co Bikes", "Velomo Rentals", "Tandem City Bikes")),
    Domain("utility meter readings", "submit meter readings and explain a bill line for an energy supplier", "customer", "handover",
           ("Brightfield Energy", "Northgrid Power", "Cobalt Water & Gas")),
    Domain("dental appointments", "book, move or cancel appointments for a dental practice group", "patient", "transfer",
           ("Smilecraft Dental", "Oakhill Dental Care", "Brightwell Dentists")),
    Domain("gym memberships", "freeze, upgrade or cancel memberships at a gym chain", "member", "handover",
           ("Ironleaf Fitness", "Pulsepoint Gyms", "Stride Club")),
    Domain("car rental", "extend, return or report damage on a rental car", "customer", "handover",
           ("Roadwise Rentals", "Kestrel Car Hire", "Meridian Motors Rental")),
    Domain("restaurant reservations", "book, change or cancel table reservations for a restaurant group", "guest", "transfer",
           ("Saffron & Salt", "The Copper Fork Group", "Juniper Table")),
    Domain("electronics repair", "check repair status and book drop-off for an electronics repair chain", "customer", "handover",
           ("FixForge Repairs", "Circuitry Care", "Patchwork Electronics Service")),
    Domain("school administration", "report an absence, change pickup details and check term dates for a school", "parent", "transfer",
           ("Westmere Primary School", "Ashgrove Academy", "Fernhill School")),
    Domain("parking permits", "buy, renew or cancel resident parking permits for a city council", "resident", "handover",
           ("Ashford Borough Council", "Millbridge City Services", "Stonebridge Council")),
)

AGENT_NAMES = ("Ada", "Milo", "Tessa", "Jori", "Nell", "Pip", "Rhea", "Soren", "Wren", "Yara", "Otto", "Livia")
CHANNELS = ("voice", "chat")


def pick_domain(key: str | None, rng: random.Random) -> Domain:
    if key:
        for d in DOMAINS:
            if key.lower() in d.key.lower():
                return d
        # unknown domain: a custom entry the model works out itself
        return Domain(key, f"handle requests in the domain: {key}", "customer", "handover", ())
    return rng.choice(DOMAINS)


def random_choices(seed: int | None, domain: str | None = None, difficulty: str | None = None, channel: str | None = None) -> dict:
    """Pick domain, company, agent name, channel and difficulty from the lists, by seed."""
    rng = random.Random(seed)
    d = pick_domain(domain, rng)
    company = rng.choice(d.companies) if d.companies else None
    agent = rng.choice(AGENT_NAMES)
    diff = DIFFICULTY_ALIASES[difficulty] if difficulty else rng.choice(("easy", "medium", "hard"))
    chan = CHANNEL_ALIASES[channel] if channel else rng.choice(CHANNELS)
    return {"domain": d, "company": company, "agent_name": agent, "difficulty": diff, "channel": chan}
