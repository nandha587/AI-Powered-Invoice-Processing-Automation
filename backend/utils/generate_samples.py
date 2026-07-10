import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def create_sample_invoice(filename: str, vendor: str, inv_no: str, date_str: str, 
                          subtotal: float, tax: float, total: float, gst: str = "27AAAAA1111A1Z1",
                          email: str = "billing@acme.com", phone: str = "+1-555-0101"):
    """
    Creates a professionally formatted PDF invoice using ReportLab.
    """
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    doc = SimpleDocTemplate(filename, pagesize=letter, rightMargin=54, leftMargin=54, topMargin=54, bottomMargin=54)
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle(
        'InvoiceTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=colors.HexColor("#1e293b")
    )
    
    sub_title_style = ParagraphStyle(
        'InvoiceSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#64748b")
    )
    
    label_style = ParagraphStyle(
        'Label',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#475569")
    )
    
    value_style = ParagraphStyle(
        'Value',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#0f172a")
    )

    hdr_cell_style = ParagraphStyle(
        'HdrCell',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=11,
        textColor=colors.white
    )

    cell_style = ParagraphStyle(
        'Cell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#334155")
    )

    story = []
    
    # Vendor Title
    story.append(Paragraph(vendor, title_style))
    story.append(Paragraph(f"Email: {email} | Phone: {phone}", sub_title_style))
    story.append(Paragraph(f"Tax/GSTIN Registration: {gst}", sub_title_style))
    story.append(Spacer(1, 20))
    
    # Divider
    story.append(Table([[""]], colWidths=[504], rowHeights=[2], style=TableStyle([('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#cbd5e1"))])))
    story.append(Spacer(1, 15))
    
    # Invoice Metadata details
    meta_data = [
        [Paragraph("Invoice Number:", label_style), Paragraph(inv_no, value_style), Paragraph("Invoice Date:", label_style), Paragraph(date_str, value_style)],
        [Paragraph("Purchase Order #:", label_style), Paragraph("PO-99182", value_style), Paragraph("Payment Terms:", label_style), Paragraph("Net 30", value_style)],
        [Paragraph("Due Date:", label_style), Paragraph("2026-08-10", value_style), Paragraph("Address:", label_style), Paragraph("100 Industrial Parkway, Sector 4", value_style)]
    ]
    meta_table = Table(meta_data, colWidths=[100, 150, 100, 154])
    meta_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6)
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 20))
    
    # Line Items
    headers = [Paragraph("Item Description", hdr_cell_style), Paragraph("Quantity", hdr_cell_style), Paragraph("Unit Price", hdr_cell_style), Paragraph("Total", hdr_cell_style)]
    row1 = [Paragraph("Enterprise Software Cloud License Subscription", cell_style), Paragraph("1", cell_style), Paragraph(f"${subtotal:.2f}", cell_style), Paragraph(f"${subtotal:.2f}", cell_style)]
    
    table_data = [headers, row1]
    
    line_table = Table(table_data, colWidths=[250, 70, 94, 90])
    line_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(line_table)
    story.append(Spacer(1, 20))
    
    # Totals table block
    totals_data = [
        [Paragraph("", cell_style), Paragraph("Subtotal:", label_style), Paragraph(f"${subtotal:.2f}", value_style)],
        [Paragraph("", cell_style), Paragraph("Tax (10%):", label_style), Paragraph(f"${tax:.2f}", value_style)],
        [Paragraph("", cell_style), Paragraph("Total Amount:", label_style), Paragraph(f"${total:.2f}", value_style)]
    ]
    totals_table = Table(totals_data, colWidths=[280, 114, 110])
    totals_table.setStyle(TableStyle([
        ('ALIGN', (1, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (2, 0), (-1, -1), 'RIGHT'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('GRID', (1, 2), (-1, 2), 1.0, colors.HexColor("#0f172a")) # Thick border for total amount row
    ]))
    story.append(totals_table)
    
    doc.build(story)
    print(f"Generated sample invoice: {filename}")

def generate_all_samples():
    base_dir = "backend/uploads"
    # 1. Valid Invoice
    create_sample_invoice(
        filename=os.path.join(base_dir, "sample_invoice_valid.pdf"),
        vendor="Acme Software Solutions",
        inv_no="INV-2026-001",
        date_str="2026-07-10",
        subtotal=100.00,
        tax=10.00,
        total=110.00
    )
    
    # 2. Mathematically Invalid Invoice (Subtotal + Tax != Total)
    create_sample_invoice(
        filename=os.path.join(base_dir, "sample_invoice_invalid_math.pdf"),
        vendor="Global Supplies Inc",
        inv_no="INV-2026-002",
        date_str="2026-07-09",
        subtotal=100.00,
        tax=5.00,
        total=110.00  # Mathematical mismatch! (100 + 5 != 110)
    )
    
    # 3. RPA Blacklisted Vendor Invoice (Trigger ERP failure exception)
    create_sample_invoice(
        filename=os.path.join(base_dir, "sample_invoice_rpa_fail.pdf"),
        vendor="ERR-VENDOR",  # blacklisted vendor name will trigger 400 rejection in ERP mock API
        inv_no="INV-2026-003",
        date_str="2026-07-08",
        subtotal=200.00,
        tax=20.00,
        total=220.00
    )

if __name__ == "__main__":
    generate_all_samples()
