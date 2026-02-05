import win32com.client
try:
    print("Attempting to connect to Outlook...")
    outlook = win32com.client.GetActiveObject("Outlook.Application")
    print("Connected to active Outlook instance.")
    inbox = outlook.GetNamespace("MAPI").GetDefaultFolder(6)
    print(f"Inbox Name: {inbox.Name}")
except Exception as e:
    print(f"Error: {e}")
    print("Trying Dispatch...")
    try:
        outlook = win32com.client.Dispatch("Outlook.Application")
        print("Dispatched new Outlook instance.")
    except Exception as e2:
        print(f"Dispatch Error: {e2}")
