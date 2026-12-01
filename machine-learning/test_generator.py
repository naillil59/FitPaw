import unittest

from generator import ALLOWED_EQUIPMENT, generate_workout

BASE = {
    "goal": "build_muscle",
    "experience": "intermediate",
    "days_per_week": 3,
    "session_minutes": 60,
    "equipment": "full_gym",
    "week_start": "2026-12-07",
}


class WorkoutGeneratorTests(unittest.TestCase):
    def test_exactly_seven_days_three_workouts_four_rest_days(self):
        p = generate_workout(BASE)
        self.assertEqual(p["plan_length_days"], 7)
        self.assertEqual(len(p["days"]), 7)
        self.assertEqual([d["day"] for d in p["days"]],
                         ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"])
        self.assertEqual([d["day"] for d in p["days"] if d["type"] == "workout"],
                         ["Monday", "Wednesday", "Friday"])
        self.assertEqual(sum(d["type"] == "rest" for d in p["days"]), 4)
        self.assertEqual(p["generator"], "rule_based_v1")

    def test_exercises_are_bounded_by_time_and_equipment(self):
        for equipment in ("bodyweight", "dumbbells", "full_gym"):
            for goal in ("build_muscle", "build_strength", "lose_fat", "body_recomposition",
                         "general_fitness", "improve_endurance"):
                for days in (1, 2, 3, 4, 5, 6):
                    with self.subTest(equipment=equipment, goal=goal, days=days):
                        p = generate_workout({**BASE, "equipment": equipment, "goal": goal,
                                              "days_per_week": days})
                        workouts = [d for d in p["days"] if d["type"] == "workout"]
                        self.assertEqual(len(workouts), days)
                        for day in p["days"]:
                            if day["type"] == "rest":
                                self.assertEqual(day["exercises"], [])
                            else:
                                self.assertLessEqual(day["estimated_minutes"], 60)
                                self.assertGreater(len(day["exercises"]), 0)
                                self.assertEqual(len([e["exercise_id"] for e in day["exercises"]]),
                                                 len({e["exercise_id"] for e in day["exercises"]}))
                                self.assertTrue(all(set(e["equipment"]) <= ALLOWED_EQUIPMENT[equipment]
                                                    for e in day["exercises"]))

    def test_time_constraints(self):
        for minutes in (20, 25, 30, 45, 60, 90, 120):
            for goal in ("build_muscle", "build_strength"):
                p = generate_workout({**BASE, "session_minutes": minutes, "goal": goal})
                for session in p["days"]:
                    self.assertLessEqual(session["estimated_minutes"], minutes)
                    if session["type"] == "workout":
                        self.assertGreaterEqual(len(session["exercises"]), 2)

    def test_available_days_override(self):
        p = generate_workout({**BASE, "available_days": ["Tuesday", "Thursday", "Sunday"]})
        self.assertEqual([d["day"] for d in p["days"] if d["type"] == "workout"],
                         ["Tuesday", "Thursday", "Sunday"])

    def test_no_equipment_exercise_compatibility(self):
        p = generate_workout({**BASE, "equipment": "no_equipment"})
        self.assertTrue(all(e["equipment"] == ["bodyweight"] for day in p["days"]
                            for e in day["exercises"]))

    def test_exclusions(self):
        p = generate_workout({**BASE, "excluded_exercises": ["barbell_back_squat", "Barbell Bench Press"]})
        names = {e["name"] for d in p["days"] for e in d["exercises"]}
        self.assertNotIn("Barbell Back Squat", names)
        self.assertNotIn("Barbell Bench Press", names)

    def test_input_validation(self):
        invalid = [
            {**BASE, "days_per_week": 7},
            {**BASE, "session_minutes": 10},
            {**BASE, "goal": "unknown"},
            {**BASE, "equipment": "peloton"},
            {**BASE, "week_start": "2026-12-08"},
            {**BASE, "available_days": ["Monday", "Monday", "Wednesday"]},
            {**BASE, "available_days": ["Monday", "Wednesday"]},
        ]
        for data in invalid:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    generate_workout(data)

    def test_runs_with_optional_preferences(self):
        for pref in ("hiit", "running", "cardio", "yoga", "mixed", "strength_training"):
            with self.subTest(pref=pref):
                p = generate_workout({**BASE, "workout_preference": pref})
                self.assertEqual(len(p["days"]), 7)


if __name__ == "__main__":
    unittest.main(verbosity=2)
