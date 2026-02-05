from app import extract_amounts_docai

file_path = r"C:\4saccounts\uploads\invoices\Invoice_SZCNN25173454_3012026101252.pdf"

print("Testing CTL invoice extraction...")
result = extract_amounts_docai(file_path)

print(f"\nResults:")
print(f"Amount: {result['amount']}")
print(f"Subtotal: {result['subtotal']}")
print(f"Total INR: {result['total_inr']}")
print(f"Calculation: {result['calculation']}")
