"""Report export: PDF (reportlab) and CSV — attachment downloads."""

from __future__ import annotations

import csv
import io
from typing import Any


def build_report_pdf(
    payload: dict[str, Any],
    *,
    patient_name: str,
    doctor_name: str | None,
    exercise_title: str | None,
) -> bytes:
    """Render a single-session progress report to PDF (in-memory bytes)."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    x, y = width - 20 * mm, height - 20 * mm

    def line(label: str, value: Any, bold: bool = False) -> None:
        nonlocal y
        y -= 7 * mm
        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold" if bold else "Helvetica", 10)
        c.drawString(x - 150 * mm, y, str(label))
        c.setFont("Helvetica", 10)
        c.drawString(x - 90 * mm, y, "" if value is None else str(value))

    # Header
    c.setFillColor(colors.HexColor("#1a5fb4"))
    c.rect(0, height - 16 * mm, width, 16 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(15 * mm, height - 11 * mm, "PHYSIO_NOVA — Session Progress Report")

    c.setFillColor(colors.black)
    y = height - 26 * mm
    c.setFont("Helvetica", 9)
    c.drawString(x - 150 * mm, y, "This report is an immutable record of measured session data.")
    y -= 4 * mm
    c.setFont("Helvetica", 9)
    c.drawString(
        x - 150 * mm, y, "Amendments appear as separate therapist feedback entries."
    )

    c.setFont("Helvetica-Bold", 11)
    y -= 10 * mm
    c.drawString(x - 150 * mm, y, "Session details")

    line("Report ID", payload.get("id"))
    line("Report date", payload.get("date"))
    line("Patient", patient_name)
    line("Reviewing clinician", doctor_name or "—")
    line("Exercise", exercise_title or "—")
    line("Session ID", payload.get("sessionId"))
    line("Duration (minutes)", payload.get("durationMinutes"))
    line("Repetitions completed", payload.get("repsCompleted"))
    line("Correct / incorrect reps", f"{payload.get('correctReps')} / {payload.get('incorrectReps')}")
    line("Posture accuracy (%)", payload.get("postureAccuracyAvg"))
    line("ROM achievement (%)", payload.get("romAchievementPercent"))
    line("Therapist sign-off", "Yes" if payload.get("therapistSignOff") else "No")

    y -= 8 * mm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(x - 150 * mm, y, "Automated insights (rule-based, from measurements)")
    c.setFont("Helvetica", 10)
    for insight in payload.get("aiInsights") or []:
        y -= 6 * mm
        c.drawString(x - 148 * mm, y, f"- {insight}")

    notes = payload.get("doctorNotes")
    if notes:
        y -= 9 * mm
        c.setFont("Helvetica-Bold", 11)
        c.drawString(x - 150 * mm, y, "Clinician notes")
        c.setFont("Helvetica", 10)
        for chunk in _wrap(notes, 95):
            y -= 6 * mm
            c.drawString(x - 148 * mm, y, chunk)

    c.setFont("Helvetica", 8)
    c.setFillColor(colors.grey)
    c.drawString(
        15 * mm,
        10 * mm,
        "PHYSIO_NOVA rehabilitation platform — generated report. Values are "
        "derived solely from recorded session measurements.",
    )
    c.showPage()
    c.save()
    return buf.getvalue()


def build_report_csv(payload: dict[str, Any]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["field", "value"])
    for key in (
        "id",
        "sessionId",
        "patientId",
        "patientName",
        "doctorId",
        "doctorName",
        "exerciseTitle",
        "date",
        "durationMinutes",
        "repsCompleted",
        "correctReps",
        "incorrectReps",
        "postureAccuracyAvg",
        "romAchievementPercent",
        "therapistSignOff",
        "version",
    ):
        writer.writerow([key, payload.get(key)])
    writer.writerow([])
    writer.writerow(["aiInsights"])
    for insight in payload.get("aiInsights") or []:
        writer.writerow([insight])
    return buf.getvalue().encode("utf-8-sig")


def _wrap(text: str, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for w in words:
        if len(current) + len(w) + 1 > width:
            lines.append(current)
            current = w
        else:
            current = f"{current} {w}".strip()
    if current:
        lines.append(current)
    return lines or [text]
