"""Labels for document extraction review."""
LABELS = {
    "patient_name": "मरीज़ का नाम", "hospital_name": "अस्पताल का नाम", "hospital_address": "अस्पताल का पता",
    "bill_number": "बिल नंबर", "invoice_date": "बिल की तारीख", "admission_date": "भर्ती की तारीख",
    "discharge_date": "छुट्टी की तारीख", "doctor_name": "डॉक्टर का नाम", "department": "विभाग",
    "treatment_category": "उपचार की श्रेणी", "subtotal": "उप योग", "tax": "कर", "discount": "छूट",
    "total": "कुल राशि", "amount_paid": "चुकाई गई राशि", "outstanding": "बकाया राशि",
    "patient_paid": "मरीज द्वारा भुगतान", "insurer_paid": "बीमा कंपनी द्वारा भुगतान",
    "insurer": "बीमा कंपनी", "policy_name": "पॉलिसी का नाम", "policy_number": "पॉलिसी नंबर",
    "policyholder": "पॉलिसी धारक", "insured_members": "बीमित सदस्य", "sum_insured": "बीमित राशि",
    "start_date": "आरंभ की तारीख", "expiry_date": "समाप्ति की तारीख", "premium": "प्रीमियम",
    "room_limit": "कमरे की सीमा", "icu_limit": "आईसीयू सीमा", "copayment": "सह भुगतान",
    "deductible": "कटौती योग्य राशि", "waiting_period": "प्रतीक्षा अवधि", "pre_existing": "पहले से मौजूद बीमारी",
    "exclusions": "अपवाद", "sublimits": "उप सीमाएं", "restoration": "बहाली लाभ",
    "no_claim_bonus": "नो क्लेम बोनस", "network_hospitals": "नेटवर्क अस्पताल",
    "claim_procedure": "दावा प्रक्रिया", "required_documents": "आवश्यक दस्तावेज़",
}


def label(key: str, language: str) -> str:
    return LABELS.get(key, key) if language == "Hindi" else key.replace("_", " ").title()
