# FeelIt — Music Recommender Simulation

## Project Summary

**FeelIt** is a CLI-based music recommendation system built to simulate how real-world recommenders turn user taste profiles into personalized song suggestions. It was originally designed to explore the mechanics of weighted attribute scoring — ranking songs against a user's preferred genre, mood, energy, acousticness, and valence. The goal was to build something transparent: every recommendation comes with a score breakdown and an explanation of why each song was chosen.

---

## What It Does and Why It Matters

FeelIt takes a user profile (a set of music preferences) and scores every song in its catalog against those preferences using a weighted formula. The top 5 matches are returned, ranked by score, along with per-song explanations, a reliability rating, and a system-level critique that flags potential issues like genre gaps or conflicting preferences.

**Why it matters:** Most recommendation systems are black boxes. FeelIt makes every decision visible — you can see exactly what score each song earned, why, and whether the system has confidence in its own results. This makes it a useful learning model for understanding how bias, weighting, and data gaps affect what gets recommended.

---

## Architecture Overview

The system has three layers:

```
User Profile  →  Scoring Engine  →  Ranked Output + Critique
```

1. **Data layer** — `data/songs.csv` holds 50 songs, each with 9 attributes: title, artist, genre, mood, energy, tempo_bpm, valence, danceability, acousticness.
2. **Recommender module** (`src/recommender.py`) — loads the catalog, scores each song against the user profile, computes reliability per result, and runs a critique pass over the full scored list.
3. **Runner** (`src/main.py`) — defines 5 test profiles and drives the output loop, printing ranked results with explanations to the terminal.

Here is the full recommendation flow:

```
flowchart TD

    A([User Profile
genre · mood · target_energy · likes_acoustic]) --> B

    B[Load songs from songs.csv] --> C{More songs
to evaluate?}

    C -- Yes --> D[Get next song]

    D --> E1[genre_score
1.0 if match else 0.0
× 0.35]
    D --> E2[mood_score
1.0 if match else 0.0
× 0.25]
    D --> E3[energy_score
1 - abs_user - song_
× 0.20]
    D --> E4[acoustic_score
acousticness if likes_acoustic
else 1 - acousticness
× 0.12]
    D --> E5[valence_score
1 - abs_derived - song_
× 0.08]

    E1 & E2 & E3 & E4 & E5 --> F[Sum weighted scores
→ final score 0.0–1.0]

    F --> G[(scored_songs
running list)]
    G --> C

    C -- No more songs --> H[Sort scored_songs
by score descending]
    H --> I[Take top K results]
    I --> J([Output
Top K Recommendations
with scores + explanations])
```

---

## Scoring Formula

```
score = (genre_score  × 0.35)
      + (mood_score   × 0.25)
      + (energy_score × 0.20)
      + (acoustic_score × 0.12)
      + (valence_score × 0.08)
```

| Attribute     | Formula |
|---------------|---------|
| genre_score   | `1.0` if song.genre == user.favorite_genre, else `0.0` |
| mood_score    | `1.0` if song.mood == user.favorite_mood, else `0.0` |
| energy_score  | `1.0 - abs(song.energy - user.target_energy)` |
| acoustic_score | `1.0` if preference and acousticness threshold align, else `0.0` |
| valence_score | `1.0 - abs(song.valence - user.target_valence)` |

**Potential Biases**
- Genre and mood are binary (0 or 1), so they dominate the score. A song that fits every other attribute perfectly but misses on genre will rank lower than a genre-match with poor energy and valence.
- Underrepresented genres and moods in the catalog will consistently produce low-confidence results regardless of the user's other preferences.

---

## Getting Started

### Setup

1. Clone the repository and navigate to the project folder.

2. Create a virtual environment (optional but recommended):

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Mac or Linux
   .venv\Scripts\activate         # Windows
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Run the app:

   ```bash
   python -m src.main
   ```

### Running Tests

```bash
pytest
```

You can add more tests in `tests/test_recommender.py`.

---

## Sample Interactions

Each run iterates over all 5 built-in user profiles. Here are 3 representative outputs.

---

### Example 1 — Default Profile (Pop / Happy)

**Input profile:**
```python
{
    "favorite_genre": "pop",
    "favorite_mood":  "happy",
    "target_energy":  0.66,
    "likes_acoustic": 0.6,
    "target_valence": 0.45,
    "target_tempo":   85,
}
```

