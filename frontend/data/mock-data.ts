import {
  PhysiotherapyCondition,
  Exercise,
  DoctorProfile,
  PatientProfile,
  Prescription,
  SessionReport,
  Appointment,
  DoctorAnalytics,
  PatientAnalytics,
} from "@/types";

export const MOCK_CONDITIONS: PhysiotherapyCondition[] = [
  {
    id: "cond-1",
    name: "Neck Pain",
    subCategory: "Cervical Strain & Sprain",
    description: "Muscular fatigue, joint stiffness, and postural strain in the cervical spine region commonly caused by prolonged forward-head posture.",
    bodyRegion: "Cervical Spine",
    defaultExerciseId: "ex-1",
    defaultExerciseName: "Chin Tucks",
    exerciseInstructions: [
      "Sit upright in a chair with shoulders relaxed and eyes looking straight ahead.",
      "Gently glide your chin horizontally backward as if making a double chin, keeping head level.",
      "Hold the retracted position for 5 seconds, feeling a gentle stretch at the base of the skull.",
      "Slowly return to starting position. Do not tilt head up or down."
    ],
    safetyPrecautions: [
      "Avoid sharp sudden backward snapping movements.",
      "Stop immediately if you experience dizziness, lightheadedness, or numbness radiating down the arms.",
      "Maintain relaxed shoulder blades throughout each repetition."
    ],
    contraindications: ["Acute cervical instability", "Severe uninvestigated radiculopathy"],
    rehabGoals: ["Restore neutral cervical alignment", "Strengthen deep neck flexors", "Relieve suboccipital tension"]
  },
  {
    id: "cond-2",
    name: "Lower Back Pain",
    subCategory: "Lumbar Strain & Mechanical Discomfort",
    description: "Generalized ache or acute discomfort across the lumbar spine and paraspinal muscles, often exacerbated by prolonged sitting.",
    bodyRegion: "Lumbar Spine",
    defaultExerciseId: "ex-2",
    defaultExerciseName: "Pelvic Tilts",
    exerciseInstructions: [
      "Lie flat on your back on an exercise mat with knees bent and feet flat on the floor.",
      "Tighten abdominal muscles and gently flatten your lower back against the mat by rotating pelvis backward.",
      "Hold the flattened posture for 5 seconds while continuing to breathe evenly.",
      "Release slowly back to neutral spine position."
    ],
    safetyPrecautions: [
      "Do not push into sharp pinching back pain.",
      "Ensure breathing remains continuous without Valsalva breath holding.",
      "Keep feet grounded firmly without lifting hips off the mat."
    ],
    contraindications: ["Acute vertebral compression fracture", "Cauda equina symptoms"],
    rehabGoals: ["Activate transverse abdominis", "Promote lumbar segmental mobility", "Reduce excessive lumbar lordosis"]
  },
  {
    id: "cond-3",
    name: "Knee Pain",
    subCategory: "Patellofemoral Pain Syndrome",
    description: "Anterior knee pain around or behind the patella, worsened during squatting, stairs, or extended knee flexion.",
    bodyRegion: "Knee",
    defaultExerciseId: "ex-3",
    defaultExerciseName: "Straight Leg Raises",
    exerciseInstructions: [
      "Lie on your back with one leg bent at 90 degrees and the exercising leg straight.",
      "Contract the quadriceps of the straight leg and flex your ankle upward (dorsiflexion).",
      "Lift the straight leg approximately 12 inches off the ground, keeping knee completely locked.",
      "Hold for 3 seconds at peak height, then lower with controlled cadence."
    ],
    safetyPrecautions: [
      "Do not arch lower back off the surface during the leg raise.",
      "Ensure the knee remains locked straight throughout the movement arc.",
      "Perform with smooth cadence; avoid swinging or momentum."
    ],
    contraindications: ["Acute patellar dislocation", "Unhealed extensor tendon rupture"],
    rehabGoals: ["Strengthen vastus medialis oblique (VMO)", "Improve patellar tracking", "Reduce anterior knee load"]
  },
  {
    id: "cond-4",
    name: "Frozen Shoulder",
    subCategory: "Adhesive Capsulitis",
    description: "Progressive restriction of passive and active glenohumeral range of motion accompanied by stiffness and deep joint discomfort.",
    bodyRegion: "Shoulder",
    defaultExerciseId: "ex-4",
    defaultExerciseName: "Pendulum Exercise",
    exerciseInstructions: [
      "Lean forward resting non-affected hand on a sturdy table for trunk support.",
      "Let the affected arm hang straight down perpendicular to the floor like a relaxed pendulum.",
      "Use subtle torso rocking motion to initiate gentle circular swinging of the arm.",
      "Perform gentle clockwise circles, counter-clockwise circles, and front-to-back oscillations."
    ],
    safetyPrecautions: [
      "The arm muscles must remain completely passive; the body torso generates motion.",
      "Do not force motion beyond initial pain threshold.",
      "Maintain a wide supportive base of support with legs."
    ],
    contraindications: ["Acute unstable shoulder dislocation", "Recent rotator cuff surgical repair (without clearance)"],
    rehabGoals: ["Maintain glenohumeral distraction", "Prevent adhesive contractures", "Encourage joint synovial fluid circulation"]
  },
  {
    id: "cond-5",
    name: "Ankle Sprain",
    subCategory: "Inversion Ligamentous Sprain",
    description: "Stretch or partial tearing of lateral ankle ligaments (ATFL/CFL) following sudden inward rolling of the foot.",
    bodyRegion: "Ankle & Foot",
    defaultExerciseId: "ex-5",
    defaultExerciseName: "Ankle Alphabet",
    exerciseInstructions: [
      "Sit on a chair with the affected leg elevated slightly off the floor.",
      "Using your big toe as an imaginary pencil, trace the letters of the alphabet from A to Z in the air.",
      "Move only from the ankle joint, keeping knee and thigh steady.",
      "Complete through the alphabet once with deliberate, controlled articulation."
    ],
    safetyPrecautions: [
      "Keep motions within a pain-free envelope.",
      "Avoid aggressive weight-bearing if active edema is present.",
      "Rest if sharp ligament strain occurs."
    ],
    contraindications: ["Undiagnosed acute ankle fracture", "Complete grade-III ligament rupture in acute cast phase"],
    rehabGoals: ["Restore multidirectional talocrural mobility", "Re-educate proprioceptors", "Reduce chronic ankle instability"]
  },
  {
    id: "cond-6",
    name: "Tennis Elbow",
    subCategory: "Lateral Epicondylitis",
    description: "Tendinopathy of the common extensor tendon origin at the lateral epicondyle of the humerus, caused by repetitive wrist extension.",
    bodyRegion: "Elbow & Forearm",
    defaultExerciseId: "ex-6",
    defaultExerciseName: "Wrist Extensor Stretch",
    exerciseInstructions: [
      "Extend your affected arm straight out in front of you with elbow locked and palm facing downward.",
      "With your opposite hand, grasp the fingers of the affected hand and pull gently downward toward your body.",
      "Feel a prolonged stretch across the top of the forearm and outer elbow.",
      "Hold for 20 to 30 seconds; release slowly."
    ],
    safetyPrecautions: [
      "Apply steady, smooth tension rather than ballistic bouncing.",
      "Do not over-stretch to the point of joint tingling.",
      "Keep shoulders relaxed away from ears."
    ],
    contraindications: ["Acute elbow avulsion", "Radial nerve entrapment during flare-up"],
    rehabGoals: ["Elongate extensor carpi radialis brevis", "Reduce tendon origin tension", "Promote collagen remodeling"]
  },
  {
    id: "cond-7",
    name: "Sciatica",
    subCategory: "Sciatic Nerve Irritation & Piriformis Syndrome",
    description: "Referred aching, tingling, or discomfort radiating along the pathway of the sciatic nerve into the gluteal and posterior thigh region.",
    bodyRegion: "Pelvis & Hip",
    defaultExerciseId: "ex-7",
    defaultExerciseName: "Piriformis Stretch",
    exerciseInstructions: [
      "Lie on your back on a mat with both knees bent and feet flat.",
      "Cross the ankle of the affected leg over the opposite knee in a figure-4 position.",
      "Grasp behind the thigh of the uncrossed leg with both hands and gently draw it toward your chest.",
      "Hold the deep gluteal stretch for 25 seconds while breathing deeply."
    ],
    safetyPrecautions: [
      "Avoid if radiating pain travels further down below the knee (peripheralization).",
      "Do not strain neck or shoulders to reach the thigh; use a towel if needed.",
      "Perform on both sides for pelvic symmetry."
    ],
    contraindications: ["Progressive neurological deficit", "Severe lumbar disc extrusion with bowel/bladder changes"],
    rehabGoals: ["Decompress sciatic nerve pathway", "Release piriformis hypertonicity", "Enhance hip external rotator flexibility"]
  },
  {
    id: "cond-8",
    name: "Posture Correction",
    subCategory: "Upper Cross Syndrome",
    description: "Postural imbalance characterized by forward head carriage, rounded shoulders, weak deep cervical flexors/rhomboids, and tight pectorals.",
    bodyRegion: "Cervical Spine",
    defaultExerciseId: "ex-8",
    defaultExerciseName: "Wall Angels",
    exerciseInstructions: [
      "Stand with your back, head, and sacrum flat against a smooth wall, feet about 6 inches away.",
      "Place arms against the wall in a 90-degree 'goal post' shape, with elbows and backs of wrists touching the wall.",
      "Slowly slide arms upward overhead while striving to keep elbows, wrists, and back in contact with the wall.",
      "Return slowly down to 90 degrees."
    ],
    safetyPrecautions: [
      "Do not arch lumbar spine away from the wall to force arm contact.",
      "Only reach as high as can be maintained without shrugging shoulders.",
      "Maintain neutral chin position throughout."
    ],
    contraindications: ["Acute shoulder impingement in severe flare", "Severe thoracic kyphosis causing spinal pain"],
    rehabGoals: ["Strengthen lower trapezius and serratus anterior", "Stretch pectoral fascia", "Re-establish scapulothoracic alignment"]
  },
  {
    id: "cond-9",
    name: "Heel Pain",
    subCategory: "Plantar Fasciitis",
    description: "Inflammation and micro-tears of the thick plantar fascia band supporting the foot arch, characteristically painful upon first morning steps.",
    bodyRegion: "Ankle & Foot",
    defaultExerciseId: "ex-9",
    defaultExerciseName: "Towel Stretch",
    exerciseInstructions: [
      "Sit on the floor or bed with your affected leg extended straight in front of you.",
      "Loop a folded towel or strap around the ball of your foot, holding ends in each hand.",
      "Gently pull the towel toward your torso, pulling toes and forefoot toward your shin.",
      "Hold for 30 seconds, feeling the deep stretch in the plantar arch and calf muscle."
    ],
    safetyPrecautions: [
      "Keep the knee gently extended without aggressive hyperextension.",
      "Avoid pulling only on the toes; distribute pressure across the metatarsal heads.",
      "Perform with gentle, sustained pressure."
    ],
    contraindications: ["Achilles tendon rupture", "Acute calcaneal stress fracture"],
    rehabGoals: ["Reduce morning plantar tension", "Increase gastrocnemius/soleus flexibility", "Alleviate calcaneal insertion strain"]
  },
  {
    id: "cond-10",
    name: "Hip Pain",
    subCategory: "Greater Trochanteric & Abductor Weakness",
    description: "Lateral hip discomfort, gluteal tendinopathy, or pelvic instability during walking, stair climbing, or lying on the affected side.",
    bodyRegion: "Pelvis & Hip",
    defaultExerciseId: "ex-10",
    defaultExerciseName: "Side Leg Raises",
    exerciseInstructions: [
      "Lie on your unaffected side on an exercise mat, aligning shoulders, hips, and ankles in a straight line.",
      "Engage your core to prevent pelvis from rolling backward or forward.",
      "Slowly lift the top leg toward the ceiling (approx. 45 degrees), leading slightly with the heel.",
      "Pause for 2 seconds at the top, then lower with controlled speed."
    ],
    safetyPrecautions: [
      "Do not let the pelvis rotate backward during the lift.",
      "Keep toes pointed straight ahead or slightly turned downward.",
      "Avoid lifting too high, which transfers work to the lower back."
    ],
    contraindications: ["Acute unmanaged hip labral tear", "Severe hip osteoarthritis during active flare"],
    rehabGoals: ["Strengthen gluteus medius and minimus", "Improve pelvic level during single-leg stance", "Reduce Trendelenburg gait"]
  }
];

