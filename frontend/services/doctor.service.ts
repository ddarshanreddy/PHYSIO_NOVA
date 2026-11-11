import { PatientProfile, DoctorProfile } from "@/types";
import { MOCK_DOCTOR, MOCK_PATIENTS } from "@/data/mock-data";

export const doctorService = {
  async getProfile(): Promise<DoctorProfile> {
    return MOCK_DOCTOR;
  },

  async getPatients(searchQuery = "", filterCondition = ""): Promise<PatientProfile[]> {
    return MOCK_PATIENTS.filter((p) => {
      const matchSearch =
        !searchQuery ||
        p.fullName.toLowerCase().includes(searchQuery.toLowerCase()) ||
        p.email.toLowerCase().includes(searchQuery.toLowerCase()) ||
        p.id.toLowerCase().includes(searchQuery.toLowerCase());
      const matchCondition = !filterCondition || p.primaryCondition?.includes(filterCondition);
      return matchSearch && matchCondition;
    });
  },

  async getPatientById(id: string): Promise<PatientProfile | null> {
    const patient = MOCK_PATIENTS.find((p) => p.id === id);
    return patient || null;
  },

  async updatePatientNotes(patientId: string, notes: string): Promise<{ success: boolean }> {
    const patient = MOCK_PATIENTS.find((p) => p.id === patientId);
    if (patient) {
      patient.medicalHistoryNotes = notes;
    }
    return { success: true };
  }
};

