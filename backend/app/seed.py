"""Idempotent database seeding: admin account + physiotherapy condition catalog.

Run: python -m app.seed   (from backend/)
Conditions are catalog entries only — they are NEVER auto-prescribed to
patients; a doctor must explicitly create a Prescription (contract rule).
"""

from __future__ import annotations

import asyncio
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import hash_password
from app.database.connection import session_scope
from app.models import ROLE_ADMIN, STATUS_ACTIVE, Condition, Exercise, User

# (name, sub_category, body_region, description, exercise, instructions,
#  precautions, contraindications, goals)
CATALOG: list[dict[str, Any]] = [
    {
        "name": "Cervical strain",
        "sub_category": "Neck pain",
        "body_region": "Cervical Spine",
        "description": "Muscle or ligament strain in the neck, often from posture or sudden movement.",
        "exercise": {
            "title": "Chin Tucks",
            "description": "Gently retract the head to align the cervical spine over the shoulders.",
            "target_muscles": ["Deep cervical flexors", "Upper trapezius"],
            "target_reps": 10,
            "target_sets": 3,
            "target_duration_seconds": 120,
            "posture_guidelines": [
                "Sit tall with shoulders relaxed and down",
                "Keep eyes level — do not tilt the head up or down",
                "Move only the head straight backwards, creating a 'double chin'",
            ],
            "common_mistakes": [
                "Nodding instead of retracting",
                "Lifting the chin",
                "Shrugging the shoulders",
            ],
            "correction_prompts": [
                "Keep your gaze level",
                "Draw the chin straight back",
                "Relax the shoulders",
            ],
        },
        "instructions": [
            "Sit or stand with your spine tall",
            "Draw your chin straight back without tilting",
            "Hold 5 seconds, then relax",
            "Repeat for the prescribed reps and sets",
        ],
        "precautions": [
            "Stop if you feel dizziness or shooting pain",
            "Move slowly and within a pain-free range",
        ],
        "contraindications": [
            "Acute whiplash injury before medical clearance",
            "Vertebral artery insufficiency",
        ],
        "goals": ["Restore neutral neck posture", "Reduce forward-head strain"],
    },
    {
        "name": "Lower back pain",
        "sub_category": "Non-specific low back pain",
        "body_region": "Lumbar Spine",
        "description": "Common mechanical low back pain without nerve involvement.",
        "exercise": {
            "title": "Pelvic Tilts",
            "description": "Flatten the lower back against the floor to mobilize and gently load the lumbar spine.",
            "target_muscles": ["Transversus abdominis", "Gluteus maximus"],
            "target_reps": 12,
            "target_sets": 3,
            "target_duration_seconds": 150,
            "posture_guidelines": [
                "Lie on your back with knees bent and feet flat",
                "Breathe out as you flatten the lower back into the floor",
                "Keep the movement small and controlled",
            ],
            "common_mistakes": [
                "Holding the breath",
                "Pushing with the legs instead of the abdominals",
                "Arching on the way back",
            ],
            "correction_prompts": [
                "Breathe out as you tilt",
                "Use your abdominal muscles",
                "Keep the movement gentle",
            ],
        },
        "instructions": [
            "Lie on your back, knees bent, feet hip-width apart",
            "Gently flatten your lower back into the floor",
            "Hold 5 seconds, then release",
            "Repeat for the prescribed reps and sets",
        ],
        "precautions": [
            "Avoid if movement increases leg pain or numbness",
            "Keep the range comfortable",
        ],
        "contraindications": [
            "Suspected fracture or spinal instability",
            "Acute disc herniation with progressive deficit",
        ],
        "goals": ["Reduce lumbar stiffness", "Reactivate core stabilization"],
    },
    {
        "name": "Patellofemoral pain syndrome",
        "sub_category": "Anterior knee pain",
        "body_region": "Knee",
        "description": "Pain around or behind the kneecap aggravated by stairs, squatting or prolonged sitting.",
        "exercise": {
            "title": "Straight Leg Raises",
            "description": "Strengthen the quadriceps without loading the patellofemoral joint.",
            "target_muscles": ["Quadriceps", "Hip flexors"],
            "target_reps": 10,
            "target_sets": 3,
            "target_duration_seconds": 180,
            "posture_guidelines": [
                "Lie flat with the target leg straight, the other knee bent",
                "Tighten the thigh before lifting",
                "Raise to about 30 degrees and lower slowly",
            ],
            "common_mistakes": [
                "Lifting too high",
                "Letting the knee bend during the lift",
                "Arching the lower back",
            ],
            "correction_prompts": [
                "Lock the knee before lifting",
                "Keep the lift low and slow",
                "Press the lower back gently down",
            ],
        },
        "instructions": [
            "Lie on your back with one leg bent, the other straight",
            "Tighten the thigh of the straight leg",
            "Lift to about 30 cm, hold 2 seconds",
            "Lower slowly and repeat",
        ],
        "precautions": [
            "Keep the exercise pain-free",
            "Avoid if swelling increases after the set",
        ],
        "contraindications": ["Acute knee effusion", "Post-op weight-bearing restriction"],
        "goals": ["Strengthen the quadriceps", "Reduce kneecap tracking pain"],
    },
    {
        "name": "Frozen shoulder",
        "sub_category": "Adhesive capsulitis",
        "body_region": "Shoulder",
        "description": "Gradual loss of shoulder range of motion with pain and stiffness.",
        "exercise": {
            "title": "Pendulum Exercises",
            "description": "Use gravity and body weight to gently mobilize a stiff shoulder.",
            "target_muscles": ["Rotator cuff", "Deltoid"],
            "target_reps": 10,
            "target_sets": 3,
            "target_duration_seconds": 180,
            "posture_guidelines": [
                "Stand beside a table, lean forward resting the good hand",
                "Let the affected arm hang freely",
                "Move the body, not the arm muscles, to create the swing",
            ],
            "common_mistakes": [
                "Shrugging the shoulder",
                "Forcing a larger circle",
                "Standing upright instead of leaning",
            ],
            "correction_prompts": [
                "Let the arm hang loose",
                "Move gently — small circles first",
                "Keep the shoulder relaxed",
            ],
        },
        "instructions": [
            "Lean forward, supporting yourself with the opposite hand",
            "Let the sore arm hang down",
            "Swing gently clockwise and counter-clockwise",
            "Repeat for the prescribed duration",
        ],
        "precautions": [
            "Stay within a comfortable range",
            "Stop if pain spikes sharply",
        ],
        "contraindications": ["Acute rotator cuff tear", "Recent shoulder dislocation"],
        "goals": ["Maintain joint mobility", "Reduce capsular stiffness"],
    },
    {
        "name": "Ankle sprain",
        "sub_category": "Lateral ligament sprain",
        "body_region": "Ankle & Foot",
        "description": "Overstretching of ankle ligaments, usually on the outer side.",
        "exercise": {
            "title": "Ankle Alphabet",
            "description": "Trace the alphabet with the foot to restore full ankle mobility.",
            "target_muscles": ["Peroneals", "Tibialis anterior", "Calf complex"],
            "target_reps": 3,
            "target_sets": 2,
            "target_duration_seconds": 180,
            "posture_guidelines": [
                "Sit with the foot off the floor",
                "Move only the ankle — keep the leg still",
                "Draw each letter through its full shape",
            ],
            "common_mistakes": [
                "Moving the whole leg",
                "Rushing through letters",
                "Working into sharp pain",
            ],
            "correction_prompts": [
                "Move from the ankle only",
                "Trace slowly and fully",
                "Keep it comfortable",
            ],
        },
        "instructions": [
            "Sit comfortably with the injured foot raised",
            "Slowly trace A-Z with your big toe",
            "Rest, then repeat if prescribed",
        ],
        "precautions": [
            "Avoid in the first 48 hours if swollen and bruised",
            "Stop if the ankle gives way",
        ],
        "contraindications": ["Suspected fracture", "Unable to bear weight after injury"],
        "goals": ["Restore ankle range of motion", "Prepare for weight-bearing activity"],
    },
    {
        "name": "Tennis elbow",
        "sub_category": "Lateral epicondylitis",
        "body_region": "Elbow & Forearm",
        "description": "Overuse irritation of the tendons on the outside of the elbow.",
        "exercise": {
            "title": "Wrist Extensor Stretch",
            "description": "Gently lengthen the forearm extensors that load the irritated tendon.",
            "target_muscles": ["Wrist extensors", "Common extensor tendon"],
            "target_reps": 5,
            "target_sets": 3,
            "target_duration_seconds": 120,
            "posture_guidelines": [
                "Extend the arm straight in front, palm down",
                "Use the other hand to gently lower the wrist",
                "Keep the elbow straight and shoulder relaxed",
            ],
            "common_mistakes": [
                "Bending the elbow during the stretch",
                "Pulling too hard",
                "Holding the breath",
            ],
            "correction_prompts": [
                "Keep the elbow straight",
                "Ease off — mild tension only",
                "Breathe steadily",
            ],
        },
        "instructions": [
            "Extend the sore arm forward, palm facing down",
            "Gently bend the wrist downwards with the other hand",
            "Hold for 20-30 seconds",
            "Repeat as prescribed",
        ],
        "precautions": [
            "Stretch should be mild, never sharp",
            "Avoid heavy gripping the same day",
        ],
        "contraindications": ["Acute tendon rupture", "Fracture around the elbow"],
        "goals": ["Reduce tendon irritation", "Restore forearm flexibility"],
    },
    {
        "name": "Sciatica",
        "sub_category": "Lumbar radicular pain",
        "body_region": "Lumbar Spine",
        "description": "Radiating pain from the lower back through the buttock and leg via the sciatic nerve.",
        "exercise": {
            "title": "Piriformis Stretch",
            "description": "Ease deep buttock tension that can irritate the sciatic nerve.",
            "target_muscles": ["Piriformis", "Gluteus maximus"],
            "target_reps": 8,
            "target_sets": 3,
            "target_duration_seconds": 180,
            "posture_guidelines": [
                "Lie on your back with both knees bent",
                "Cross the affected ankle over the opposite knee",
                "Draw the unbent leg toward the chest until a gentle buttock stretch",
            ],
            "common_mistakes": [
                "Pulling into sharp leg pain",
                "Lifting the head off the floor",
                "Twisting the spine",
            ],
            "correction_prompts": [
                "Keep the head relaxed",
                "Stretch only into mild tension",
                "Keep the hips square",
            ],
        },
        "instructions": [
            "Lie on your back, knees bent",
            "Cross the affected ankle over the opposite knee",
            "Gently draw the supporting leg toward you",
            "Hold 20-30 seconds and breathe",
        ],
        "precautions": [
            "Stop if tingling or numbness increases",
            "Keep movements slow",
        ],
        "contraindications": [
            "Progressive neurological deficit",
            "Cauda equina symptoms (seek urgent care)",
        ],
        "goals": ["Reduce buttock muscle tension", "Settle radiating symptoms"],
    },
    {
        "name": "Upper cross syndrome",
        "sub_category": "Postural syndrome",
        "body_region": "Shoulder",
        "description": "Forward head and rounded shoulders from prolonged desk or phone posture.",
        "exercise": {
            "title": "Wall Angels",
            "description": "Retract and strengthen the mid-back to correct forward-shoulder posture.",
            "target_muscles": ["Lower trapezius", "Rhomboids", "Deep cervical flexors"],
            "target_reps": 8,
            "target_sets": 3,
            "target_duration_seconds": 180,
            "posture_guidelines": [
                "Stand with back, head and tailbone touching the wall",
                "Keep the lower back close to the wall",
                "Slide the arms up while maintaining contact",
            ],
            "common_mistakes": [
                "Arching the lower back",
                "Lifting the arms away from the wall",
                "Shrugging the shoulders",
            ],
            "correction_prompts": [
                "Keep the ribs down",
                "Backs of hands stay near the wall",
                "Move smoothly",
            ],
        },
        "instructions": [
            "Stand with your back against a wall",
            "Place arms in a 'goal post' position against the wall",
            "Slide the arms upward, then back down",
            "Repeat for the prescribed reps",
        ],
        "precautions": [
            "Keep the range where you can stay in contact with the wall",
            "Stop if the neck aches",
        ],
        "contraindications": ["Recent shoulder surgery", "Acute rotator cuff inflammation"],
        "goals": ["Strengthen scapular retractors", "Restore upright posture"],
    },
    {
        "name": "Plantar fasciitis",
        "sub_category": "Heel pain",
        "body_region": "Ankle & Foot",
        "description": "Inflammation of the plantar fascia causing first-step heel pain.",
        "exercise": {
            "title": "Towel Curl Stretch",
            "description": "Stretch the plantar fascia and foot arch with a towel under the foot.",
            "target_muscles": ["Plantar fascia", "Foot intrinsic muscles"],
            "target_reps": 10,
            "target_sets": 3,
            "target_duration_seconds": 120,
            "posture_guidelines": [
                "Sit tall with the towel under the affected foot",
                "Keep the heel anchored on the floor",
                "Curl the toes to grip the towel",
            ],
            "common_mistakes": [
                "Letting the heel lift",
                "Sliding the whole leg",
                "Forcing through sharp heel pain",
            ],
            "correction_prompts": [
                "Keep the heel down",
                "Curl with the toes only",
                "Work within comfort",
            ],
        },
        "instructions": [
            "Sit with a towel laid flat under your foot",
            "Curl your toes to scrunch the towel toward you",
            "Release and repeat",
            "Complete the prescribed reps daily",
        ],
        "precautions": [
            "Avoid immediately after long standing flares",
            "Ice the heel if it aches afterwards",
        ],
        "contraindications": ["Foot ulceration", "Suspected stress fracture"],
        "goals": ["Reduce arch tension", "Improve foot intrinsic strength"],
    },
    {
        "name": "Hip pain",
        "sub_category": "Greater trochanteric / gluteal pain",
        "body_region": "Pelvis & Hip",
        "description": "Lateral hip pain often linked to weak gluteal stabilizers.",
        "exercise": {
            "title": "Side-Lying Leg Raises",
            "description": "Strengthen the hip abductors to stabilize the pelvis during walking.",
            "target_muscles": ["Gluteus medius", "Tensor fasciae latae"],
            "target_reps": 12,
            "target_sets": 3,
            "target_duration_seconds": 180,
            "posture_guidelines": [
                "Lie on your side with the body in a straight line",
                "Keep the hips stacked — do not roll backwards",
                "Lift the top leg to about 30-40 degrees",
            ],
            "common_mistakes": [
                "Rolling the pelvis back",
                "Kicking the leg forward",
                "Dropping the foot at the end",
            ],
            "correction_prompts": [
                "Keep the hips stacked",
                "Lift straight up",
                "Lower slowly",
            ],
        },
        "instructions": [
            "Lie on your side, legs stacked and straight",
            "Slowly lift the top leg to about 30 degrees",
            "Hold 2 seconds and lower",
            "Repeat as prescribed, then switch sides",
        ],
        "precautions": [
            "Keep the movement pain-free",
            "Stop if the lower back pinches",
        ],
        "contraindications": ["Acute hip bursitis flare", "Recent hip replacement precautions"],
        "goals": ["Strengthen hip abductors", "Improve single-leg stability"],
    },
]