export const MOCK_EXERCISES: Exercise[] = [
  {
    id: "ex-1",
    title: "Chin Tucks",
    conditionId: "cond-1",
    conditionName: "Neck Pain – Cervical Strain",
    bodyRegion: "Cervical Spine",
    description: "Targeted deep cervical flexor strengthening and suboccipital decompression exercise to reverse forward-head posture.",
    targetMuscles: ["Longus colli", "Longus capitis", "Suboccipital extensors (stretch)"],
    targetReps: 10,
    targetSets: 3,
    targetDurationSeconds: 120,
    difficulty: "Beginner",
    postureGuidelines: [
      "Keep eye level parallel to floor",
      "Avoid tilting head backwards or forwards",
      "Keep shoulders anchored down away from ears"
    ],
    commonMistakes: [
      "Bending neck downwards into chest rather than sliding backwards",
      "Elevating shoulders toward ears",
      "Holding breath during hold phase"
    ],
    correctionPrompts: [
      "Draw chin directly back horizontally",
      "Lengthen through the back of your crown",
      "Breathe smoothly throughout hold"
    ],
    assignedDoctorName: "Dr. Sarah Jenkins, PT, DPT"
  },
  {
    id: "ex-2",
    title: "Pelvic Tilts",
    conditionId: "cond-2",
    conditionName: "Lower Back Pain",
    bodyRegion: "Lumbar Spine",
    description: "Gentle core activation and lumbar-pelvic stabilization movement designed to mobilize lumbar facets and relieve disc compression.",
    targetMuscles: ["Transverse abdominis", "Internal obliques", "Multifidus", "Gluteus maximus"],
    targetReps: 12,
    targetSets: 3,
    targetDurationSeconds: 180,
    difficulty: "Beginner",
    postureGuidelines: [
      "Keep lower back pressed gently into floor at peak tilt",
      "Breathe out on pelvic tilt, breathe in on release",
      "Feet stay flat on mat, shoulder-width apart"
    ],
    commonMistakes: [
      "Lifting hips into a bridge instead of tilting pelvis",
      "Pushing with legs rather than contracting deep abdominal wall"
    ],
    correctionPrompts: [
      "Flatten the small of your back against the floor",
      "Engage your deep core like pulling navel to spine"
    ],
    assignedDoctorName: "Dr. Marcus Vance, PT, OCS"
  },
  {
    id: "ex-3",
    title: "Straight Leg Raises",
    conditionId: "cond-3",
    conditionName: "Knee Pain – Patellofemoral Pain",
    bodyRegion: "Knee",
    description: "Open-chain quadriceps strengthening with minimal patellofemoral compressive force.",
    targetMuscles: ["Rectus femoris", "Vastus medialis oblique", "Iliopsoas"],
    targetReps: 12,
    targetSets: 3,
    targetDurationSeconds: 150,
    difficulty: "Beginner",
    postureGuidelines: [
      "Keep knee fully locked in extension throughout",
      "Dorsiflex ankle so toes point toward ceiling",
      "Keep opposite knee bent to stabilize lower spine"
    ],
    commonMistakes: [
      "Allowing knee to bend during the lift",
      "Arching lower back off mat"
    ],
    correctionPrompts: [
      "Lock knee firmly before lifting leg",
      "Raise only to height of opposite bent knee"
    ],
    assignedDoctorName: "Dr. Sarah Jenkins, PT, DPT"
  },
  {
    id: "ex-4",
    title: "Pendulum Exercise",
    conditionId: "cond-4",
    conditionName: "Frozen Shoulder",
    bodyRegion: "Shoulder",
    description: "Codman pendulum exercise to provide gentle, passive glenohumeral joint traction and early capsular mobility without muscular resistance.",
    targetMuscles: ["Rotator cuff (passive relaxation)", "Posterior shoulder capsule"],
    targetReps: 15,
    targetSets: 2,
    targetDurationSeconds: 120,
    difficulty: "Beginner",
    postureGuidelines: [
      "Let arm dangle limp like a rope",
      "Torso movement initiates swinging",
      "Support upper body on sturdy surface"
    ],
    commonMistakes: [
      "Actively using shoulder muscles to swing arm",
      "Tensing shoulder toward neck"
    ],
    correctionPrompts: [
      "Relax arm muscles completely",
      "Sway trunk gently to move arm"
    ],
    assignedDoctorName: "Dr. Marcus Vance, PT, OCS"
  },
  {
    id: "ex-5",
    title: "Ankle Alphabet",
    conditionId: "cond-5",
    conditionName: "Ankle Sprain",
    bodyRegion: "Ankle & Foot",
    description: "Full dynamic range of motion mobility exercise for recovering talocrural and subtalar joints.",
    targetMuscles: ["Tibialis anterior", "Gastrocnemius", "Peroneus longus", "Peroneus brevis"],
    targetReps: 1, // Full A-Z cycle
    targetSets: 2,
    targetDurationSeconds: 180,
    difficulty: "Beginner",
    postureGuidelines: [
      "Articulate motion from ankle only",
      "Keep upper leg and knee stationary",
      "Draw letters as wide as comfort permits"
    ],
    commonMistakes: [
      "Moving whole leg from hip instead of isolating ankle",
      "Rushing through letters"
    ],
    correctionPrompts: [
      "Isolate movement at the ankle joint",
      "Trace full, deliberate letters in the air"
    ],
    assignedDoctorName: "Dr. Sarah Jenkins, PT, DPT"
  },
  {
    id: "ex-6",
    title: "Wrist Extensor Stretch",
    conditionId: "cond-6",
    conditionName: "Tennis Elbow",
    bodyRegion: "Elbow & Forearm",
    description: "Static tensile elongation of the forearm extensor bundle to reduce focal stress on the common extensor tendon origin.",
    targetMuscles: ["Extensor carpi radialis brevis", "Extensor digitorum", "Brachioradialis"],
    targetReps: 5,
    targetSets: 3,
    targetDurationSeconds: 150,
    difficulty: "Beginner",
    postureGuidelines: [
      "Keep elbow straight and palm facing down",
      "Apply gentle steady pull with opposite hand",
      "Maintain 20-30 second sustained hold"
    ],
    commonMistakes: [
      "Bending elbow to avoid stretch",
      "Twisting wrist diagonally"
    ],
    correctionPrompts: [
      "Lock elbow straight in front of shoulder",
      "Pull fingers straight back toward body"
    ],
    assignedDoctorName: "Dr. Marcus Vance, PT, OCS"
  },
  {
    id: "ex-7",
    title: "Piriformis Stretch",
    conditionId: "cond-7",
    conditionName: "Sciatica",
    bodyRegion: "Pelvis & Hip",
    description: "Supine figure-4 gluteal stretch to decompress the sciatic nerve tunnel beneath the piriformis muscle belly.",
    targetMuscles: ["Piriformis", "Gemelli", "Obturator internus", "Gluteus maximus"],
    targetReps: 4,
    targetSets: 3,
    targetDurationSeconds: 180,
    difficulty: "Intermediate",
    postureGuidelines: [
      "Keep head and neck resting on mat",
      "Cross ankle over opposite knee",
      "Draw thighs toward chest until gentle stretch is felt"
    ],
    commonMistakes: [
      "Tensing neck and lifting head off floor",
      "Allowing pelvis to lift completely off mat"
    ],
    correctionPrompts: [
      "Keep spine and head resting comfortably",
      "Breathe deeply into the gluteal stretch"
    ],
    assignedDoctorName: "Dr. Sarah Jenkins, PT, DPT"
  },
  {
    id: "ex-8",
    title: "Wall Angels",
    conditionId: "cond-8",
    conditionName: "Posture Correction – Upper Cross Syndrome",
    bodyRegion: "Cervical Spine",
    description: "Postural corrective movement targeting scapular upward rotation, thoracic extension, and deep stabilizer endurance.",
    targetMuscles: ["Lower trapezius", "Rhomboids", "Serratus anterior", "Pectoralis major (stretch)"],
    targetReps: 10,
    targetSets: 3,
    targetDurationSeconds: 180,
    difficulty: "Intermediate",
    postureGuidelines: [
      "Keep lower back, head, and sacrum contacting wall",
      "Maintain elbow and wrist contact with wall",
      "Slide arms upward in slow, continuous arc"
    ],
    commonMistakes: [
      "Arching lower back to force wrists against wall",
      "Shrugging shoulders up toward ears"
    ],
    correctionPrompts: [
      "Tuck ribs in and maintain spine contact",
      "Slide arms upward without lifting shoulders"
    ],
    assignedDoctorName: "Dr. Marcus Vance, PT, OCS"
  },
  {
    id: "ex-9",
    title: "Towel Stretch",
    conditionId: "cond-9",
    conditionName: "Heel Pain – Plantar Fasciitis",
    bodyRegion: "Ankle & Foot",
    description: "Non-weight-bearing stretch of the plantar aponeurosis and triceps surae complex, ideal for morning stiffness relief.",
    targetMuscles: ["Plantar fascia", "Gastrocnemius", "Soleus"],
    targetReps: 5,
    targetSets: 3,
    targetDurationSeconds: 150,
    difficulty: "Beginner",
    postureGuidelines: [
      "Sit upright with leg extended straight",
      "Loop towel under ball of foot, not just toes",
      "Pull evenly with both hands to dorsiflex foot"
    ],
    commonMistakes: [
      "Slouching forward or curling spine",
      "Pulling unevenly causing ankle to invert"
    ],
    correctionPrompts: [
      "Sit tall with chest lifted",
      "Pull towel evenly to draw toes straight back"
    ],
    assignedDoctorName: "Dr. Sarah Jenkins, PT, DPT"
  },
  {
    id: "ex-10",
    title: "Side Leg Raises",
    conditionId: "cond-10",
    conditionName: "Hip Pain",
    bodyRegion: "Pelvis & Hip",
    description: "Targeted hip abductor strengthening to enhance lateral pelvic stability and eliminate Trendelenburg compensatory mechanics.",
    targetMuscles: ["Gluteus medius", "Gluteus minimus", "Tensor fasciae latae"],
    targetReps: 12,
    targetSets: 3,
    targetDurationSeconds: 180,
    difficulty: "Intermediate",
    postureGuidelines: [
      "Lie straight on side, hips stacked vertically",
      "Keep top leg straight and toes facing forward",
      "Lead slightly with heel on the upward lift"
    ],
    commonMistakes: [
      "Rolling top hip backward toward floor",
      "Turning toes up toward ceiling (engaging hip flexors instead)"
    ],
    correctionPrompts: [
      "Keep top hip tilted slightly forward",
      "Lift with heel slightly higher than toe"
    ],
    assignedDoctorName: "Dr. Marcus Vance, PT, OCS"
  }
];

