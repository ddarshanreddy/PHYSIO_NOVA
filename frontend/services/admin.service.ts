import { User } from "@/types";
import { MOCK_PATIENTS, MOCK_DOCTOR } from "@/data/mock-data";

export interface SystemStatus {
  apiStatus: "Healthy" | "Degraded" | "Offline";
  databaseStatus: "Connected" | "Disconnected";
  aiInferenceEngine: "Standby" | "Active" | "Offline";
  totalUsers: number;
  totalDoctors: number;
  totalPatients: number;
  pendingDoctorVerifications: number;
  activeSessionsToday: number;
}

export const adminService = {
  async getSystemStatus(): Promise<SystemStatus> {
    return {
      apiStatus: "Healthy",
      databaseStatus: "Connected",
      aiInferenceEngine: "Standby",
      totalUsers: 1420,
      totalDoctors: 84,
      totalPatients: 1336,
      pendingDoctorVerifications: 6,
      activeSessionsToday: 184
    };
  },

  async getAllUsers(): Promise<User[]> {
    return [
      MOCK_DOCTOR,
      ...MOCK_PATIENTS,
      {
        id: "doc-2",
        email: "marcus.vance@physionova.health",
        fullName: "Dr. Marcus Vance, PT, OCS",
        role: "doctor",
        createdAt: "2023-04-10T12:00:00Z"
      },
      {
        id: "admin-1",
        email: "admin@physionova.health",
        fullName: "Platform Administrator",
        role: "admin",
        createdAt: "2023-01-01T00:00:00Z"
      }
    ];
  },

  async verifyDoctor(doctorId: string, approved: boolean): Promise<{ success: boolean; message: string }> {
    return {
      success: true,
      message: approved ? `Doctor account ${doctorId} approved` : `Doctor account ${doctorId} rejected`
    };
  }
};

