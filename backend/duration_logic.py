def calculate_target_words(duration_minutes):

    # Time distribution
    intro = duration_minutes * 0.10
    explanation = duration_minutes * 0.50
    examples = duration_minutes * 0.20
    activities = duration_minutes * 0.15
    recap = duration_minutes * 0.05

    # Notes time (important for content generation)
    note_minutes = explanation + examples

    # Word calculation (UPDATED ✅)
    target_words = int(note_minutes * 65)

    return {
        "intro": round(intro),
        "explanation": round(explanation),
        "examples": round(examples),
        "activities": round(activities),
        "recap": round(recap),
        "note_minutes": round(note_minutes),   # 👈 added (useful for debugging/UI)
        "target_words": target_words
    }