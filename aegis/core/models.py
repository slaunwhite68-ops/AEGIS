"""Shared vocabularies. Every stored result carries one of these labels so the UI and exports never
present a heuristic or inferred statement as a measured or confirmed one."""
from enum import Enum


class ClaimType(str, Enum):
    MEASURED = "measured"          # produced by running code here, with stored inputs/outputs
    THEORETICAL = "theoretical"    # follows from a proof or exact identity
    HEURISTIC = "heuristic"        # follows from a stated assumption (e.g. smooth-number independence)
    UNVERIFIED = "unverified"      # imported or asserted, not re-checked


class Confidence(str, Enum):
    CONFIRMED = "confirmed"        # directly observed by a collector (file parsed, handshake completed)
    INFERRED = "inferred"          # derived from other observations by a documented rule
    UNKNOWN = "unknown"            # relationship suspected, no supporting observation


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class Verification(str, Enum):
    OPEN = "open"                          # observed, not yet remediated
    REMEDIATION_CLAIMED = "remediation_claimed"
    VERIFIED_FIXED = "verified_fixed"      # a later scan no longer observes the condition
    RETEST_FAILED = "retest_failed"        # a later scan still observes it
    ACCEPTED_RISK = "accepted_risk"
    FALSE_POSITIVE = "false_positive"


SEVERITY_ORDER = {s.value: i for i, s in enumerate(Severity)}
