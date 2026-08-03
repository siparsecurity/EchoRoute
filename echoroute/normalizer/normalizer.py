"""
Normalizer.

Dedupes resolved endpoints and assigns a risk level based on keywords
found in the path or the recovered original file and name, so results
can be triaged instead of read as one flat list.
"""

HIGH_RISK_KEYWORDS = (
    "admin", "internal", "debug", "delete", "config", "secret",
    "private", "backup", "root", "superuser", "reset-password",
)

MEDIUM_RISK_KEYWORDS = (
    "staging", "dev", "test", "beta", "user", "account", "auth",
    "token", "session", "upload", "export",
)


def score_risk(candidate):
    """Assign a risk level based on keywords across path, file, and name."""
    haystack = " ".join(filter(None, [
        candidate.get("path", ""),
        candidate.get("original_file") or "",
        candidate.get("original_name") or "",
    ])).lower()

    if any(keyword in haystack for keyword in HIGH_RISK_KEYWORDS):
        return "high"
    if any(keyword in haystack for keyword in MEDIUM_RISK_KEYWORDS):
        return "medium"
    return "low"


def normalize(candidates):
    """
    Dedupe candidates by path, keeping the most informative version of
    each (the one with a resolved original file, if any exist), and add
    a risk score to each surviving entry.
    """
    best_by_path = {}

    for candidate in candidates:
        path = candidate["path"]
        existing = best_by_path.get(path)

        if existing is None:
            best_by_path[path] = candidate
        elif candidate.get("original_file") and not existing.get("original_file"):
            best_by_path[path] = candidate

    results = list(best_by_path.values())
    for candidate in results:
        candidate["risk"] = score_risk(candidate)

    results.sort(key=lambda c: {"high": 0, "medium": 1, "low": 2}[c["risk"]])
    return results
