"""STARTER exercise database (~150 entries). Phase 1 owns the real one (target 100-150).
Format: id|primary|secondary(csv)|min_equipment(0/1/2)|movement|difficulty(1-3)|contraindications(csv)|mode
min_equipment: a user with equipment level N can do exercises with min_equipment <= N.
mode: reps | hold (seconds) | cardio (seconds)
primary may be 'cardio' or 'mobility' (not counted as muscle volume)."""

_RAW = """
push_up|chest|shoulders,triceps|0|push|1|wrist_pain|reps
incline_push_up|chest|shoulders,triceps|0|push|1|wrist_pain|reps
knee_push_up|chest|triceps|0|push|1|wrist_pain|reps
pike_push_up|shoulders|triceps,chest|0|push|2|wrist_pain,shoulder_pain|reps
diamond_push_up|triceps|chest|0|push|2|wrist_pain,shoulder_pain|reps
bench_dip|triceps|chest,shoulders|0|push|1|shoulder_pain,wrist_pain|reps
wall_angel|shoulders|back|0|pull|1||reps
bodyweight_squat|quads|glutes|0|squat|1||reps
jump_squat|quads|glutes,calves|0|squat|2|knee_pain|reps
reverse_lunge|quads|glutes,hamstrings|0|lunge|1|knee_pain|reps
walking_lunge|quads|glutes,hamstrings|0|lunge|2|knee_pain|reps
bulgarian_split_squat|quads|glutes|0|lunge|3|knee_pain|reps
wall_sit|quads|glutes|0|squat|1||hold
glute_bridge|glutes|hamstrings|0|hinge|1||reps
single_leg_glute_bridge|glutes|hamstrings,core|0|hinge|2||reps
good_morning_bodyweight|hamstrings|glutes,back|0|hinge|1|lower_back_pain|reps
towel_hamstring_curl|hamstrings|glutes|0|isolation|2||reps
superman|back|glutes|0|pull|1|lower_back_pain|reps
prone_y_raise|back|shoulders|0|pull|1||reps
plank|core|shoulders|0|core|1||hold
side_plank|core|shoulders|0|core|2|shoulder_pain|hold
dead_bug|core||0|core|1||reps
bird_dog|core|back,glutes|0|core|1|wrist_pain|reps
bicycle_crunch|core||0|core|1||reps
mountain_climber|core|shoulders,quads|0|core|2|wrist_pain|reps
calf_raise_bodyweight|calves||0|isolation|1||reps
jumping_jack|cardio||0|cardio|1||cardio
jogging|cardio||0|cardio|2|knee_pain|cardio
burpee|cardio|chest,quads|0|cardio|3|wrist_pain,knee_pain|reps
world_greatest_stretch|mobility||0|mobility|1||reps
cat_cow|mobility||0|mobility|1|wrist_pain|reps
thoracic_rotation|mobility||0|mobility|1||reps
hip_90_90|mobility||0|mobility|1||hold
dumbbell_floor_press|chest|triceps|1|push|1||reps
dumbbell_bench_press|chest|shoulders,triceps|1|push|2|shoulder_pain|reps
dumbbell_fly|chest|shoulders|1|isolation|2|shoulder_pain|reps
dumbbell_shoulder_press|shoulders|triceps|1|push|2|shoulder_pain|reps
dumbbell_lateral_raise|shoulders||1|isolation|1|shoulder_pain|reps
dumbbell_row|back|biceps|1|pull|1||reps
dumbbell_pullover|back|chest|1|isolation|2|shoulder_pain|reps
dumbbell_romanian_deadlift|hamstrings|glutes,back|1|hinge|2|lower_back_pain|reps
goblet_squat|quads|glutes,core|1|squat|1||reps
dumbbell_lunge|quads|glutes|1|lunge|2|knee_pain|reps
dumbbell_step_up|quads|glutes|1|lunge|2|knee_pain|reps
dumbbell_hip_thrust|glutes|hamstrings|1|hinge|2||reps
dumbbell_thruster|quads|shoulders,glutes|1|squat|3|knee_pain,shoulder_pain|reps
dumbbell_bicep_curl|biceps||1|isolation|1||reps
hammer_curl|biceps||1|isolation|1||reps
overhead_triceps_extension|triceps||1|isolation|1|shoulder_pain|reps
dumbbell_kickback|triceps||1|isolation|1||reps
dumbbell_calf_raise|calves||1|isolation|1||reps
band_pull_apart|back|shoulders|1|pull|1||reps
band_row|back|biceps|1|pull|1||reps
band_face_pull|shoulders|back|1|pull|1||reps
inverted_row|back|biceps|1|pull|2||reps
pull_up|back|biceps|1|pull|3|shoulder_pain|reps
chin_up|back|biceps|1|pull|3|shoulder_pain|reps
kettlebell_swing|glutes|hamstrings,core|1|hinge|2|lower_back_pain|reps
russian_twist|core||1|core|2|lower_back_pain|reps
hanging_knee_raise|core||1|core|2|shoulder_pain|reps
farmer_carry|core|back,shoulders|1|carry|1||hold
jump_rope|cardio||1|cardio|2|knee_pain|cardio
barbell_bench_press|chest|shoulders,triceps|2|push|2|shoulder_pain|reps
incline_dumbbell_press|chest|shoulders,triceps|2|push|2|shoulder_pain|reps
machine_chest_press|chest|triceps,shoulders|2|push|1||reps
cable_fly|chest||2|isolation|1|shoulder_pain|reps
barbell_overhead_press|shoulders|triceps|2|push|3|shoulder_pain,lower_back_pain|reps
machine_shoulder_press|shoulders|triceps|2|push|1|shoulder_pain|reps
cable_lateral_raise|shoulders||2|isolation|1||reps
reverse_pec_deck|shoulders|back|2|isolation|1||reps
face_pull_cable|shoulders|back|2|pull|1||reps
lat_pulldown|back|biceps|2|pull|1||reps
seated_cable_row|back|biceps|2|pull|1||reps
barbell_row|back|biceps,hamstrings|2|pull|3|lower_back_pain|reps
conventional_deadlift|hamstrings|glutes,back,core|2|hinge|3|lower_back_pain|reps
barbell_romanian_deadlift|hamstrings|glutes,back|2|hinge|2|lower_back_pain|reps
barbell_back_squat|quads|glutes,core|2|squat|3|knee_pain,lower_back_pain|reps
smith_machine_squat|quads|glutes|2|squat|2|knee_pain|reps
leg_press|quads|glutes|2|squat|1||reps
leg_extension|quads||2|isolation|1|knee_pain|reps
leg_curl|hamstrings||2|isolation|1||reps
barbell_hip_thrust|glutes|hamstrings|2|hinge|2||reps
cable_glute_kickback|glutes||2|isolation|1||reps
hip_abduction_machine|glutes||2|isolation|1||reps
standing_calf_raise_machine|calves||2|isolation|1||reps
seated_calf_raise|calves||2|isolation|1||reps
cable_triceps_pushdown|triceps||2|isolation|1||reps
skull_crusher|triceps||2|isolation|2|wrist_pain|reps
cable_curl|biceps||2|isolation|1||reps
preacher_curl|biceps||2|isolation|2||reps
cable_crunch|core||2|core|1||reps
hanging_leg_raise|core||2|core|3|shoulder_pain|reps
stationary_bike|cardio||2|cardio|1||cardio
treadmill_incline_walk|cardio||2|cardio|1||cardio
rowing_machine|cardio|back|2|cardio|2|lower_back_pain|cardio
elliptical|cardio||2|cardio|1||cardio
decline_push_up|chest|shoulders,triceps|0|push|2|wrist_pain|reps
close_grip_push_up|triceps|chest|0|push|2|wrist_pain,shoulder_pain|reps
shoulder_tap|shoulders|core|0|core|1|wrist_pain,shoulder_pain|reps
step_up_bodyweight|quads|glutes|0|lunge|1|knee_pain|reps
lateral_lunge|quads|glutes,hamstrings|0|lunge|2|knee_pain|reps
sumo_squat_bodyweight|quads|glutes|0|squat|1||reps
pistol_squat_to_box|quads|glutes|0|squat|3|knee_pain|reps
donkey_kick|glutes|hamstrings|0|isolation|1|wrist_pain|reps
fire_hydrant|glutes||0|isolation|1|wrist_pain|reps
clamshell|glutes||0|isolation|1||reps
frog_pump|glutes|hamstrings|0|hinge|1||reps
single_leg_deadlift_bodyweight|hamstrings|glutes,core|0|hinge|2||reps
reverse_snow_angel|back|shoulders|0|pull|1|lower_back_pain|reps
doorframe_row|back|biceps|0|pull|1||reps
towel_isometric_curl|biceps||0|isolation|1||hold
lying_leg_raise|core||0|core|2|lower_back_pain|reps
flutter_kick|core||0|core|1|lower_back_pain|reps
v_up|core||0|core|3|lower_back_pain|reps
hollow_hold|core||0|core|2|lower_back_pain|hold
bear_crawl|core|shoulders,quads|0|core|2|wrist_pain|reps
single_leg_calf_raise|calves||0|isolation|2||reps
stair_climb|cardio||0|cardio|1|knee_pain|cardio
shadow_boxing|cardio||0|cardio|1||cardio
dumbbell_front_raise|shoulders||1|isolation|1|shoulder_pain|reps
dumbbell_rear_delt_fly|shoulders|back|1|isolation|1||reps
dumbbell_arnold_press|shoulders|triceps|1|push|2|shoulder_pain|reps
dumbbell_shrug|back|shoulders|1|isolation|1||reps
dumbbell_concentration_curl|biceps||1|isolation|1||reps
band_curl|biceps||1|isolation|1||reps
band_triceps_pushdown|triceps||1|isolation|1||reps
band_chest_press|chest|triceps,shoulders|1|push|1||reps
band_squat|quads|glutes|1|squat|1||reps
band_glute_kickback|glutes||1|isolation|1||reps
band_lateral_walk|glutes||1|isolation|1||reps
band_good_morning|hamstrings|glutes,back|1|hinge|1|lower_back_pain|reps
dumbbell_sumo_squat|quads|glutes|1|squat|1||reps
dumbbell_split_squat|quads|glutes|1|lunge|2|knee_pain|reps
dumbbell_single_leg_rdl|hamstrings|glutes,core|1|hinge|2||reps
dumbbell_weighted_crunch|core||1|core|1||reps
dumbbell_woodchop|core|shoulders|1|core|1||reps
renegade_row|back|core,biceps|1|pull|3|wrist_pain,shoulder_pain|reps
dumbbell_seated_calf_raise|calves||1|isolation|1||reps
incline_barbell_bench_press|chest|shoulders,triceps|2|push|2|shoulder_pain|reps
assisted_dip_machine|triceps|chest,shoulders|2|push|1|shoulder_pain|reps
pec_deck|chest||2|isolation|1||reps
single_arm_cable_row|back|biceps|2|pull|1||reps
straight_arm_pulldown|back||2|isolation|1||reps
assisted_pull_up_machine|back|biceps|2|pull|2|shoulder_pain|reps
chest_supported_row_machine|back|biceps|2|pull|1||reps
hack_squat_machine|quads|glutes|2|squat|2|knee_pain|reps
sumo_deadlift|hamstrings|glutes,back,quads|2|hinge|3|lower_back_pain|reps
cable_pull_through|glutes|hamstrings|2|hinge|1||reps
smith_machine_hip_thrust|glutes|hamstrings|2|hinge|1||reps
seated_leg_curl|hamstrings||2|isolation|1||reps
cable_overhead_triceps_extension|triceps||2|isolation|1|shoulder_pain|reps
incline_dumbbell_curl|biceps||2|isolation|2||reps
cable_rope_hammer_curl|biceps||2|isolation|1||reps
leg_press_calf_raise|calves||2|isolation|1||reps
ab_wheel_rollout|core|shoulders|2|core|3|lower_back_pain,shoulder_pain|reps
pallof_press|core|shoulders|2|core|1||reps
cable_woodchop|core||2|core|1||reps
captains_chair_leg_raise|core||2|core|2|shoulder_pain|reps
stair_climber|cardio||2|cardio|1|knee_pain|cardio
"""

def _parse():
    out = []
    for line in _RAW.strip().splitlines():
        i, pri, sec, eq, mv, diff, contra, mode = line.split("|")
        out.append({
            "id": i, "name": i.replace("_", " ").title(), "primary": pri,
            "secondary": [s for s in sec.split(",") if s],
            "equipment": int(eq), "movement": mv, "difficulty": int(diff),
            "contraindications": [c for c in contra.split(",") if c], "mode": mode,
        })
    return out

_all = _parse()
assert len({e["id"] for e in _all}) == len(_all), "duplicate exercise id"
EXERCISES = {e["id"]: e for e in _all}
EXERCISE_IDS = sorted(EXERCISES)  # stable order -> index in the model's score head

if __name__ == "__main__":
    from collections import Counter
    print(len(EXERCISES), "exercises")
    print(Counter(e["equipment"] for e in EXERCISES.values()))
