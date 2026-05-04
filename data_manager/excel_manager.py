import os
import json
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.drawing.image import Image as OpenpyxlImage
from PIL import Image as PILImage

class ExcelDirectoryManager:
    def __init__(self):
        self.base_path = os.path.join("data", "known_faces")
        self.export_path = "Employee_Directory.xlsx"

    def generate_directory(self):
        wb = Workbook()
        ws = wb.active
        ws.title = "Employee Directory"
        
        # Set sheet to Left-to-Right (standard for English)
        ws.sheet_view.rightToLeft = False

        # ================= Header Formatting =================
        headers = ["Photo", "Name", "Job Title"]
        ws.append(headers)

        header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=14)
        center_align = Alignment(horizontal="center", vertical="center")
        thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), 
                             top=Side(style='thin'), bottom=Side(style='thin'))

        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = center_align
            cell.border = thin_border

        # Column widths
        ws.column_dimensions['A'].width = 18  # Photo column width
        ws.column_dimensions['B'].width = 35  # Name column width
        ws.column_dimensions['C'].width = 35  # Job Title column width
        ws.row_dimensions[1].height = 35      # Header row height

        # ================= Fetch Data and Images =================
        row_idx = 2
        temp_images = [] # Store temporary image paths to delete after saving

        for folder in os.listdir(self.base_path):
            person_path = os.path.join(self.base_path, folder)
            if not os.path.isdir(person_path):
                continue

            # Read info.json file
            name = folder
            job = "Not Specified"
            meta_path = os.path.join(person_path, "info.json")
            if os.path.exists(meta_path):
                try:
                    with open(meta_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        name = data.get("name", folder)
                        job = data.get("job", "Not Specified")
                except Exception:
                    pass

            # Find the first image for the person
            img_path = None
            for file in os.listdir(person_path):
                if file.lower().endswith(('.png', '.jpg', '.jpeg')):
                    img_path = os.path.join(person_path, file)
                    break

            ws.row_dimensions[row_idx].height = 90  # Row height to fit the image

            # Insert image
            if img_path:
                try:
                    # Resize image with Pillow to prevent blowing up Excel file size and make it square
                    pil_img = PILImage.open(img_path)
                    pil_img.thumbnail((90, 90)) 
                    temp_img_path = os.path.join(person_path, f"temp_{row_idx}.png")
                    pil_img.save(temp_img_path)
                    temp_images.append(temp_img_path)

                    xl_img = OpenpyxlImage(temp_img_path)
                    # Set image anchor to Column A
                    xl_img.anchor = f"A{row_idx}"
                    ws.add_image(xl_img)
                except Exception as e:
                    print(f"Error loading image for {name}: {e}")

            # Insert text and formatting
            cell_b = ws.cell(row=row_idx, column=2, value=name)
            cell_c = ws.cell(row=row_idx, column=3, value=job)

            # Cell formatting
            for cell in [ws.cell(row=row_idx, column=1), cell_b, cell_c]:
                cell.alignment = center_align
                cell.border = thin_border
                cell.font = Font(size=12, bold=True)

            row_idx += 1

        # ================= Save File and Cleanup =================
        wb.save(self.export_path)
        print(f"✅ Excel Directory Saved Successfully at {self.export_path}")

        # Delete temporary thumbnail images after saving Excel
        for temp_img in temp_images:
            if os.path.exists(temp_img):
                os.remove(temp_img)