import { Appointment } from "@/types";
import { MOCK_APPOINTMENTS } from "@/data/mock-data";

export interface BookAppointmentPayload {
  patientId: string;
  patientName: string;
  dateTime: string;
  type: "Virtual Telehealth" | "In-Clinic Evaluation" | "Follow-up Review";
  notes?: string;
}

export const appointmentService = {
  async getAppointments(): Promise<Appointment[]> {
    return MOCK_APPOINTMENTS;
  },

  async bookAppointment(payload: BookAppointmentPayload): Promise<Appointment> {
    const newAppointment: Appointment = {
      id: `app-${Date.now()}`,
      doctorId: "doc-1",
      doctorName: "Dr. Sarah Jenkins, PT, DPT",
      status: "Scheduled",
      ...payload
    };
    return newAppointment;
  }
};

