import io
import csv
from datetime import datetime
from typing import List, Dict, Any
import pandas as pd
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from backend.models.entities import ExceptionRecord

def get_exceptions_list(exceptions: List[ExceptionRecord]) -> List[Dict[str, Any]]:
    """
    Format exception records into a standard dictionary list for reports.
    """
    return [
        {
            "Exception ID": record.exception_id,
            "Invoice Number": record.invoice_number or "N/A",
            "Reason": record.reason,
            "Created At": record.created_at.strftime("%Y-%m-%d %H:%M:%S") if isinstance(record.created_at, datetime) else str(record.created_at),
            "OCR Text Snippet": (record.ocr_text[:100] + "...") if record.ocr_text else "N/A"
        }
        for record in exceptions
    ]

def generate_csv_report(exceptions: List[ExceptionRecord]) -> bytes:
    """
    Generate a CSV file in memory containing the exception report.
    """
    data = get_exceptions_list(exceptions)
    if not data:
        data = [{"Message": "No exceptions found in this period"}]
        
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=data[0].keys())
    writer.writeheader()
    writer.writerows(data)
    
    return output.getvalue().encode("utf-8")

def generate_excel_report(exceptions: List[ExceptionRecord]) -> bytes:
    """
    Generate an Excel spreadsheet in memory containing the exception report.
    """
    data = get_exceptions_list(exceptions)
    df = pd.DataFrame(data)
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Exceptions")
        
    return output.getvalue()

def generate_pdf_report(exceptions: List[ExceptionRecord]) -> bytes:
    """
    Generate a formatted PDF document in memory containing the exception report.
    """
    data = get_exceptions_list(exceptions)
    
    output = io.BytesIO()
    doc = SimpleDocTemplate(
        output,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=54,
        bottomMargin=54
    )
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        name="TitleStyle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#A83232")  # Premium deep crimson accent
    )
    
    text_style = ParagraphStyle(
        name="TextStyle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#2C3E50")
    )
    
    table_hdr_style = ParagraphStyle(
        name="TableHdrStyle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=11,
        textColor=colors.white
    )
    
    table_cell_style = ParagraphStyle(
        name="TableCellStyle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#34495E")
    )
    
    elements = []
    
    # Header Section
    elements.append(Paragraph("AI Invoice Processing Exception Report", title_style))
    elements.append(Spacer(1, 10))
    elements.append(Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", text_style))
    elements.append(Paragraph(f"Total Exception Records: {len(exceptions)}", text_style))
    elements.append(Spacer(1, 20))
    
    if not exceptions:
        elements.append(Paragraph("No exceptions have been logged in the system.", text_style))
    else:
        # Construct table
        headers = ["ID", "Invoice #", "Failure Reason", "Timestamp"]
        table_data = [[Paragraph(h, table_hdr_style) for h in headers]]
        
        # Populate rows
        for row in data:
            table_data.append([
                Paragraph(str(row["Exception ID"]), table_cell_style),
                Paragraph(row["Invoice Number"], table_cell_style),
                Paragraph(row["Reason"], table_cell_style),
                Paragraph(row["Created At"], table_cell_style),
            ])
            
        # Define table design (widths must sum up to width of page = 612 - 72 = 540)
        col_widths = [40, 90, 290, 120]
        exc_table = Table(table_data, colWidths=col_widths)
        
        # Style table
        exc_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#2C3E50")),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#BDC3C7")),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
            # Alternate row backgrounds
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor("#F8F9FA"), colors.HexColor("#FFFFFF")])
        ]))
        
        elements.append(exc_table)
        
    doc.build(elements)
    return output.getvalue()
