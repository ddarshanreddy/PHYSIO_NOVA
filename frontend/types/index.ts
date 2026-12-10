export type UserRole = "doctor" | "patient" | "admin" | "guest";

export interface User {
  id: string;
  email: string;
  fullName: string;
  role: UserRole;
  phone?: string;
  avatarUrl?: string;
  createdAt: string;
  isVerified?: boolean;
}

export interface DoctorProfile extends User {
  role: "doctor";
  qualification: string;
  registrationNumber: string;
  specialization: string;
  experienceYears: number;
  clinicName: string;
  activePatientsCount: number;
}

export interface PatientProfile extends User {
  role: "patient";
  age: number;
  gender?: string;
  emergencyContact: string;
  assignedDoctorId?: string;
  assignedDoctorName?: string;
  assignedConditionId?: string;
  primaryCondition?: string;
  medicalHistoryNotes?: string;
  treatmentStartDate?: string;
  recoveryMilestonePercent?: number;
}

export interface BodyRegion {
  id: string;
  name: "Cervical Spine" | "Lumbar Spine" | "Knee" | "Shoulder" | "Ankle & Foot" | "Elbow & Forearm" | "Pelvis & Hip";
}

export interface PhysiotherapyCondition {
  id: string;
  name: string;
  subCategory: string;
  description: string;
  bodyRegion: string;
  defaultExerciseId: string;
  defaultExerciseName: string;
  exerciseInstructions: string[];
  safetyPrecautions: string[];
  contraindications: string[];
  rehabGoals: string[];
}

export interface Exercise {
  id: string;
  title: string;
  conditionId: string;
  conditionName: string;
  bodyRegion: string;
  description: string;
  videoUrl?: string;
  thumbnailUrl?: string;
  targetMuscles: string[];
  targetReps: number;
  targetSets: number;
  targetDurationSeconds: number;
  difficulty: "Beginner" | "Intermediate" | "Advanced";
  postureGuidelines: string[];
  commonMistakes: string[];
  correctionPrompts: string[];
  assignedDoctorName?: string;
}

export interface Prescription {
  id: string;
  patientId: string;
  patientName: string;
  doctorId: string;
  doctorName: string;
  conditionId: string;
  conditionName: string;
  exerciseId: string;
  exerciseTitle: string;
  targetReps: number;
  targetSets: number;
  frequencyPerWeek: number;
  durationWeeks: number;
  doctorNotes: string;
  createdAt: string;
  status: "Active" | "Completed" | "Paused";
}

export interface JointAngleTelemetry {
  joint: string;
  currentAngle: number;
  targetAngleMin?: number | null;
  targetAngleMax?: number | null;
  isOptimal?: boolean | null;
  confidence?: number | null;
  angleKey?: string | null;
}

export type PostureStatus = "CORRECT" | "INCORRECT" | "UNCERTAIN";

export interface PoseLandmark {
  index: number;
  name: string;
  x: number;
  y: number;
  z: number;
  visibility?: number | null;
}

export interface DetectedDeviation {
  ruleId: string;
  joint: string;
  status: PostureStatus;
  severity: "low" | "medium" | "high";
  message: string;
  measured?: number | null;
  threshold?: number | null;
  thresholdLow?: number | null;
  thresholdHigh?: number | null;
  phase?: string;
}

export interface AIModelInfo {
  loaded: boolean;
  modelPath: string;
  projectName: string;
  modelName: string;
  estimatorType: string;
  classes: string[];
  classCount: number;
  featureColumns: string[];
  featureCount: number;
  kinematicFeatures: string[];
  sessionFeatures: string[];
  imputedClinicalFeatures: string[];
  loadError?: string | null;
  note?: string;
}

export interface DebugInfo {
  allJointAngles: {
    leftElbow: number | null;
    rightElbow: number | null;
    leftShoulder: number | null;
    rightShoulder: number | null;
    leftHip: number | null;
    rightHip: number | null;
    leftKnee: number | null;
    rightKnee: number | null;
  };
  signalKey: string | null;
  signalValue: number | null;
  anchorValue: number | null;
  observedTravel: number;
  requiredTravel: number;
  fsmState: string;
  repEventTriggered: boolean;
  notCountedReason: string;
}

export interface ExerciseSession {
  id: string;
  userId: string;
  patientName?: string;
  exerciseId: string;
  exerciseTitle: string;
  repsCompleted: number;
  incorrectRepsCompleted?: number;
  totalRepsAttempted?: number;
  repsTarget: number;
  accuracyScore: number; // 0 - 100%
  durationSeconds: number;
  postureStabilityScore: number;
  rangeOfMotionMin: number;
  rangeOfMotionMax: number;
  feedbackEvents: string[];
  timestamp: string;
  status: "completed" | "interrupted" | "in_progress";
}

export interface SessionReport {
  id: string;
  sessionId: string;
  patientId: string;
  patientName: string;
  doctorId: string;
  doctorName: string;
  exerciseTitle: string;
  date: string;
  durationMinutes: number;
  repsCompleted: number;
  postureAccuracyAvg: number;
  romAchievementPercent: number;
  doctorNotes?: string;
  aiInsights: string[];
  therapistSignOff: boolean;
}

export interface Appointment {
  id: string;
  patientId: string;
  patientName: string;
  doctorId: string;
  doctorName: string;
  dateTime: string;
  type: "Virtual Telehealth" | "In-Clinic Evaluation" | "Follow-up Review";
  status: "Scheduled" | "In Progress" | "Completed" | "Cancelled";
  meetingUrl?: string;
  notes?: string;
}

export interface DoctorAnalytics {
  totalPatients: number;
  activePatients: number;
  patientsExercisingNow: number;
  pendingReports: number;
  upcomingAppointmentsCount: number;
  weeklyAdherenceRate: number;
  averagePostureAccuracy: number;
  completionTrend: { day: string; sessions: number; avgAccuracy: number }[];
  conditionDistribution: { name: string; count: number }[];
}

export interface PatientAnalytics {
  dailyStreak: number;
  totalSessionsCompleted: number;
  totalTimeMinutes: number;
  averageAccuracy: number;
  recoveryProgressPercent: number;
  weeklyProgress: { day: string; repsCompleted: number; targetReps: number }[];
  accuracyHistory: { session: string; accuracy: number }[];
  romHistory: { date: string; angleAchieved: number; normalRange: number }[];
}

export interface AccessibilitySettings {
  highContrast: boolean;
  fontSize: "normal" | "lg" | "xl";
  reducedMotion: boolean;
  screenReaderOptimized: boolean;
  voiceGuidance: boolean;
  voiceGuidanceVolume: number;
  speechRate: number;
  subtitlesEnabled: boolean;
  visualAlerts: boolean;
  audioIndependentFeedback: boolean;
}

export interface ApiResponse<T> {
  data: T;
  message?: string;
  success: boolean;
  timestamp: string;
}
