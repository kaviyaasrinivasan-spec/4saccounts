
import pdfplumber

path = 'uploads/docket front page_2545.pdf'
with pdfplumber.open(path) as pdf:
    for i, page in enumerate(pdf.pages):
        text = page.extract_text()
        print(f"Page {i} text: '{text}'")
