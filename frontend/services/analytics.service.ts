import { DoctorAnalytics, PatientAnalytics } from "@/types";
import { MOCK_DOCTOR_ANALYTICS, MOCK_PATIENT_ANALYTICS } from "@/data/mock-data";

export const analyticsService = {
  async getDoctorAnalytics(): Promise<DoctorAnalytics> {
    return MOCK_DOCTOR_ANALYTICS;
  },

  async getPatientAnalytics(): Promise<PatientAnalytics> {
    return MOCK_PATIENT_ANALYTICS;
  }
};

