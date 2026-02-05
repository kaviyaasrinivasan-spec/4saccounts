import win32com.client
import pythoncom

def test():
    pythoncom.CoInitialize()
    try:
        print("Attempting DispatchEx...")
        outlook = win32com.client.DispatchEx("Outlook.Application")
        print("Success!")
        ns = outlook.GetNamespace("MAPI")
        print(f"Current User: {ns.CurrentUser}")
    except Exception as e:
        print(f"Failed: {e}")

if __name__ == "__main__":
    test()
