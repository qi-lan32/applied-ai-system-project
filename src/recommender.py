from typing import List, Dict, Tuple
from dataclasses import dataclass, field


@dataclass
class Song:
    id: int
    title: str
    artist: str
    genre: str
    mood: str
    energy: float
    tempo_bpm: float
    valence: float
    danceability: float
    acousticness: float


@dataclass
class UserProfile:
    favorite_genre: str
    favorite_mood: str
    target_energy: float
    likes_acoustic: float = False
    target_valence: float = 0.5
    target_tempo: float = 100.0


@dataclass
class CritiqueReport:
    warnings: List[str]
    suggestions: List[str]
    overall_confidence: str  # "HIGH", "MEDIUM", or "LOW"


def _reliability(score: float, genre_match: bool, mood_match: bool, margin: float) -> Tuple[float, str]:
    """Compute a reliability score (0-1) and tier for a single recommendation."""
    hard_ratio = (int(genre_match) + int(mood_match)) / 2.0
    norm_margin = min(margin / 0.30, 1.0)
    r = round(hard_ratio * 0.50 + score * 0.30 + norm_margin * 0.20, 4)
    tier = "HIGH" if r >= 0.65 else ("MEDIUM" if r >= 0.35 else "LOW")
    return r, tier


class Recommender:
    def __init__(self, songs: List[Song]):
        self.songs = songs

    def _score_song(self, user: UserProfile, song: Song) -> Tuple[float, List[str], bool, bool]:
        """Returns (score, reasons, genre_match, mood_match)."""
        reasons = []

        genre_match = song.genre == user.favorite_genre
        if genre_match:
            genre_score = 1.0
            reasons.append(f"Matches your favorite genre '{user.favorite_genre}' (+0.35)")
        else:
            genre_score = 0.0

        mood_match = song.mood == user.favorite_mood
        if mood_match:
            mood_score = 1.0
            reasons.append(f"Matches your preferred mood '{user.favorite_mood}' (+0.25)")
        else:
            mood_score = 0.0

        energy_score = 1.0 - abs(song.energy - user.target_energy)
        reasons.append(
            f"Energy level {song.energy:.2f} is "
            f"{'close to' if energy_score >= 0.8 else 'somewhat near'} "
            f"your target {user.target_energy:.2f} (+{energy_score * 0.20:.2f})"
        )

        if (user.likes_acoustic and song.acousticness > 0.5) or \
           (not user.likes_acoustic and song.acousticness <= 0.5):
            acoustic_score = 1.0
            pref = "acoustic" if user.likes_acoustic else "non-acoustic"
            reasons.append(f"Fits your {pref} preference (acousticness {song.acousticness:.2f}) (+0.12)")
        else:
            acoustic_score = 0.0

        valence_score = 1.0 - abs(song.valence - user.target_valence)
        reasons.append(
            f"Positivity/valence {song.valence:.2f} aligns with "
            f"your target {user.target_valence:.2f} (+{valence_score * 0.08:.2f})"
        )

        score = (genre_score    * 0.35
               + mood_score     * 0.25
               + energy_score   * 0.20
               + acoustic_score * 0.12
               + valence_score  * 0.08)

        return round(score, 4), reasons, genre_match, mood_match

    def recommend(self, user: UserProfile, k: int = 5) -> List[Song]:
        scored = [
            (song, self._score_song(user, song)[0])
            for song in self.songs
        ]
        scored.sort(key=lambda x: x[1], reverse=True)
        return [song for song, _ in scored[:k]]

    def explain_recommendation(self, user: UserProfile, song: Song) -> str:
        score, reasons, _, _ = self._score_song(user, song)
        lines = [f"Why '{song.title}' by {song.artist} was recommended (score: {score:.4f}):"]
        for i, reason in enumerate(reasons, 1):
            lines.append(f"  {i}. {reason}")
        return "\n".join(lines)


def load_songs(csv_path: str) -> List[Dict]:
    import csv
    print(f"Loading songs from {csv_path}...")
    songs = []
    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            songs.append({
                'id': int(row['id']),
                'title': row['title'],
                'artist': row['artist'],
                'genre': row['genre'],
                'mood': row['mood'],
                'energy': float(row['energy']),
                'tempo_bpm': float(row['tempo_bpm']),
                'valence': float(row['valence']),
                'danceability': float(row['danceability']),
                'acousticness': float(row['acousticness']),
            })
    return songs


