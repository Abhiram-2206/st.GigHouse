"""Neutral, explainable fraud-risk indicator evaluation for gig listings.

IMPORTANT: Outputs transparent risk indicators rather than asserting fraud/scams.
"""

from typing import Any

UPFRONT_FEE_PHRASES = (
    "registration fee",
    "joining fee",
    "security deposit",
    "pay to apply",
    "upfront fee",
    "training fee",
    "processing fee",
)

UNSAFE_PAYMENT_PHRASES = (
    "share otp",
    "send otp",
    "upi pin",
    "cvv",
    "card pin",
    "bank login",
    "netbanking password",
    "crypto only",
    "gift card",
)


def evaluate_gig_risk(
    *,
    title: str,
    description: str,
    deliverables: str,
    budget_inr: float,
    duration_days: int,
    required_hours_per_week: int,
    employer_description: str | None,
    contact_info_present: bool,
    verification_status: str,
) -> tuple[str, list[dict[str, Any]]]:
    """Return (risk_level, indicators[]) using transparent heuristic rules."""
    combined = f"{title} {description} {deliverables}".lower()
    indicators: list[dict[str, Any]] = []
    severity_rank = {"low": 0, "caution": 1, "high": 2}
    highest = "low"

    def add(code: str, level: str, message: str) -> None:
        nonlocal highest
        indicators.append({"code": code, "level": level, "message": message})
        if severity_rank[level] > severity_rank[highest]:
            highest = level

    for phrase in UPFRONT_FEE_PHRASES:
        if phrase in combined:
            add(
                "upfront_fee",
                "high",
                f"Risk Indicator: listing text mentions '{phrase}'. "
                "Legitimate student gigs should not require upfront fees.",
            )
            break

    for phrase in UNSAFE_PAYMENT_PHRASES:
        if phrase in combined:
            add(
                "unsafe_payment_request",
                "high",
                f"Risk Indicator: listing text mentions '{phrase}'. "
                "Never share OTPs, PINs, or banking credentials.",
            )
            break

    est_total_hours = max(1.0, (duration_days / 7.0) * required_hours_per_week)
    hourly_rate = budget_inr / est_total_hours
    if hourly_rate >= 2500.0:
        add(
            "unrealistic_pay",
            "caution",
            f"Caution Indicator: implied rate (~₹{hourly_rate:.0f}/hr) is unusually high "
            "for a typical student micro-gig; verify scope carefully.",
        )

    if not (employer_description and employer_description.strip()) or not contact_info_present:
        add(
            "missing_employer_info",
            "caution",
            "Caution Indicator: employer profile is missing organization description "
            "or contact indicator metadata.",
        )

    if verification_status == "unverified":
        add(
            "unverified_employer",
            "caution",
            "Informational Indicator: simulated employer status is currently 'unverified'.",
        )

    if not indicators:
        indicators.append(
            {
                "code": "baseline_clear",
                "level": "low",
                "message": (
                    "No upfront-fee, unsafe-payment, or missing-scope indicators detected "
                    "(heuristic demo check — not formal verification)."
                ),
            }
        )

    return highest, indicators
