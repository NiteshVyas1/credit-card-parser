from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

def create_sample_statement(bank_name, filename):
    c = canvas.Canvas(filename, pagesize=letter)
    width, height = letter

    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 50, f"{bank_name} Credit Card Statement")

    c.setFont("Helvetica", 12)
    c.drawString(50, height - 100, "Cardholder Name: NITESH VYAS")
    c.drawString(50, height - 120, "Card Ending: **1234")
    c.drawString(50, height - 140, "Statement Period: 01 Sep 2025 - 30 Sep 2025")
    c.drawString(50, height - 160, "Payment Due Date: 20 Oct 2025")
    c.drawString(50, height - 180, "Total Amount Due: ₹12,345.67")

    c.save()

# Generate sample statements for 5 banks
banks = ["HDFC Bank", "ICICI Bank", "SBI Card", "Axis Bank", "American Express"]
for b in banks:
    create_sample_statement(b, f"{b.replace(' ', '_').lower()}.pdf")

print("✅ Sample PDFs created successfully!")