**Output (truncated to top 2):**
```
==============================================================
              PROFILE: Default
              MUSIC RECOMMENDATIONS
==============================================================

  #1  Pop Confetti  —  Neon Echo
       POP | happy | 126 BPM
       Score:       0.8196  ################     81.96%
       Reliability: 0.90   [HIGH]
       Why this song:
         • Matches your favorite genre 'pop' (+0.35)
         • Matches your preferred mood 'happy' (+0.25)
         • Energy level 0.79 is close to your target 0.66 (+0.17)
         • Fits your non-acoustic preference (acousticness 0.12) (+0.12)
         • Positivity/valence 0.88 aligns with your target 0.45 (+0.03)
  --------------------------------------------------------------

  #2  Sunrise City  —  Neon Echo
       POP | happy | 118 BPM
       Score:       0.8168  ################     81.68%
       Reliability: 0.88   [HIGH]
       Why this song:
         • Matches your favorite genre 'pop' (+0.35)
         • Matches your preferred mood 'happy' (+0.25)
         • Energy level 0.82 is close to your target 0.66 (+0.17)
         • Fits your non-acoustic preference (acousticness 0.18) (+0.12)
         • Positivity/valence 0.84 aligns with your target 0.45 (+0.03)
  --------------------------------------------------------------

  --- System Critique  (HIGH confidence) ---
  No issues detected. Recommendations look solid.
```

---

### Example 2 — Contradictory Profile (Blues / Sad + High Energy)

**Input profile:**
```python
{
    "favorite_genre": "blues",
    "favorite_mood":  "sad",
    "target_energy":  0.90,
    "likes_acoustic": 0.0,
    "target_valence": 0.25,
    "target_tempo":   100,
}
```

**Output (truncated to top 2):**
```
==============================================================
     PROFILE: Contradictory (High Energy + Sad Mood)
              MUSIC RECOMMENDATIONS
==============================================================

  #1  Mississippi Tears  —  Blind River Blues
       BLUES | sad | 72 BPM
       Score:       0.6930  ##############       69.3%
       Reliability: 0.72   [HIGH]
       Why this song:
         • Matches your favorite genre 'blues' (+0.35)
         • Matches your preferred mood 'sad' (+0.25)
         • Energy level 0.44 is somewhat near your target 0.90 (+0.09)
         • Fits your non-acoustic preference (acousticness 0.85) (+0.00)
         • Positivity/valence 0.30 aligns with your target 0.25 (+0.06)
  --------------------------------------------------------------

  #2  Midnight Rain  —  Blind River Blues
       BLUES | melancholic | 68 BPM
       Score:       0.4102  ########             41.02%
       Reliability: 0.40   [MED]
       Why this song:
         • Matches your favorite genre 'blues' (+0.35)
         • Energy level 0.40 is somewhat near your target 0.90 (+0.10)
         • Fits your non-acoustic preference (acousticness 0.88) (+0.00)
         • Positivity/valence 0.28 aligns with your target 0.25 (+0.08)
  --------------------------------------------------------------

  --- System Critique  (MEDIUM confidence) ---
  !  Top recommendations are closely scored — results may be interchangeable.
  >  Add more songs or adjust weights to improve ranking differentiation.
```

> The only blues/sad song in the catalog ranked #1, but its low energy dragged the score down. The system correctly flagged a narrow catalog gap.

---

### Example 3 — Nonexisting Genre Profile (Opera / Romantic)

**Input profile:**
```python
{
    "favorite_genre": "opera",
    "favorite_mood":  "romantic",
    "target_energy":  0.50,
    "likes_acoustic": 0.8,
    "target_valence": 0.75,
    "target_tempo":   90,
}
```

