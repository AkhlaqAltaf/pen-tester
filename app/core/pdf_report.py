from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from typing import List, Dict


async def generate_pdf(path: str, job_id: str, targets: List[str], ip_map: Dict[str, str], findings: List[Dict], logs_text: str) -> None:
    c = canvas.Canvas(path, pagesize=A4)
    width, height = A4

    def draw_header(title: str):
        c.setFont("Helvetica-Bold", 16)
        c.drawString(2*cm, height - 2*cm, title)
        c.setFont("Helvetica", 10)
        c.drawString(2*cm, height - 2.6*cm, f"Job: {job_id}")

    def draw_lines(lines: List[str], start_y: float, line_height: float = 12):
        y = start_y
        for line in lines:
            if y < 2*cm:
                c.showPage()
                y = height - 2*cm
            c.drawString(2*cm, y, line[:110])
            y -= line_height
        return y

    # Cover
    draw_header("Pentest Report")
    y = height - 3.2*cm
    c.setFont("Helvetica", 12)
    y = draw_lines(["Targets:"] + [f"- {t} (IP: {ip_map.get(t, 'n/a')})" for t in targets], y)
    c.showPage()

    # Findings
    draw_header("Findings")
    y = height - 3.2*cm
    if not findings:
        y = draw_lines(["No clear vulnerabilities detected by AI analysis (manual review recommended)."], y)
    else:
        for f in findings:
            lines = [
                f"Severity: {f.get('severity','')} | {f.get('title','')}",
                f"Description: {f.get('description','')}",
                f"Recommendation: {f.get('recommendation','')}",
                "",
            ]
            y = draw_lines(lines, y)
    c.showPage()

    # Logs appendix
    draw_header("Appendix: Logs")
    y = height - 3.2*cm
    for chunk in logs_text.splitlines():
        if not chunk.strip():
            chunk = " "
        y = draw_lines([chunk], y)
    c.save()
