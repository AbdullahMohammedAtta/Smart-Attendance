import gspread
from oauth2client.service_account import ServiceAccountCredentials

class SheetStorage:
    def __init__(self):
        scope = [
            "https://spreadsheets.google.com/feeds",
            "https://www.googleapis.com/auth/drive"
        ]

        creds = ServiceAccountCredentials.from_json_keyfile_name("credentials.json", scope)
        client = gspread.authorize(creds)
        self.sheet = client.open("Attendance").sheet1

    def save(self, name, date, time, status):
        try:
            self.sheet.append_row([name, date, time, status])
        except:
            pass