async def seed_admin(db: AsyncSession) -> User:
    """Create (or repair) the seeded administrator account. Idempotent."""
    existing = await db.scalar(select(User).where(User.email == settings.SEED_ADMIN_EMAIL))
    if existing:
        return existing
    admin = User(
        email=settings.SEED_ADMIN_EMAIL,
        password_hash=hash_password(settings.SEED_ADMIN_PASSWORD),
        full_name="Platform Administrator",
        role=ROLE_ADMIN,
        is_verified=True,
        status=STATUS_ACTIVE,
    )
    db.add(admin)
    await db.flush()
    return admin


async def seed_conditions(db: AsyncSession) -> int:
    """Insert the 10-condition catalog (with default exercises). Returns count added."""
    added = 0
    for entry in CATALOG:
        cond = await db.scalar(select(Condition).where(Condition.name == entry["name"]))
        ex_spec = entry["exercise"]
        if cond is None:
            cond = Condition(
                name=entry["name"],
                sub_category=entry["sub_category"],
                body_region=entry["body_region"],
                description=entry["description"],
                exercise_instructions=entry["instructions"],
                safety_precautions=entry["precautions"],
                contraindications=entry["contraindications"],
                rehab_goals=entry["goals"],
            )
            db.add(cond)
            await db.flush()
            added += 1

        exercise = await db.scalar(
            select(Exercise).where(
                Exercise.title == ex_spec["title"],
                Exercise.condition_id == cond.id,
                Exercise.deleted_at.is_(None),
            )
        )
        if exercise is None:
            exercise = Exercise(
                title=ex_spec["title"],
                condition_id=cond.id,
                body_region=entry["body_region"],
                description=ex_spec["description"],
                target_muscles=ex_spec["target_muscles"],
                target_reps=ex_spec["target_reps"],
                target_sets=ex_spec["target_sets"],
                target_duration_seconds=ex_spec["target_duration_seconds"],
                difficulty="Beginner",
                posture_guidelines=ex_spec["posture_guidelines"],
                common_mistakes=ex_spec["common_mistakes"],
                correction_prompts=ex_spec["correction_prompts"],
            )
            db.add(exercise)
            await db.flush()

        if cond.recommended_exercise_id is None:
            cond.recommended_exercise_id = exercise.id
    return added


async def seed_all(db: AsyncSession) -> dict[str, Any]:
    admin = await seed_admin(db)
    conditions = await seed_conditions(db)
    return {"admin_email": admin.email, "conditions_added": conditions}


async def _amain() -> None:
    async with session_scope() as db:
        result = await seed_all(db)
    print(
        f"Seed complete: admin={result['admin_email']} "
        f"(password from settings), conditions_added={result['conditions_added']}"
    )


if __name__ == "__main__":
    asyncio.run(_amain())