**Output (truncated to top 2):**
```
==============================================================
           PROFILE: Nonexisting Genre
              MUSIC RECOMMENDATIONS
==============================================================

  #1  Velvet Nights  —  Simone Raye
       R&B | romantic | 88 BPM
       Score:       0.4970  ##########           49.7%
       Reliability: 0.36   [MED]
       Why this song:
         • Matches your preferred mood 'romantic' (+0.25)
         • Energy level 0.55 is close to your target 0.50 (+0.19)
         • Fits your acoustic preference (acousticness 0.45) (+0.00)
         • Positivity/valence 0.78 aligns with your target 0.75 (+0.07)
  --------------------------------------------------------------

  #2  Jazz Twilight  —  Slow Stereo
       JAZZ | romantic | 92 BPM
       Score:       0.4870  #########            48.7%
       Reliability: 0.34   [MED]
       Why this song:
         • Matches your preferred mood 'romantic' (+0.25)
         • Energy level 0.41 is somewhat near your target 0.50 (+0.18)
         • Fits your acoustic preference (acousticness 0.86) (+0.12)
         • Positivity/valence 0.74 aligns with your target 0.75 (+0.08)
  --------------------------------------------------------------

  --- System Critique  (LOW confidence) ---
  !  No songs found for genre 'opera' — genre score contributed 0 to all results.
  >  Try broadening favorite_genre (e.g. swap 'opera' for a more common genre).
  !  Best match scored only 0.50 — profile may be too niche for this catalog.
  >  Consider expanding the catalog or relaxing preference constraints.
```

> No genre score was awarded to any song. The system surfaced mood and energy matches as a fallback, and the critique correctly diagnosed the catalog gap with LOW confidence.

---

## Design Decisions

**Why weighted attribute scoring?**
A weighted sum is simple to audit and easy to tune. Each song gets a score between 0.0 and 1.0, and you can trace exactly which attributes contributed to it. The trade-off is rigidity: genre and mood are binary (full weight or zero), so a near-miss on genre can bury an otherwise perfect match.

**Why separate reliability from score?**
Score tells you how well a song fits the profile. Reliability tells you how much to trust that score — it accounts for whether the top matches are genre/mood hits and how wide the gap is to the next result. A high-scoring song in a thin catalog can still have LOW reliability if every other song scored nearly the same.

**Why a system critique layer?**
The critique catches failure modes the score alone cannot surface: a genre that doesn't exist in the catalog, preferences that logically conflict (acoustic + very high energy), or a catalog so narrow that all top results are interchangeable. This was added after testing profiles that produced technically valid but meaningless rankings.

**Trade-offs made:**
- Genre weight at 35% means genre-missing profiles always score below 0.65, even if every other attribute is a perfect fit. This was kept intentional to mirror how real recommenders heavily weight primary category.
- `likes_acoustic` is treated as a boolean threshold (> 0.5 acousticness), not a gradient. This is simple but loses nuance — a float value of `0.1` scores identically to `0.9`.
- No artist or release date signals. This keeps the system interpretable but limits real-world applicability.

---

## Testing Summary

**What worked:**
- The Default profile (pop/happy) consistently produced HIGH-confidence results with expected songs ranking at the top.
- The critique system correctly identified every catalog gap and profile conflict across all 5 test profiles.
- Reliability scores tracked intuitively: genre+mood double matches always produced HIGH tier, while catalog misses landed in MED or LOW.

**What didn't:**
- The Acoustic Float Bug Probe profile (`likes_acoustic: 0.1`) exposed that the acoustic scoring logic treats any truthy value identically. A user who "slightly prefers acoustic" scores the same as one who strongly prefers it — the float input is misleading.
- The Contradictory profile (blues/sad + high energy) had only one exact catalog match. The remaining top-5 results were filler with LOW mood/genre overlap, making the ranking feel arbitrary below rank #1.
- Removing mood from the scoring formula (tested manually) caused a significant reshuffling — rare-mood preferences lost their only differentiating signal, and genre alone dominated rankings entirely.

**What was learned:**
- Binary scoring for categorical attributes (genre, mood) creates sharp cliffs. A small catalog amplifies this: one missing genre means an entire preference dimension contributes nothing.
- The critique layer adds real value. Without it, a user would see a plausible-looking ranked list with no indication that the top result only scored 0.42.

---

## Reflection

Building FeelIt made the mechanics of recommendation systems concrete in a way that reading about them does not. Turning preferences into numbers requires explicit choices — how much does genre matter relative to energy? Is acoustic preference boolean or continuous? Each choice encodes an assumption about users, and those assumptions determine who the system works well for and who it fails. The bias toward genre weight, for instance, mirrors a deliberate design decision that just happens to penalize users with underrepresented tastes.

The broader realization was that AI systems that appear "smart" are often just reflecting the structure of their training data back at users. FeelIt is transparent enough to make that visible by its confidence level and when it's guessing. Most deployed systems are not this transparent, which means their biases are harder to detect and correct. Building a small, interpretable system first is a useful step toward understanding what real recommenders are actually doing at scale.