export const MOCK_DOCTOR: DoctorProfile = {
  id: "doc-1",
  email: "sarah.jenkins@physionova.health",
  fullName: "Dr. Sarah Jenkins, PT, DPT",
  role: "doctor",
  qualification: "Doctor of Physical Therapy (DPT), OCS",
  registrationNumber: "PT-NY-849204",
  specialization: "Orthopedic Rehabilitation & Post-Operative Recovery",
  experienceYears: 12,
  clinicName: "Manhattan Orthopedic & Sports Physiotherapy",
  activePatientsCount: 28,
  createdAt: "2023-01-15T08:00:00Z",
  isVerified: true
};

export const MOCK_PATIENTS: PatientProfile[] = [
  {
    id: "pat-1",
    email: "eleanor.vance@example.com",
    fullName: "Eleanor Vance",
    role: "patient",
    age: 42,
    gender: "Female",
    emergencyContact: "+1 (555) 234-8901 (Spouse - David Vance)",
    assignedDoctorId: "doc-1",
    assignedDoctorName: "Dr. Sarah Jenkins, PT, DPT",
    assignedConditionId: "cond-1",
    primaryCondition: "Neck Pain – Cervical Strain",
    medicalHistoryNotes: "Chronic cervical tightness following high-computer-use desk work. No radicular symptoms.",
    treatmentStartDate: "2024-09-10",
    recoveryMilestonePercent: 78,
    createdAt: "2024-09-08T10:00:00Z"
  },
  {
    id: "pat-2",
    email: "james.wilson@example.com",
    fullName: "James Wilson",
    role: "patient",
    age: 56,
    gender: "Male",
    emergencyContact: "+1 (555) 876-5432 (Daughter - Sarah Wilson)",
    assignedDoctorId: "doc-1",
    assignedDoctorName: "Dr. Sarah Jenkins, PT, DPT",
    assignedConditionId: "cond-2",
    primaryCondition: "Lower Back Pain",
    medicalHistoryNotes: "L4-L5 disc protrusion diagnosed 6 months ago. Under conservative physical therapy protocol.",
    treatmentStartDate: "2024-08-15",
    recoveryMilestonePercent: 62,
    createdAt: "2024-08-12T14:30:00Z"
  },
  {
    id: "pat-3",
    email: "maria.chen@example.com",
    fullName: "Maria Chen",
    role: "patient",
    age: 29,
    gender: "Female",
    emergencyContact: "+1 (555) 432-1098 (Sister - Linda Chen)",
    assignedDoctorId: "doc-1",
    assignedDoctorName: "Dr. Sarah Jenkins, PT, DPT",
    assignedConditionId: "cond-3",
    primaryCondition: "Knee Pain – Patellofemoral Pain",
    medicalHistoryNotes: "Runner with bilateral anterior knee discomfort during downhill runs.",
    treatmentStartDate: "2024-10-01",
    recoveryMilestonePercent: 85,
    createdAt: "2024-09-28T09:15:00Z"
  },
  {
    id: "pat-4",
    email: "robert.taylor@example.com",
    fullName: "Robert Taylor",
    role: "patient",
    age: 64,
    gender: "Male",
    emergencyContact: "+1 (555) 901-2345 (Wife - Karen Taylor)",
    assignedDoctorId: "doc-1",
    assignedDoctorName: "Dr. Sarah Jenkins, PT, DPT",
    assignedConditionId: "cond-4",
    primaryCondition: "Frozen Shoulder",
    medicalHistoryNotes: "Left adhesive capsulitis in thawing phase. Active abduction limited to 110 degrees.",
    treatmentStartDate: "2024-07-20",
    recoveryMilestonePercent: 54,
    createdAt: "2024-07-18T16:00:00Z"
  },
  {
    id: "pat-5",
    email: "sophia.martinez@example.com",
    fullName: "Sophia Martinez",
    role: "patient",
    age: 34,
    gender: "Female",
    emergencyContact: "+1 (555) 345-6789 (Brother - Carlos Martinez)",
    assignedDoctorId: "doc-1",
    assignedDoctorName: "Dr. Sarah Jenkins, PT, DPT",
    assignedConditionId: "cond-8",
    primaryCondition: "Posture Correction – Upper Cross Syndrome",
    medicalHistoryNotes: "Thoracic kyphotic tendency and bilateral rounded shoulder posture with tension headaches.",
    treatmentStartDate: "2024-10-15",
    recoveryMilestonePercent: 40,
    createdAt: "2024-10-12T11:45:00Z"
  }
];

