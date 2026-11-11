import { Prescription } from "@/types";
import { MOCK_PRESCRIPTIONS } from "@/data/mock-data";

export interface CreatePrescriptionPayload {
  patientId: string;
  patientName: string;
  conditionId: string;
  conditionName: string;
  exerciseId: string;
  exerciseTitle: string;
  targetReps: number;
  targetSets: number;
  frequencyPerWeek: number;
  durationWeeks: number;
  doctorNotes: string;
}

export const prescriptionService = {
  async getPrescriptions(patientId?: string): Promise<Prescription[]> {
    if (patientId) {
      return MOCK_PRESCRIPTIONS.filter((p) => p.patientId === patientId);
    }
    return MOCK_PRESCRIPTIONS;
  },

  async createPrescription(payload: CreatePrescriptionPayload): Promise<Prescription> {
    const newPrescription: Prescription = {
      id: `presc-${Date.now()}`,
      doctorId: "doc-1",
      doctorName: "Dr. Sarah Jenkins, PT, DPT",
      createdAt: new Date().toISOString(),
      status: "Active",
      ...payload
    };
    return newPrescription;
  }
};

