"""Shared constants for the synthetic-data pipeline.
Keep these in sync with the backend (same enums, same ranges)."""

GOALS = ["lose_fat", "build_muscle", "build_strength",
         "improve_endurance", "general_fitness", "improve_mobility", "gain_weight"]
MUSCLES = ["chest", "back", "shoulders", "biceps", "triceps",
           "quads", "hamstrings", "glutes", "calves", "core"]
LIMITATIONS = ["knee_pain", "lower_back_pain", "shoulder_pain", "wrist_pain"]

# gender: 1 = male (+5 in BMR), 0 = female (-161 in BMR)  <- confirm with backend
EXPERIENCE = {0: "beginner", 1: "intermediate", 2: "advanced"}
EQUIPMENT = {0: "no_equipment", 1: "home_equipment", 2: "commercial_gym"}
ACTIVITY_MULTIPLIER = {0: 1.2, 1: 1.375, 2: 1.55, 3: 1.725, 4: 1.9}

# Clean, non-overlapping age bins. Index in this list = age_group id.
AGE_BINS = [(0, 17), (18, 24), (25, 32), (33, 40), (41, 50), (51, 60), (61, 200)]

# ---- Allowed ranges for plans (these are the validator's rules) ----
DAYS_RANGE = (2, 6)
SETS_RANGE = (1, 6)            # sets per exercise
REPS_RANGE = (3, 30)
REST_RANGE_REPS = (30, 240)    # seconds, rep-based exercises
REST_RANGE_OTHER = (0, 240)    # seconds, holds/cardio
EX_PER_SESSION = (3, 10)
HOLD_SECONDS = (15, 120)
CARDIO_SECONDS = (60, 1800)
MAX_DIFFICULTY = {0: 2, 1: 3, 2: 3}               # by experience
MAX_DIFFICULTY_AGE60 = 2
MAX_WEEKLY_SETS_PER_MUSCLE = {0: 14, 1: 20, 2: 26}  # fractional counting (secondary = 0.5)
MAX_WEEKLY_SETS_TOTAL = {0: 60, 1: 90, 2: 120}
SESSION_TIME_TOLERANCE = 1.10
WARMUP_MIN = 5
MAJOR_MUSCLES = ["chest", "back", "shoulders", "quads", "hamstrings", "glutes"]
COMPOUND_MOVEMENTS = {"push", "pull", "squat", "hinge", "lunge"}