export const MOCK_PRESCRIPTIONS: Prescription[] = [
  {
    id: "presc-1",
    patientId: "pat-1",
    patientName: "Eleanor Vance",
    doctorId: "doc-1",
    doctorName: "Dr. Sarah Jenkins, PT, DPT",
    conditionId: "cond-1",
    conditionName: "Neck Pain – Cervical Strain",
    exerciseId: "ex-1",
    exerciseTitle: "Chin Tucks",
    targetReps: 10,
    targetSets: 3,
    frequencyPerWeek: 5,
    durationWeeks: 6,
    doctorNotes: "Focus on slow retraction with 5-second hold. Ensure eyes remain level throughout.",
    createdAt: "2024-09-10T10:00:00Z",
    status: "Active"
  },
  {
    id: "presc-2",
    patientId: "pat-2",
    patientName: "James Wilson",
    doctorId: "doc-1",
    doctorName: "Dr. Sarah Jenkins, PT, DPT",
    conditionId: "cond-2",
    conditionName: "Lower Back Pain",
    exerciseId: "ex-2",
    exerciseTitle: "Pelvic Tilts",
    targetReps: 12,
    targetSets: 3,
    frequencyPerWeek: 6,
    durationWeeks: 8,
    doctorNotes: "Ensure lower back makes full contact with the mat. Avoid breath holding.",
    createdAt: "2024-08-16T11:00:00Z",
    status: "Active"
  },
  {
    id: "presc-3",
    patientId: "pat-3",
    patientName: "Maria Chen",
    doctorId: "doc-1",
    doctorName: "Dr. Sarah Jenkins, PT, DPT",
    conditionId: "cond-3",
    conditionName: "Knee Pain – Patellofemoral Pain",
    exerciseId: "ex-3",
    exerciseTitle: "Straight Leg Raises",
    targetReps: 15,
    targetSets: 3,
    frequencyPerWeek: 4,
    durationWeeks: 6,
    doctorNotes: "Keep knee completely straight throughout the lift. Maintain toes pointing skyward.",
    createdAt: "2024-10-02T09:30:00Z",
    status: "Active"
  }
];

