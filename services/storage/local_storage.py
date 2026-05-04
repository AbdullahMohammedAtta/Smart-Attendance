import os
from datetime import datetime
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

class LocalAttendanceManager:
    def __init__(self):
        self.file_path = "Attendance_Log.xlsx"
        self._initialize_excel()

    def _initialize_excel(self):
        """Creates the Excel file with headers if it doesn't exist"""
        if not os.path.exists(self.file_path):
            wb = Workbook()
            ws = wb.active
            ws.title = "Attendance Logs"
            
            # Define Headers
            headers = ["Name", "Job Title", "Date", "Time", "Status"]
            ws.append(headers)
            
            # Formatting Headers
            header_fill = PatternFill(start_color="2E7D32", end_color="2E7D32", fill_type="solid")
            header_font = Font(color="FFFFFF", bold=True, size=12)
            center_align = Alignment(horizontal="center", vertical="center")
            
            for col_num, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col_num)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = center_align
            
            # Set Column Widths
            ws.column_dimensions['A'].width = 25 # Name
            ws.column_dimensions['B'].width = 25 # Job Title
            ws.column_dimensions['C'].width = 15 # Date
            ws.column_dimensions['D'].width = 15 # Time
            ws.column_dimensions['E'].width = 15 # Status
            
            wb.save(self.file_path)

    def log_attendance(self, name, job_title, status):
        """Appends a new attendance record to the Excel file"""
        try:
            wb = load_workbook(self.file_path)
            ws = wb.active
            
            now = datetime.now()
            date_str = now.strftime("%Y-%m-%d")
            time_str = now.strftime("%H:%M:%S")
            
            # Status styling
            status_color = "C6EFCE" if status.upper() == "ENTRY" else "FFC7CE"
            status_fill = PatternFill(start_color=status_color, end_color=status_color, fill_type="solid")
            
            # Append Data
            new_row = [name, job_title, date_str, time_str, status.upper()]
            ws.append(new_row)
            
            # Apply formatting to the last row
            last_row = ws.max_row
            center_align = Alignment(horizontal="center", vertical="center")
            thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), 
                                 top=Side(style='thin'), bottom=Side(style='thin'))
            
            for col in range(1, 6):
                cell = ws.cell(row=last_row, column=col)
                cell.alignment = center_align
                cell.border = thin_border
                if col == 5: # Status Column
                    cell.fill = status_fill
                    cell.font = Font(bold=True)

            wb.save(self.file_path)
            return True
        except Exception as e:
            print(f"Error logging to local Excel: {e}")
            return False