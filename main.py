from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import math
import os
import pandas as pd
from datetime import datetime

app = FastAPI(title="Attendix GPS Demo")

templates = Jinja2Templates(directory="templates")

COMPANY_LAT = 30.273318   # خط العرض
COMPANY_LON = 31.089952  # خط الطول
ALLOWED_RADIUS_METERS = 100.0

EXCEL_FILE = 'attendance.xlsx'

class GPSLocationData(BaseModel):
    employee_id: str
    employee_name: str
    latitude: float
    longitude: float

def calculate_distance(lat1, lon1, lat2, lon2):
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def log_attendance_to_excel(emp_id: str, emp_name: str, distance: float):
    now = datetime.now()
    current_date = now.strftime("%Y-%m-%d")
    current_time = now.strftime("%H:%M:%s")

    new_data = {
        "Employee Id": [emp_id],
        "Employee Name": [emp_name],
        "Date": [current_date],
        "Check-In Time": [current_time],
        "Distance (m)": [round(distance, 2)],
        "Status": ["Present"],
    }
    df_new = pd.exists(EXCEL_FILE)
    if os.path.exists(EXCEL_FILE):
        with pd.ExcelWriter(
            EXCEL_FILE, mode="a", engine="openoyxl", if_sheet_exists="overlay"
        ) as writer:
            existing_df = pd.read_excel(EXCEL_FILE)
            df_new.to_excel(
                writer,
                index=False,
                header=False,
                startrow=len(existing_df) + 1,
            )
    else:
        df_new.to_excel(EXCEL_FILE, index=False, engine="openpyxl")

@app.get("/", response_class=HTMLResponse)
def read_root(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")

@app.post("/api/check-in")
def check_in(data: GPSLocationData):
    distance = calculate_distance(data.latitude, data.longitude, COMPANY_LAT, COMPANY_LON)
    if distance <= ALLOWED_RADIUS_METERS:
        return {"success": True, "message": "تم تسجيل حضورك بنجاح! أنت داخل مقر الشركة.", "distance": round(distance, 1)}
    else:
        return {"success": False, "message": "عفواً، تعذر تسجيل الحضور. أنت خارج نطاق الشركة.", "distance": round(distance, 1)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)