export const MOCK_REPORTS: SessionReport[] = [
  {
    id: "rep-101",
    sessionId: "sess-901",
    patientId: "pat-1",
    patientName: "Eleanor Vance",
    doctorId: "doc-1",
    doctorName: "Dr. Sarah Jenkins, PT, DPT",
    exerciseTitle: "Chin Tucks",
    date: "2026-11-09",
    durationMinutes: 12,
    repsCompleted: 30,
    postureAccuracyAvg: 91,
    romAchievementPercent: 94,
    doctorNotes: "Patient maintained stable cervical horizontal glide. Shoulder shrugging significantly reduced.",
    aiInsights: [
      "Forward head displacement reduced by 14% compared to baseline",
      "Hold consistency sustained above 4.8 seconds per repetition",
      "Slight thoracic compensation noted on final set"
    ],
    therapistSignOff: true
  },
  {
    id: "rep-102",
    sessionId: "sess-902",
    patientId: "pat-2",
    patientName: "James Wilson",
    doctorId: "doc-1",
    doctorName: "Dr. Sarah Jenkins, PT, DPT",
    exerciseTitle: "Pelvic Tilts",
    date: "2026-11-08",
    durationMinutes: 15,
    repsCompleted: 36,
    postureAccuracyAvg: 86,
    romAchievementPercent: 82,
    doctorNotes: "Good pelvic mobility observed. Advised patient to slow down eccentric release phase.",
    aiInsights: [
      "Lumbar-to-floor contact achieved on 89% of completed reps",
      "Bilateral pelvic symmetry maintained within 3 degrees of level",
      "Mild abdominal fatigue detected after repetition 28"
    ],
    therapistSignOff: true
  },
  {
    id: "rep-103",
    sessionId: "sess-903",
    patientId: "pat-3",
    patientName: "Maria Chen",
    doctorId: "doc-1",
    doctorName: "Dr. Sarah Jenkins, PT, DPT",
    exerciseTitle: "Straight Leg Raises",
    date: "2026-11-10",
    durationMinutes: 14,
    repsCompleted: 36,
    postureAccuracyAvg: 94,
    romAchievementPercent: 96,
    doctorNotes: "Excellent quadriceps activation. Ready for progression to resistance band exercises next week.",
    aiInsights: [
      "Zero knee extensor lag detected at initial elevation",
      "Terminal height consistent at 12.4 inches across all sets",
      "Optimal dorsiflexion angle sustained at 92 degrees"
    ],
    therapistSignOff: false
  }
];

