from src.recommender import (
    Song, UserProfile, Recommender,
    score_song, recommend_songs, critique_recommendations, CritiqueReport,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_small_recommender() -> Recommender:
    songs = [
        Song(id=1, title="Test Pop Track", artist="Test Artist",
             genre="pop", mood="happy", energy=0.8, tempo_bpm=120,
             valence=0.9, danceability=0.8, acousticness=0.2),
        Song(id=2, title="Chill Lofi Loop", artist="Test Artist",
             genre="lofi", mood="chill", energy=0.4, tempo_bpm=80,
             valence=0.6, danceability=0.5, acousticness=0.9),
    ]
    return Recommender(songs)


def make_song_dict(**overrides) -> dict:
    base = {
        "id": 1, "title": "T", "artist": "A", "genre": "pop", "mood": "happy",
        "energy": 0.8, "tempo_bpm": 120, "valence": 0.8,
        "danceability": 0.8, "acousticness": 0.2,
    }
    base.update(overrides)
    return base


def make_user(**overrides) -> dict:
    base = {
        "favorite_genre": "pop", "favorite_mood": "happy",
        "target_energy": 0.8, "likes_acoustic": False, "target_valence": 0.8,
    }
    base.update(overrides)
    return base


# ---------------------------------------------------------------------------
# Existing OOP tests (preserved + fixed for default-field addition)
# ---------------------------------------------------------------------------

def test_recommend_returns_songs_sorted_by_score():
    user = UserProfile(favorite_genre="pop", favorite_mood="happy", target_energy=0.8)
    rec = make_small_recommender()
    results = rec.recommend(user, k=2)
    assert len(results) == 2
    assert results[0].genre == "pop"
    assert results[0].mood == "happy"


def test_explain_recommendation_returns_non_empty_string():
    user = UserProfile(favorite_genre="pop", favorite_mood="happy", target_energy=0.8)
    rec = make_small_recommender()
    explanation = rec.explain_recommendation(user, rec.songs[0])
    assert isinstance(explanation, str)
    assert explanation.strip() != ""


# ---------------------------------------------------------------------------
# score_song — match flags
# ---------------------------------------------------------------------------

def test_score_song_both_match_flags_true():
    score, _, genre_match, mood_match = score_song(
        make_user(), make_song_dict()
    )
    assert genre_match is True
    assert mood_match is True
    assert score > 0.8


def test_score_song_no_match_flags_false():
    score, _, genre_match, mood_match = score_song(
        make_user(favorite_genre="jazz", favorite_mood="chill"),
        make_song_dict(genre="metal", mood="angry", energy=0.98, acousticness=0.04, valence=0.22),
    )
    assert genre_match is False
    assert mood_match is False


def test_score_song_partial_match_only_genre():
    _, _, genre_match, mood_match = score_song(
        make_user(favorite_mood="sad"),
        make_song_dict(genre="pop", mood="happy"),
    )
    assert genre_match is True
    assert mood_match is False


# ---------------------------------------------------------------------------
# recommend_songs — reliability fields
# ---------------------------------------------------------------------------

def test_recommend_songs_returns_five_tuple():
    songs = [make_song_dict(id=1), make_song_dict(id=2, genre="lofi", mood="chill", energy=0.4)]
    results, critique = recommend_songs(make_user(), songs, k=2)
    assert len(results) == 2
    song, score, explanation, reliability, tier = results[0]
    assert isinstance(reliability, float)
    assert tier in ("HIGH", "MEDIUM", "LOW")
    assert song["genre"] == "pop"


def test_recommend_songs_returns_critique():
    results, critique = recommend_songs(make_user(), [make_song_dict()], k=1)
    assert isinstance(critique, CritiqueReport)
    assert critique.overall_confidence in ("HIGH", "MEDIUM", "LOW")


def test_reliability_tier_high_for_strong_match():
    songs = [
        make_song_dict(id=1),
        make_song_dict(id=2, genre="rock", mood="angry", energy=0.2, acousticness=0.9, valence=0.2),
    ]
    results, _ = recommend_songs(make_user(), songs, k=1)
    _, _, _, reliability, tier = results[0]
    assert tier == "HIGH"
    assert reliability >= 0.65


def test_reliability_tier_low_for_no_binary_match():
    songs = [
        make_song_dict(id=1, genre="opera", mood="sad", energy=0.2, valence=0.2),
        make_song_dict(id=2, genre="opera", mood="sad", energy=0.21, valence=0.21),
    ]
    results, _ = recommend_songs(
        make_user(favorite_genre="jazz", favorite_mood="chill"),
        songs, k=1,
    )
    _, _, _, reliability, tier = results[0]
    assert tier == "LOW"
    assert reliability < 0.35


# ---------------------------------------------------------------------------
# critique_recommendations — individual checks
# ---------------------------------------------------------------------------

def test_critique_genre_gap_warning():
    report = critique_recommendations(
        make_user(favorite_genre="opera"),
        [(make_song_dict(genre="pop"), 0.45, False, True),
         (make_song_dict(genre="lofi"), 0.30, False, False)],
    )
    assert any("No songs found for genre" in w for w in report.warnings)


def test_critique_mood_gap_warning():
    report = critique_recommendations(
        make_user(favorite_mood="spiritual"),
        [(make_song_dict(mood="happy"), 0.55, True, False),
         (make_song_dict(mood="intense"), 0.50, True, False)],
    )
    assert any("No songs matched mood" in w for w in report.warnings)


def test_critique_low_score_ceiling_warning():
    report = critique_recommendations(
        make_user(),
        [(make_song_dict(), 0.40, False, False),
         (make_song_dict(), 0.38, False, False),
         (make_song_dict(), 0.36, False, False),
         (make_song_dict(), 0.34, False, False),
         (make_song_dict(), 0.32, False, False)],
    )
    assert any("Best match scored only" in w for w in report.warnings)


def test_critique_low_spread_warning():
    entries = [(make_song_dict(), 0.50 - i * 0.005, False, False) for i in range(5)]
    report = critique_recommendations(make_user(), entries)
    assert any("closely scored" in w for w in report.warnings)


def test_critique_acoustic_energy_tension_warning():
    report = critique_recommendations(
        make_user(likes_acoustic=True, target_energy=0.85),
        [(make_song_dict(), 0.75, True, True),
         (make_song_dict(), 0.40, False, False)],
    )
    assert any("Acoustic preference conflicts" in w for w in report.warnings)


def test_critique_high_confidence_no_warnings():
    entries = [
        (make_song_dict(), 0.92, True, True),
        (make_song_dict(), 0.85, True, True),
        (make_song_dict(), 0.40, False, False),
        (make_song_dict(), 0.38, False, False),
        (make_song_dict(), 0.35, False, False),
    ]
    report = critique_recommendations(make_user(), entries)
    assert report.overall_confidence == "HIGH"
    assert len(report.warnings) == 0


def test_critique_confidence_degrades_with_warnings():
    report_one_warn = critique_recommendations(
        make_user(favorite_genre="opera"),
        [(make_song_dict(), 0.75, False, True)],
    )
    report_two_warn = critique_recommendations(
        make_user(favorite_genre="opera", favorite_mood="spiritual"),
        [(make_song_dict(), 0.45, False, False)],
    )
    assert report_one_warn.overall_confidence == "MEDIUM"
    assert report_two_warn.overall_confidence == "LOW"
