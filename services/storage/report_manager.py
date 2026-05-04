import os
from datetime import datetime
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

class AttendanceReportManager:
    def __init__(self):
        self.log_file = "Attendance_Log.xlsx"
        self.report_file = "Monthly_Hours_Summary.xlsx"

    def generate_hours_report(self):
        if not os.path.exists(self.log_file):
            return False, "Attendance log file not found."

        try:
            wb_log = load_workbook(self.log_file)
            ws_log = wb_log.active
            
            # Dictionary to store data grouped by Month: 
            # { "YYYY-MM": { "Name": { "Date": total_seconds } } }
            monthly_data = {}
            person_jobs = {} 

            # 1. Read Logs and Group by Month, Person, and Date
            rows = list(ws_log.iter_rows(min_row=2, values_only=True))
            temp_records = {} # {PersonName: Last_Entry_Time}

            for name, job, date, time_str, status in rows:
                if not name: continue
                person_jobs[name] = job
                
                # Extract the month (e.g., "2026-04" from "2026-04-28")
                month_key = date[:7] 
                
                # Initialize nested dictionaries if they don't exist
                if month_key not in monthly_data:
                    monthly_data[month_key] = {}
                if name not in monthly_data[month_key]:
                    monthly_data[month_key][name] = {}
                if date not in monthly_data[month_key][name]:
                    monthly_data[month_key][name][date] = 0
                
                current_time = datetime.strptime(f"{date} {time_str}", "%Y-%m-%d %H:%M:%S")

                if status == "ENTRY":
                    temp_records[name] = current_time
                elif status == "EXIT" and name in temp_records:
                    entry_time = temp_records.pop(name)
                    duration = (current_time - entry_time).total_seconds()
                    monthly_data[month_key][name][date] += duration

            # 2. Create the Summary Report with multiple Sheets (Tabs)
            wb_report = Workbook()
            wb_report.remove(wb_report.active) # Remove default empty sheet

            # Create a separate tab for each month
            for month_key in sorted(monthly_data.keys()):
                ws_report = wb_report.create_sheet(title=month_key)
                
                month_attendance = monthly_data[month_key]
                
                # Get all unique dates in this specific month
                all_dates_in_month = sorted(list(set(d for person in month_attendance.values() for d in person.keys())))
                
                headers = ["Employee Name", "Job Title"] + all_dates_in_month + ["Total Month Hours"]
                ws_report.append(headers)

                # Style Headers
                header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
                header_font = Font(color="FFFFFF", bold=True)
                thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), 
                                     top=Side(style='thin'), bottom=Side(style='thin'))

                for col_num in range(1, len(headers) + 1):
                    cell = ws_report.cell(row=1, column=col_num)
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.border = thin_border
                    cell.alignment = Alignment(horizontal="center", vertical="center")

                # Set initial column widths
                ws_report.column_dimensions['A'].width = 25
                ws_report.column_dimensions['B'].width = 25
                ws_report.column_dimensions['C'].width = 35
                ws_report.column_dimensions['D'].width = 35

                # 3. Fill Rows for this month
                for name in sorted(month_attendance.keys()):
                    job = person_jobs.get(name, "Not Specified")
                    row = [name, job]
                    total_month_seconds = 0
                    
                    for date in all_dates_in_month:
                        seconds = month_attendance[name].get(date, 0)
                        total_month_seconds += seconds
                        hours = seconds / 3600
                        row.append(round(hours, 2) if hours > 0 else "-")
                    
                    # Total hours for the month
                    row.append(round(total_month_seconds / 3600, 2))
                    ws_report.append(row)
                    
                    # Apply center alignment to the row
                    for col_num in range(1, len(row) + 1):
                        ws_report.cell(row=ws_report.max_row, column=col_num).alignment = Alignment(horizontal="center")

            # Save the Report
            wb_report.save(self.report_file)
            return True, self.report_file

        except Exception as e:
            return False, str(e)