export const MOCK_APPOINTMENTS: Appointment[] = [
  {
    id: "app-1",
    patientId: "pat-1",
    patientName: "Eleanor Vance",
    doctorId: "doc-1",
    doctorName: "Dr. Sarah Jenkins, PT, DPT",
    dateTime: "2026-11-12T14:00:00Z",
    type: "Virtual Telehealth",
    status: "Scheduled",
    meetingUrl: "https://telehealth.physionova.health/v/doc-1-pat-1",
    notes: "Review cervical retraction progress and update prescription hold duration."
  },
  {
    id: "app-2",
    patientId: "pat-3",
    patientName: "Maria Chen",
    doctorId: "doc-1",
    doctorName: "Dr. Sarah Jenkins, PT, DPT",
    dateTime: "2026-11-14T10:30:00Z",
    type: "In-Clinic Evaluation",
    status: "Scheduled",
    notes: "Manual assessment of patellar glide and resistance progression."
  },
  {
    id: "app-3",
    patientId: "pat-2",
    patientName: "James Wilson",
    doctorId: "doc-1",
    doctorName: "Dr. Sarah Jenkins, PT, DPT",
    dateTime: "2026-11-15T16:00:00Z",
    type: "Virtual Telehealth",
    status: "Scheduled",
    meetingUrl: "https://telehealth.physionova.health/v/doc-1-pat-2",
    notes: "Evaluate lumbar stability progress and daily walking tolerance."
  }
];

