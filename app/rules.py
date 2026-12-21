def category_for(description: str) -> str:
    text = description.casefold()
    if any(w in text for w in ("room", "bed", "nursing")):
        return "Room and care"
    if any(w in text for w in ("medicine", "drug", "tablet", "pharmacy")):
        return "Medicines"
    if any(w in text for w in ("test", "scan", "x-ray", "procedure", "lab")):
        return "Tests and procedures"
    if any(w in text for w in ("doctor", "consult", "visit")):
        return "Consultation"
    return "Other"
