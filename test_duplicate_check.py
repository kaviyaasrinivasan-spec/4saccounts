"""
Test script to verify duplicate detection logic
"""
from db_manager import check_job_exists_by_path
import os

# Test with existing Excel path from database
test_path = r"C:\4saccounts\downloads\Zoho_115\wanhai payment.xlsx"

print("=" * 80)
print("DUPLICATE DETECTION TEST")
print("=" * 80)

print(f"\nTesting with path: {test_path}")
print(f"Absolute path: {os.path.abspath(test_path)}")

exists = check_job_exists_by_path(test_path)

if exists:
    print("\n✅ DUPLICATE DETECTED - This job already exists in database")
    print("   The system will skip this entry and prevent duplicate insertion")
else:
    print("\n❌ NOT FOUND - This would be treated as a new job")

print("\n" + "=" * 80)
print("HOW IT WORKS:")
print("=" * 80)
print("1. When a new mail arrives, the system downloads Excel + PDF files")
print("2. Before inserting into database, it checks if the Excel file path already exists")
print("3. If exists: Skips the entry (prevents duplicate)")
print("4. If not exists: Inserts as a new job")
print("\nThis ensures the same email is NOT processed multiple times!")