export const MOCK_DOCTOR_ANALYTICS: DoctorAnalytics = {
  totalPatients: 28,
  activePatients: 24,
  patientsExercisingNow: 3,
  pendingReports: 5,
  upcomingAppointmentsCount: 8,
  weeklyAdherenceRate: 88,
  averagePostureAccuracy: 89.4,
  completionTrend: [
    { day: "Mon", sessions: 22, avgAccuracy: 88 },
    { day: "Tue", sessions: 26, avgAccuracy: 89 },
    { day: "Wed", sessions: 25, avgAccuracy: 91 },
    { day: "Thu", sessions: 29, avgAccuracy: 90 },
    { day: "Fri", sessions: 27, avgAccuracy: 92 },
    { day: "Sat", sessions: 18, avgAccuracy: 87 },
    { day: "Sun", sessions: 15, avgAccuracy: 86 }
  ],
  conditionDistribution: [
    { name: "Cervical Spine", count: 8 },
    { name: "Lumbar Spine", count: 9 },
    { name: "Knee / Lower Limb", count: 5 },
    { name: "Shoulder / Upper Limb", count: 4 },
    { name: "Posture / Ergonomics", count: 2 }
  ]
};

export const MOCK_PATIENT_ANALYTICS: PatientAnalytics = {
  dailyStreak: 6,
  totalSessionsCompleted: 24,
  totalTimeMinutes: 340,
  averageAccuracy: 91.2,
  recoveryProgressPercent: 78,
  weeklyProgress: [
    { day: "Mon", repsCompleted: 30, targetReps: 30 },
    { day: "Tue", repsCompleted: 30, targetReps: 30 },
    { day: "Wed", repsCompleted: 28, targetReps: 30 },
    { day: "Thu", repsCompleted: 30, targetReps: 30 },
    { day: "Fri", repsCompleted: 30, targetReps: 30 },
    { day: "Sat", repsCompleted: 30, targetReps: 30 },
    { day: "Sun", repsCompleted: 20, targetReps: 30 }
  ],
  accuracyHistory: [
    { session: "Sess 1", accuracy: 76 },
    { session: "Sess 2", accuracy: 81 },
    { session: "Sess 3", accuracy: 84 },
    { session: "Sess 4", accuracy: 86 },
    { session: "Sess 5", accuracy: 89 },
    { session: "Sess 6", accuracy: 92 },
    { session: "Sess 7", accuracy: 91 }
  ],
  romHistory: [
    { date: "Oct 1", angleAchieved: 14, normalRange: 20 },
    { date: "Oct 10", angleAchieved: 16, normalRange: 20 },
    { date: "Oct 20", angleAchieved: 18, normalRange: 20 },
    { date: "Nov 1", angleAchieved: 19, normalRange: 20 },
    { date: "Nov 10", angleAchieved: 20, normalRange: 20 }
  ]
};

