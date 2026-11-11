import { PatientProfile } from "@/types";
import { MOCK_PATIENTS } from "@/data/mock-data";

export const patientService = {
  async getProfile(): Promise<PatientProfile> {
    return MOCK_PATIENTS[0];
  },

  async updateProfile(updates: Partial<PatientProfile>): Promise<PatientProfile> {
    const patient = { ...MOCK_PATIENTS[0], ...updates };
    return patient;
  }
};

