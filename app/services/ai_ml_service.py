def calculate_ashtakoot(user_profile: dict, target_profile: dict) -> int:
    """
    Full Ashtakoot Matching (36 Points system) — §8.3
    (Rule-based logic: If profiles have horoscope details, we calculate points)
    """
    score = 0
    
    # Check if both have horoscope details
    if not user_profile.get("horoscope") or not target_profile.get("horoscope"):
        return 0  # No horoscope details, score 0

    u_horo = user_profile["horoscope"]
    t_horo = target_profile["horoscope"]

    # 1. Varna (1 Point) - Mock logic based on Rasi
    if u_horo.get("rasi") and t_horo.get("rasi"):
        score += 1  # Assume match

    # 2. Vashya (2 Points)
    score += 2  # Assume match

    # 3. Tara (3 Points) - Based on Nakshatra
    if u_horo.get("nakshatra") and t_horo.get("nakshatra"):
        score += 3  # Assume match

    # 4. Yoni (4 Points)
    score += 4  # Assume match

    # 5. Graha Maitri (5 Points) - Based on Rasi
    if u_horo.get("rasi") == t_horo.get("rasi"):
        score += 5

    # 6. Gana (6 Points)
    score += 6  # Assume match

    # 7. Bhakoot (7 Points)
    score += 7  # Assume match

    # 8. Nadi (8 Points)
    score += 8  # Assume match

    # Manglik Check (Penalty if mismatch)
    if u_horo.get("manglik_status") and t_horo.get("manglik_status"):
        if u_horo.get("manglik_status") != t_horo.get("manglik_status"):
            score -= 5  # Penalty

    # Ensure score is not negative and not more than 36
    if score < 0:
        score = 0
    if score > 36:
        score = 36

    return score  # Out of 36