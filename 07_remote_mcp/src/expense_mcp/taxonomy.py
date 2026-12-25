import re


TAXONOMY: dict[str, dict[str, tuple[str, ...]]] = {
    "expense": {
        "food_and_drink": ("groceries", "restaurants", "coffee"),
        "housing": ("rent", "maintenance"),
        "transport": ("public_transit", "fuel", "rideshare", "parking"),
        "utilities": ("electricity", "water", "internet", "phone"),
        "health": ("medical", "pharmacy", "fitness"),
        "shopping": ("clothing", "electronics", "household"),
        "entertainment": ("movies", "games", "events"),
        "education": ("books", "courses"),
        "travel": ("flights", "lodging"),
        "other": ("miscellaneous",),
    },
    "income": {
        "employment": ("salary", "bonus"),
        "freelance": ("contract_work",),
        "investments": ("dividends", "interest"),
        "gifts": ("gift",),
        "refunds": ("refund",),
        "other": ("miscellaneous",),
    },
}

CATEGORY_ALIASES = {
    "food": "food_and_drink",
    "food_dining": "food_and_drink",
    "dining": "food_and_drink",
    "transportation": "transport",
    "medical": "health",
    "salary": "employment",
    "investment": "investments",
    "refund": "refunds",
}

SUBCATEGORY_ALIASES = {
    "food_and_drink": {
        "grocery": "groceries",
        "dining": "restaurants",
        "dining_out": "restaurants",
        "eating_out": "restaurants",
        "cafe": "coffee",
    },
    "housing": {"home_repair": "maintenance"},
    "transport": {
        "transit": "public_transit",
        "public_transport": "public_transit",
        "taxi": "rideshare",
        "ride_share": "rideshare",
    },
    "health": {
        "healthcare": "medical",
        "doctor": "medical",
        "medicine": "pharmacy",
    },
    "shopping": {"clothes": "clothing", "home": "household"},
    "entertainment": {"movie": "movies", "game": "games", "concerts": "events"},
    "education": {"book": "books", "class": "courses"},
    "travel": {"flight": "flights", "hotel": "lodging", "accommodation": "lodging"},
    "employment": {"wages": "salary", "paycheck": "salary"},
    "freelance": {"contract": "contract_work", "consulting": "contract_work"},
    "investments": {"dividend": "dividends", "investment_income": "dividends"},
    "gifts": {},
    "refunds": {},
    "other": {"misc": "miscellaneous", "uncategorized": "miscellaneous"},
}


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.strip().casefold()).strip("_")


def normalize_category(
    kind: str,
    category: str,
    subcategory: str,
) -> tuple[str, str]:
    normalized_kind = _slug(kind)
    if normalized_kind not in TAXONOMY:
        raise ValueError("kind must be 'expense' or 'income'.")

    normalized_category = _slug(category)
    canonical_category = CATEGORY_ALIASES.get(
        normalized_category,
        normalized_category,
    )
    allowed_subcategories = TAXONOMY[normalized_kind].get(canonical_category)
    if allowed_subcategories is None:
        allowed = ", ".join(TAXONOMY[normalized_kind])
        raise ValueError(
            f"Unknown {normalized_kind} category {category!r}. "
            f"Choose one of: {allowed}."
        )

    normalized_subcategory = _slug(subcategory)
    canonical_subcategory = SUBCATEGORY_ALIASES.get(
        canonical_category,
        {},
    ).get(normalized_subcategory, normalized_subcategory)
    if canonical_subcategory not in allowed_subcategories:
        allowed = ", ".join(allowed_subcategories)
        raise ValueError(
            f"Unknown subcategory {subcategory!r} for {canonical_category}. "
            f"Choose one of: {allowed}."
        )

    return canonical_category, canonical_subcategory
