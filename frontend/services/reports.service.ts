import { SessionReport } from "@/types";
import { MOCK_REPORTS } from "@/data/mock-data";

export const reportsService = {
  async getReports(patientId?: string): Promise<SessionReport[]> {
    if (patientId) {
      return MOCK_REPORTS.filter((r) => r.patientId === patientId);
    }
    return MOCK_REPORTS;
  },

  async signOffReport(reportId: string, notes: string): Promise<SessionReport> {
    const report = MOCK_REPORTS.find((r) => r.id === reportId);
    if (!report) {
      throw new Error("Report not found");
    }
    report.therapistSignOff = true;
    report.doctorNotes = notes;
    return report;
  }
};

