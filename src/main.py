"""
Command line runner for the Music Recommender Simulation.
"""

from recommender import load_songs, recommend_songs


PROFILES = {
    "Default": {
        "favorite_genre": "pop",
        "favorite_mood":  "happy",
        "target_energy":  0.66,
        "likes_acoustic": 0.6,
        "target_valence": 0.45,
        "target_tempo":   85,
    },

    "Contradictory (High Energy + Sad Mood)": {
        # Only a few sad songs exist — high energy target conflicts with sad mood.
        "favorite_genre": "blues",
        "favorite_mood":  "sad",
        "target_energy":  0.90,
        "likes_acoustic": 0.0,
        "target_valence": 0.25,
        "target_tempo":   100,
    },

    "Acoustic Float Bug Probe": {
        # likes_acoustic=0.1 is truthy — scores identically to 0.9. Bug surface test.
        "favorite_genre": "folk",
        "favorite_mood":  "melancholic",
        "target_energy":  0.35,
        "likes_acoustic": 0.1,
        "target_valence": 0.40,
        "target_tempo":   76,
    },

    "Nonexisting Genre": {
        # 'opera' is not in the catalog — triggers genre-gap critique warning.
        "favorite_genre": "opera",
        "favorite_mood":  "romantic",
        "target_energy":  0.50,
        "likes_acoustic": 0.8,
        "target_valence": 0.75,
        "target_tempo":   90,
    },

    "Acoustic + High Energy Tension": {
        # Acoustic preference with very high target energy — triggers profile-tension warning.
        "favorite_genre": "soul",
        "favorite_mood":  "uplifting",
        "target_energy":  0.85,
        "likes_acoustic": True,
        "target_valence": 0.80,
        "target_tempo":   110,
    },
}


def _tier_badge(tier: str) -> str:
    return {"HIGH": "[HIGH]", "MEDIUM": "[MED] ", "LOW": "[LOW] "}.get(tier, f"[{tier}]")


def main() -> None:
    songs = load_songs("../data/songs.csv")

    for profile_name, user_prefs in PROFILES.items():
        recommendations, critique = recommend_songs(user_prefs, songs, k=5)

        width = 62
        print("\n" + "=" * width)
        print(f" PROFILE: {profile_name}".center(width))
        print(" MUSIC RECOMMENDATIONS".center(width))
        print("=" * width)

        for rank, (song, score, explanation, reliability, tier) in enumerate(recommendations, 1):
            badge = _tier_badge(tier)
            print(f"\n  #{rank}  {song['title']}  —  {song['artist']}")
            print(f"       {song['genre'].upper()} | {song['mood']} | {song['tempo_bpm']:.0f} BPM")
            print(f"       Score:       {score:.4f}  {'#' * int(score * 20):<20} {score * 100:.1f}%")
            print(f"       Reliability: {reliability:.2f}   {badge}")
            print(f"       Why this song:")
            for reason in explanation.split(", "):
                print(f"         • {reason}")
            print("  " + "-" * (width - 2))

        print(f"\n  --- System Critique  ({critique.overall_confidence} confidence) ---")
        if critique.warnings:
            for w in critique.warnings:
                print(f"  !  {w}")
            for s in critique.suggestions:
                print(f"  >  {s}")
        else:
            print("  No issues detected. Recommendations look solid.")

        print("\n" + "=" * width + "\n")


if __name__ == "__main__":
    main()