def score_song(user_prefs: Dict, song: Dict) -> Tuple[float, List[str], bool, bool]:
    """
    Scores a single song. Returns (score, reasons, genre_match, mood_match).

    score = genre(0.35) + mood(0.25) + energy(0.20) + acoustic(0.12) + valence(0.08)
    """
    reasons = []

    genre_match = song['genre'] == user_prefs['favorite_genre']
    if genre_match:
        genre_score = 1.0
        reasons.append(f"genre match (+{1.0 * 0.35:.2f})")
    else:
        genre_score = 0.0

    mood_match = song['mood'] == user_prefs['favorite_mood']
    if mood_match:
        mood_score = 1.0
        reasons.append(f"mood match (+{1.0 * 0.25:.2f})")
    else:
        mood_score = 0.0

    energy_score = 1.0 - abs(song['energy'] - user_prefs['target_energy'])
    reasons.append(f"energy fit (+{energy_score * 0.20:.2f})")

    likes_acoustic = user_prefs.get('likes_acoustic', False)
    if (likes_acoustic and song['acousticness'] > 0.5) or \
       (not likes_acoustic and song['acousticness'] <= 0.5):
        acoustic_score = 1.0
        reasons.append(f"acoustic preference match (+{1.0 * 0.12:.2f})")
    else:
        acoustic_score = 0.0

    valence_score = 1.0 - abs(song['valence'] - user_prefs['target_valence'])
    reasons.append(f"valence fit (+{valence_score * 0.08:.2f})")

    score = (genre_score    * 0.35
           + mood_score     * 0.25
           + energy_score   * 0.20
           + acoustic_score * 0.12
           + valence_score  * 0.08)

    return round(score, 4), reasons, genre_match, mood_match


def critique_recommendations(
    user_prefs: Dict,
    all_scored: List[Tuple[Dict, float, bool, bool]],
) -> CritiqueReport:
    """
    Analyzes the full scored catalog and returns a CritiqueReport with warnings,
    suggestions, and an overall confidence tier.
    """
    warnings: List[str] = []
    suggestions: List[str] = []

    scores       = [s    for _, s, _, _  in all_scored]
    genre_hits   = [gm   for _, _, gm, _ in all_scored]
    mood_hits    = [mm   for _, _, _, mm in all_scored]

    if not any(genre_hits):
        g = user_prefs['favorite_genre']
        warnings.append(f"No songs found for genre '{g}' — genre score contributed 0 to all results.")
        suggestions.append(f"Try broadening favorite_genre (e.g. swap '{g}' for a more common genre).")

    if not any(mood_hits):
        m = user_prefs['favorite_mood']
        warnings.append(f"No songs matched mood '{m}' — mood score contributed 0 to all results.")
        suggestions.append("Consider changing favorite_mood to one present in the catalog.")

    top_scores = sorted(scores, reverse=True)[:5]
    if len(top_scores) >= 2 and (top_scores[0] - top_scores[-1]) < 0.10:
        warnings.append("Top recommendations are closely scored — results may be interchangeable.")
        suggestions.append("Add more songs or adjust weights to improve ranking differentiation.")

    if top_scores and top_scores[0] < 0.50:
        warnings.append(
            f"Best match scored only {top_scores[0]:.2f} — profile may be too niche for this catalog."
        )
        suggestions.append("Consider expanding the catalog or relaxing preference constraints.")

    likes_acoustic = user_prefs.get('likes_acoustic', False)
    if likes_acoustic and user_prefs.get('target_energy', 0) > 0.7:
        warnings.append("Acoustic preference conflicts with high target energy — these rarely co-occur.")
        suggestions.append("Lower target_energy or disable likes_acoustic to reduce scoring tension.")

    if not warnings:
        confidence = "HIGH"
    elif len(warnings) == 1:
        confidence = "MEDIUM"
    else:
        confidence = "LOW"

    return CritiqueReport(warnings=warnings, suggestions=suggestions, overall_confidence=confidence)


def recommend_songs(
    user_prefs: Dict,
    songs: List[Dict],
    k: int = 5,
) -> Tuple[List[Tuple[Dict, float, str, float, str]], CritiqueReport]:
    """
    Returns (recommendations, critique).

    recommendations: list of (song, score, explanation, reliability, tier) sorted by score desc.
    critique: CritiqueReport with warnings and overall confidence.
    """
    all_scored = []
    for song in songs:
        score, reasons, genre_match, mood_match = score_song(user_prefs, song)
        all_scored.append((song, score, reasons, genre_match, mood_match))
    all_scored.sort(key=lambda x: x[1], reverse=True)

    results = []
    for i, (song, score, reasons, gm, mm) in enumerate(all_scored[:k]):
        next_score = all_scored[i + 1][1] if i + 1 < len(all_scored) else 0.0
        margin = score - next_score
        rel, tier = _reliability(score, gm, mm, margin)
        results.append((song, score, ", ".join(reasons), rel, tier))

    critique = critique_recommendations(
        user_prefs,
        [(s, sc, gm, mm) for s, sc, _, gm, mm in all_scored],
    )
    return results, critique
