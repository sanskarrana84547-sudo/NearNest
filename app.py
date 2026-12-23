import streamlit as st
import sqlite3
import json
import uuid
import hashlib
import base64
import io
import re
import random
import smtplib
import urllib.parse
from email.message import EmailMessage
from datetime import date, datetime
import pandas as pd
import requests
from typing import List, Dict, Optional

try:
    from PIL import Image, ImageOps
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# ==================== PAGE CONFIG ====================
st.set_page_config(
    page_title="NearNest – Stays, Mess & Local Services",
    page_icon="🏡",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def get_secret(key: str, default: str) -> str:
    try:
        return str(st.secrets.get(key, default))
    except Exception:
        return default


DB_NAME = "near_nest.db"
ADMIN_PASSWORD = get_secret("ADMIN_PASSWORD", "admin123")
PLATFORM_UPI_ID = get_secret("PLATFORM_UPI_ID", "nearnest.india@okicici")
SENDER_GMAIL = get_secret("SENDER_GMAIL", "your_nearnest_email@gmail.com")
SENDER_APP_PASSWORD = get_secret("SENDER_APP_PASSWORD", "")
BREVO_API_KEY = get_secret("BREVO_API_KEY", "")

SUPPORT_WHATSAPP_NUMBER = "+91 7644829851"
SUPPORT_WHATSAPP_DIGITS = "917644829851"
SUPPORT_EMAIL = "ethosweb6@gmail.com"

COINS_REWARD_TARGET = 10000
COINS_REWARD_DISCOUNT_PCT = 15
REFERRER_BONUS_COINS = 1500
REFEREE_WELCOME_COINS = 100

DEFAULT_AVATAR = "https://cdn-icons-png.flaticon.com/512/3135/3135715.png"
PRESET_AVATARS = {
    "Classic": DEFAULT_AVATAR,
    "Student M": "https://cdn-icons-png.flaticon.com/512/4140/4140048.png",
    "Student F": "https://cdn-icons-png.flaticon.com/512/4140/4140047.png",
    "Owner": "https://cdn-icons-png.flaticon.com/512/3135/3135768.png",
    "Coach": "https://cdn-icons-png.flaticon.com/512/4140/4140037.png",
}

PROMO_CODES = {
    "FIRST10": {"type": "percent", "value": 10, "desc": "10% extra off for first-time users"},
    "STUDENT500": {"type": "flat", "value": 500, "desc": "Flat ₹500 off on Hostels, PGs & Mess"},
    "VIP20": {"type": "percent", "value": 20, "desc": "20% off on Hotels, Dining, Clubs & Gyms"},
}

CATEGORY_META = {
    "All Categories": ("✨", "All"),
    "Room": ("🛏️", "Rooms"),
    "Flat": ("🏢", "Flats"),
    "Girls Hostel": ("👩‍🎓", "Girls"),
    "Boys Hostel": ("👨‍🎓", "Boys"),
    "PG": ("🏠", "PGs"),
    "Tiffin & Mess": ("🍱", "Tiffin"),
    "Gym & Fitness": ("🏋️", "Gym"),
    "Bike & Scooty Rental": ("🛵", "Bikes"),
    "Home Repair": ("🔧", "Repair"),
    "Water Jar & Gas": ("💧", "Water"),
    "Shifting & Packers": ("📦", "Shifting"),
    "Laundry & Dry Clean": ("🧺", "Laundry"),
    "Library & Co-Working": ("📚", "Library"),
    "Hotel": ("🏨", "Hotels"),
    "Restaurant": ("🍽️", "Dining"),
    "Cafe & Bakery": ("☕", "Cafes"),
    "Club": ("🎉", "Clubs"),
}
CATEGORIES = list(CATEGORY_META.keys())
FOOD_MENU_CATEGORIES = ["Tiffin & Mess", "Girls Hostel", "Boys Hostel", "PG", "Restaurant", "Cafe & Bakery"]

OWNER_SPECIALTY_OPTIONS = {
    "Room": ["Single Independent Rooms", "Shared Rooms", "Family Rooms", "Student Rooms"],
    "Flat": ["1 BHK / 2 BHK / 3 BHK", "Furnished Flats", "Semi-Furnished Flats", "Bachelor Friendly"],
    "Girls Hostel": ["Pure Veg Girls Hostel", "Veg & Non-Veg Girls Hostel", "AC & Non-AC Girls Hostel"],
    "Boys Hostel": ["Pure Veg Boys Hostel", "Veg & Non-Veg Boys Hostel", "AC & Non-AC Boys Hostel"],
    "PG": ["Co-Living PG (Boys & Girls)", "Executive Working PG", "Student PG with Meals"],
    "Hotel": ["Luxury & Heritage Hotel", "Budget Business Hotel", "Boutique Stay & Banquet"],
    "Restaurant": ["Pure Veg Family Restaurant", "Multi-Cuisine (Veg & Non-Veg)", "North Indian & Tandoor"],
    "Tiffin & Mess": ["Pure Veg Home Tiffin", "Veg & Non-Veg Tiffin", "Jain / Diet Tiffin"],
    "Cafe & Bakery": ["Artisan Coffee & Snacks", "Custom Cakes & Bakery", "Work-Friendly Cafe"],
    "Club": ["Rooftop Lounge & DJ", "Nightclub & Bar", "Live Music & Fine Dine"],
    "Gym & Fitness": ["Unisex Gym & Cardio", "Strength & Bodybuilding", "CrossFit, Zumba & Yoga"],
    "Laundry & Dry Clean": ["Wash & Steam Iron", "Dry Cleaning & Shoe Spa", "Monthly Hostel Laundry"],
    "Library & Co-Working": ["24x7 Silent Study Library", "AC Co-Working Space", "Exam Prep Reading Hall"],
    "Bike & Scooty Rental": ["Gearless Scooters (Activa/Jupiter)", "Motorcycles & Royal Enfield", "Electric Scooters (EV)"],
    "Home Repair": ["Electrician & Wiring", "Plumber & Water Fitting", "AC, Geyser & RO Technician"],
    "Water Jar & Gas": ["20L Chilled RO Water Jar", "5kg & 14kg Gas Cylinders", "Both Water & Gas Supply"],
    "Shifting & Packers": ["Mini Tempo / Tata Ace", "Hostel & PG Shifting", "Full House Packers & Movers"],
}

DEFAULT_WEEKLY_MENU = {
    "Monday": "Aloo Paratha & Curd | Dal Tadka, Rice, Roti, Mixed Veg",
    "Tuesday": "Poha & Tea | Rajma Chawal, Roti, Jeera Aloo",
    "Wednesday": "Idli Sambar | Kadhai Paneer / Egg Curry, Roti, Pulao",
    "Thursday": "Sandwich / Omelette | Chole, Rice, Roti, Bhindi",
    "Friday": "Upma / Poori Sabzi | Dal Makhani, Jeera Rice, Roti, Raita",
    "Saturday": "Chana Masala | Khichdi / Veg Biryani, Papad, Chutney",
}

CATEGORY_TEMPLATES = {
    "Room": {"name_ph": "e.g. Shanti Niketan Single Room", "price": 4500, "unit": "per month", "deposit": 2000, "delivery": False, "slots": 4, "included": "Single Bed, Mattress, Study Table, Fan, Water Included", "amenities": "Independent Entry, Attached Washroom, Wi-Fi, Power Backup, RO Water", "extra_label": "Room Type & Entry Timing", "extra_default": "Single Independent Room | 24x7 Entry", "pay_note": "Confirm room availability on WhatsApp before paying 50% advance via UPI.", "variants_default": "Single Non-AC Room: 4500\nSingle AC Room: 6500\nShared Room (Per Bed): 2800"},
    "Flat": {"name_ph": "e.g. Green Park 2 BHK Furnished Flat", "price": 16000, "unit": "per month", "deposit": 30000, "delivery": False, "slots": 2, "included": "2 Bedrooms, Modular Kitchen, Wardrobes, Geysers", "amenities": "Gated Society, Lift, Covered Parking, 24x7 Security", "extra_label": "BHK & Preferred Tenants", "extra_default": "2 BHK Semi-Furnished | Students & Families Welcome", "pay_note": "Confirm dates on WhatsApp before sending 50% token advance.", "variants_default": "1 BHK Semi-Furnished: 11000\n2 BHK Semi-Furnished: 16000\n2 BHK Fully Furnished: 22000"},
    "Girls Hostel": {"name_ph": "e.g. Royal Heritage Girls Hostel", "price": 6000, "unit": "per month", "deposit": 3000, "delivery": False, "slots": 5, "included": "Bed, Mattress, Almirah, 3 Daily Meals, Wi-Fi", "amenities": "Female Warden, 24x7 CCTV, Biometric Entry, RO Water", "extra_label": "Sharing Type & Gate Timing", "extra_default": "2-Seater & 3-Seater AC/Non-AC | Gate Timing: 9:30 PM", "pay_note": "Confirm bed availability with warden on WhatsApp before paying 50% advance.", "variants_default": "3-Seater Cooler Room: 5500\n2-Seater Cooler Room: 6000\n2-Seater AC Room: 7800\n1-Seater AC Room: 9500"},
    "Boys Hostel": {"name_ph": "e.g. Scholars Pride Boys Hostel", "price": 5800, "unit": "per month", "deposit": 2500, "delivery": False, "slots": 6, "included": "Bed, Study Desk, 3 Daily Meals, Housekeeping, Wi-Fi", "amenities": "High-Speed Wi-Fi, Bike Parking, CCTV, RO Water", "extra_label": "Sharing Type & Gate Timing", "extra_default": "1-Seater & 2-Seater | Gate Timing: 10:30 PM", "pay_note": "Confirm bed availability on WhatsApp before paying 50% advance.", "variants_default": "3-Seater Standard: 5000\n2-Seater Cooler: 5800\n2-Seater AC: 7200\n1-Seater AC: 8500"},
    "PG": {"name_ph": "e.g. Executive Comfort Co-Living PG", "price": 8000, "unit": "per month", "deposit": 4000, "delivery": False, "slots": 4, "included": "AC Room, Breakfast & Dinner, Weekly Laundry, Wi-Fi", "amenities": "AC Rooms, Washing Machine, Smart TV, Parking, CCTV", "extra_label": "Sharing Type & Access", "extra_default": "Single / Twin Sharing | 24x7 Biometric Access", "pay_note": "Message owner on WhatsApp before paying 50% advance.", "variants_default": "Twin Sharing AC: 8000\nSingle Studio AC: 11500"},
    "Hotel": {"name_ph": "e.g. Hotel Grand Palace & Residency", "price": 3200, "unit": "per night", "deposit": 0, "delivery": False, "slots": 8, "included": "Deluxe AC Room, Complimentary Breakfast, Wi-Fi", "amenities": "24x7 Room Service, Valet Parking, Restaurant, Lift", "extra_label": "Check-in & Check-out Policy", "extra_default": "Check-in: 12:00 PM | Check-out: 11:00 AM", "pay_note": "Pay 50% advance via UPI to lock tariff.", "variants_default": "Standard AC Room: 2400\nDeluxe AC + Breakfast: 3200\nExecutive Suite: 5000"},
    "Restaurant": {"name_ph": "e.g. Spice Garden Family Restaurant", "price": 800, "unit": "for 2", "deposit": 0, "delivery": True, "slots": 15, "included": "Reserved Family Table or 30-Min Hot Food Delivery", "amenities": "AC Dining Hall, Online Delivery, Pure Veg & Non-Veg", "extra_label": "Cuisine & Opening Hours", "extra_default": "North Indian, Chinese & Tandoor | Open: 11 AM - 11 PM", "pay_note": "Pay 50% advance via UPI to confirm your table or delivery.", "variants_default": "Combo for 2: 800\nFamily Feast for 4: 1500"},
    "Tiffin & Mess": {"name_ph": "e.g. Homestyle Fresh Tiffin Service", "price": 2800, "unit": "per month", "deposit": 0, "delivery": True, "slots": 20, "included": "4 Butter Roti, Dal, Rice, Seasonal Sabzi, Salad & Sunday Special", "amenities": "Doorstep Delivery, Pure Veg Option, Hygienic Kitchen", "extra_label": "Delivery Timings & Trial Meal", "extra_default": "Lunch: 12:30 PM | Dinner: 8:00 PM | ₹90 Trial Available", "pay_note": "Confirm delivery area & meal preference on WhatsApp.", "variants_default": "Lunch + Dinner Monthly: 2800\nOnly Lunch Monthly: 1600\nOnly Dinner Monthly: 1600\n1-Time Trial Meal: 90"},
    "Cafe & Bakery": {"name_ph": "e.g. The Brew & Roast Artisan Cafe", "price": 500, "unit": "for 2", "deposit": 0, "delivery": True, "slots": 12, "included": "2 Specialty Coffees + 1 Fresh Pizza + Garlic Bread", "amenities": "Cake & Food Delivery, Free Work Wi-Fi, Outdoor Seating", "extra_label": "Specialty & Timings", "extra_default": "Fresh Custom Cakes & Coffee | Open: 9 AM - 11 PM", "pay_note": "Confirm order on WhatsApp and pay 50% advance via UPI.", "variants_default": "Coffee & Pizza Combo: 500\n1/2 kg Custom Cake: 650"},
    "Club": {"name_ph": "e.g. Skyline Rooftop Lounge & Club", "price": 2000, "unit": "couple pass", "deposit": 0, "delivery": False, "slots": 10, "included": "VIP Entry Pass + ₹1500 Redeemable F&B Cover", "amenities": "Live DJ, Rooftop Terrace, VIP Lounge, Valet Parking", "extra_label": "Dress Code & Party Hours", "extra_default": "Smart Casuals | 7:00 PM - 1:30 AM", "pay_note": "Pay 50% advance via UPI to confirm entry.", "variants_default": "Stag Entry Pass: 1200\nCouple Entry + Cover: 2000\nVIP Table (4 Guests): 5500"},
    "Gym & Fitness": {"name_ph": "e.g. IronPulse 24x7 Unisex Gym", "price": 1500, "unit": "per month", "deposit": 0, "delivery": False, "slots": 25, "included": "Cardio & Weight Floor, Free Diet Chart, BMI Check", "amenities": "Certified Trainers, AC Floor, Steam Bath, Locker Room", "extra_label": "Timings & Free Trial", "extra_default": "5:30 AM - 10:30 PM | 1-Day Free Trial Available", "pay_note": "Book a free 1-day trial first or pay 50% advance via UPI.", "variants_default": "1-Month Membership: 1500\n3-Month Transformation Pack: 3900\n6-Month Pro Pack: 6800\n1-Day Free Trial Pass: 0"},
    "Laundry & Dry Clean": {"name_ph": "e.g. QuickWash Express Laundry", "price": 699, "unit": "per month", "deposit": 0, "delivery": True, "slots": 30, "included": "Wash + Fold + Steam Press (40 Clothes/Mo) with Pick-up & Drop", "amenities": "Free Doorstep Pick-up & Delivery, 24-Hour Turnaround", "extra_label": "Turnaround Time", "extra_default": "24-Hour Express Delivery | Free Gate Pick-up", "pay_note": "Share your location on WhatsApp.", "variants_default": "Student Monthly (40 Clothes): 699\nPer-Kg Wash & Fold (5 kg): 350"},
    "Library & Co-Working": {"name_ph": "e.g. Scholar's Nest 24x7 Silent Library", "price": 1200, "unit": "per month", "deposit": 200, "delivery": False, "slots": 9, "included": "Reserved Desk, Light & Socket, Newspapers, Locker", "amenities": "Pin-Drop Silence, 300 Mbps Wi-Fi, AC Hall, Free Tea/Coffee", "extra_label": "Shift Timings", "extra_default": "Open 24x7 | Morning, Evening & Full-Day Shifts", "pay_note": "Confirm shift slot on WhatsApp and pay 50% advance.", "variants_default": "Half-Day Shift (6 Hrs): 750\nFull-Day Reserved Desk: 1200\n24x7 Cabin + Locker: 1600"},
    "Bike & Scooty Rental": {"name_ph": "e.g. RideEasy Scooter & Bike Rentals", "price": 400, "unit": "per day", "deposit": 1000, "delivery": True, "slots": 7, "included": "Well-Maintained Scooter/Bike, 2 ISI Helmets, Doorstep Pick-up", "amenities": "Activa & Royal Enfield, Doorstep Delivery, Zero Hidden Charges", "extra_label": "License & Kilometer Policy", "extra_default": "Original DL + Govt ID Required | 200 km/day limit", "pay_note": "WhatsApp DL photo to check availability.", "variants_default": "Honda Activa / Jupiter (Daily): 400\nRoyal Enfield Classic 350 (Daily): 950\nMonthly Student Pass: 4500"},
    "Home Repair": {"name_ph": "e.g. FixFast Electrician, Plumber & AC Repair", "price": 250, "unit": "per visit", "deposit": 0, "delivery": True, "slots": 10, "included": "On-Site Inspection, Minor Wiring & Tap Fix, 30-Day Warranty", "amenities": "45-Min Doorstep Arrival, Verified Technicians", "extra_label": "Response Time", "extra_default": "45-Min Doorstep Arrival | 30-Day Repair Warranty", "pay_note": "Message issue on WhatsApp.", "variants_default": "Electrician / Plumber Visit: 250\nAC Jet Service & Gas Check: 599\nGeyser / RO Repair: 450"},
    "Water Jar & Gas": {"name_ph": "e.g. PureDrop 20L RO Water Jar & Gas", "price": 45, "unit": "per jar", "deposit": 150, "delivery": True, "slots": 50, "included": "Sealed BIS-Certified 20L RO Water Jar delivered to your door", "amenities": "20-Min Doorstep Delivery, Chilled RO Water, 5kg & 14kg Gas", "extra_label": "Delivery Speed", "extra_default": "20-Min Express Delivery to Room or Flat Floor", "pay_note": "WhatsApp your room/floor number for 20-min delivery.", "variants_default": "Single 20L Chilled RO Jar: 45\nMonthly 15 Jars Card: 600\n5kg Gas Cylinder Refill: 580"},
    "Shifting & Packers": {"name_ph": "e.g. SafeMove Student & Flat Shifting", "price": 1200, "unit": "local shifting", "deposit": 0, "delivery": True, "slots": 5, "included": "Loading, Transport up to 15 km, and Unloading with Helpers", "amenities": "Tata Ace / Mini Tempo, 2 Trained Helpers, Carton Boxes", "extra_label": "Vehicle & Coverage", "extra_default": "Tata Ace / Pickup | Up to 15 km Local Shifting", "pay_note": "Share pick-up & drop points on WhatsApp.", "variants_default": "Hostel / Room Shift (1 Helper): 650\n1-2 BHK Shift (Tempo + 2 Helpers): 1200\nFull Flat Shift + Packing: 2400"},
}


# ==================== HELPERS ====================
def validate_real_email(email: str) -> tuple[bool, str]:
    email = email.strip().lower()
    if not re.match(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", email):
        return False, "Please enter a valid email address (e.g., name@gmail.com)."
    domain = email.split("@")[-1]
    if domain in {"gmail.con", "gmil.com", "gmal.com", "gmail.co", "gmial.com", "yaho.com"}:
        return False, f"'{domain}' looks like a typo. Did you mean '@gmail.com'?"
    return True, "Valid format"


def send_email_message(receiver_email: str, subject: str, body: str) -> tuple[bool, str]:
    sender = SENDER_GMAIL.strip()
    brevo_key = BREVO_API_KEY.strip()
    if brevo_key and sender and sender != "your_nearnest_email@gmail.com":
        try:
            resp = requests.post(
                "https://api.brevo.com/v3/smtp/email",
                headers={"api-key": brevo_key, "Content-Type": "application/json"},
                json={"sender": {"name": "NearNest", "email": sender}, "to": [{"email": receiver_email.strip()}], "subject": subject, "textContent": body},
                timeout=10,
            )
            if resp.status_code in (200, 201, 202):
                return True, "Email sent successfully."
        except Exception:
            pass
    app_pw = SENDER_APP_PASSWORD.replace(" ", "").strip()
    if not sender or sender == "your_nearnest_email@gmail.com" or not app_pw:
        return False, "SMTP_NOT_CONFIGURED"
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"NearNest <{sender}>"
    msg["To"] = receiver_email.strip()
    msg.set_content(body)
    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=10) as smtp:
            smtp.ehlo(); smtp.starttls(); smtp.ehlo()
            smtp.login(sender, app_pw)
            smtp.send_message(msg)
        return True, "Email sent successfully."
    except Exception as err:
        return False, f"SMTP_FALLBACK: {err}"


def send_otp_to_gmail(receiver_email: str, otp_code: str, user_name: str, purpose: str = "Verification") -> tuple[bool, str]:
    ok, _ = send_email_message(
        receiver_email,
        f"{otp_code} is your NearNest {purpose} Code",
        f"Hello {user_name},\n\nYour 6-digit NearNest {purpose.lower()} code is: {otp_code}\n\nRegards,\nTeam NearNest",
    )
    if ok:
        return True, f"✅ 6-digit OTP sent to {receiver_email} (Backup OTP: {otp_code})"
    return True, f"⚡ Instant Verification OTP: {otp_code} — Enter this 6-digit code below."


def send_owner_booking_alert(owner_email: str, owner_name: str, bk: Dict, booking_ref: str) -> None:
    if not owner_email or "@" not in owner_email:
        return
    body = (
        f"Hello {owner_name},\n\nNew booking on NearNest!\nRef: {booking_ref}\n"
        f"Listing: {bk['listing_title']} ({bk['city']})\nCustomer: {bk['customer_name']} ({bk['customer_phone']})\n"
        f"Paid: INR {bk['paid_amount']:,} | Due: INR {bk['remaining_amount']:,}"
    )
    send_email_message(owner_email, f"New NearNest Booking {booking_ref}", body)


def build_whatsapp_booking_slip_url(owner_phone: str, owner_name: str, bk: Dict, booking_ref: str) -> str:
    clean_ph = "".join(ch for ch in (owner_phone or "") if ch.isdigit())
    slip = (
        f"Hello {owner_name}, I just submitted a booking on NearNest!\n\n"
        f"Booking Ref: *{booking_ref}*\nListing: {bk['listing_title']} ({bk['city']})\n"
        f"Plan: {bk.get('selected_variant') or 'Standard'}\nDate: {bk['checkin_date']}\n"
        f"Customer: {bk['customer_name']} ({bk['customer_phone']})\n"
        f"Paid: ₹{bk['paid_amount']:,} | Due: ₹{bk['remaining_amount']:,}\n"
        f"UTR: {bk.get('utr_number') or 'Pay at Venue / Pending'}"
    )
    return f"https://wa.me/{clean_ph}?text={urllib.parse.quote(slip)}"


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def encode_image_file(uploaded_file, max_width: int = 800) -> str:
    raw = uploaded_file.getvalue()
    if PIL_AVAILABLE:
        try:
            img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
            if img.width > max_width:
                img = img.resize((max_width, int(img.height * (max_width / img.width))), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=82, optimize=True)
            return f"data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode('utf-8')}"
        except Exception:
            pass
    return f"data:{uploaded_file.type or 'image/jpeg'};base64,{base64.b64encode(raw).decode('utf-8')}"


def process_framed_avatar(uploaded_file, zoom: float = 1.0, pan_x: int = 0, pan_y: int = 0) -> str:
    raw = uploaded_file.getvalue()
    if PIL_AVAILABLE:
        try:
            img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
            w, h = img.size
            side = int(min(w, h) / max(1.0, zoom))
            cx = (w // 2) + int((pan_x / 50.0) * max(0, (w - side) // 2))
            cy = (h // 2) + int((pan_y / 50.0) * max(0, (h - side) // 2))
            left = max(0, min(w - side, cx - side // 2))
            top = max(0, min(h - side, cy - side // 2))
            cropped = img.crop((left, top, left + side, top + side)).resize((320, 320), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            cropped.save(buf, format="JPEG", quality=88, optimize=True)
            return f"data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode('utf-8')}"
        except Exception:
            pass
    return encode_image_file(uploaded_file, max_width=320)


def parse_variants_text(raw_text: str) -> List[Dict]:
    variants = []
    for line in (raw_text or "").splitlines():
        line = line.strip()
        if ":" in line:
            name_part, price_part = line.rsplit(":", 1)
            digits = "".join(ch for ch in price_part if ch.isdigit())
            if name_part.strip() and digits:
                variants.append({"name": name_part.strip(), "price": int(digits)})
    return variants


def format_variants_text(variants: List[Dict]) -> str:
    return "\n".join(f"{v['name']}: {v['price']}" for v in (variants or []))


def render_dp_studio(current_dp: str, key_prefix: str) -> str:
    dp_src = current_dp or DEFAULT_AVATAR
    c1, c2 = st.columns([1, 2])
    with c1:
        st.markdown(
            f'<div style="text-align:center;padding:8px;background:#F8FAFC;border:1px solid #CBD5E1;border-radius:14px;">'
            f'<img src="{dp_src}" class="dp-studio-preview" />'
            f'<div style="font-size:11px;color:#0F172A;font-weight:700;margin-top:6px;">Live DP Preview</div></div>',
            unsafe_allow_html=True,
        )
    with c2:
        up_file = st.file_uploader("Upload Photo (JPG / PNG)", type=["png", "jpg", "jpeg", "webp"], key=f"{key_prefix}_up")
        if up_file:
            z1, z2, z3 = st.columns(3)
            zoom_v = z1.slider("Zoom", 1.0, 2.5, 1.15, 0.05, key=f"{key_prefix}_zm")
            pan_y = z2.slider("Up / Down", -50, 50, -10, 5, key=f"{key_prefix}_py")
            pan_x = z3.slider("Left / Right", -50, 50, 0, 5, key=f"{key_prefix}_px")
            return process_framed_avatar(up_file, zoom=zoom_v, pan_x=pan_x, pan_y=pan_y)
        av_choice = st.selectbox("Or Choose Ready Avatar", ["Keep Current"] + list(PRESET_AVATARS.keys()), key=f"{key_prefix}_av")
        if av_choice != "Keep Current":
            return PRESET_AVATARS[av_choice]
    return dp_src


# ==================== DATABASE (SUPPORTS 1 GMAIL = 1 CUSTOMER + 1 OWNER) ====================
def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _safe_add_column(conn: sqlite3.Connection, table: str, col_def: str) -> None:
    try:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {col_def}")
    except sqlite3.OperationalError:
        pass


USERS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL, email TEXT NOT NULL, phone TEXT NOT NULL,
    role TEXT NOT NULL, password_hash TEXT NOT NULL, city TEXT DEFAULT 'Phagwara',
    business_category TEXT DEFAULT '', specialty TEXT DEFAULT '', organization_name TEXT DEFAULT '',
    profile_dp TEXT DEFAULT '', bio TEXT DEFAULT '', reward_coins INTEGER DEFAULT 100,
    referral_code TEXT DEFAULT '', referred_by TEXT DEFAULT '', referrals_count INTEGER DEFAULT 0,
    session_token TEXT DEFAULT '', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(email, role)
)
"""


def init_db() -> None:
    with get_connection() as conn:
        # Auto-migrate old users table from UNIQUE(email) -> UNIQUE(email, role) without losing data
        tbl_row = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='users'").fetchone()
        if tbl_row and "UNIQUE(email, role)" not in (tbl_row["sql"] or ""):
            conn.execute("PRAGMA foreign_keys = OFF;")
            old_cols = [r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
            conn.execute("ALTER TABLE users RENAME TO users_legacy_backup;")
            conn.execute(USERS_TABLE_SQL)
            new_cols = [r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
            common = [c for c in old_cols if c in new_cols]
            col_csv = ", ".join(common)
            conn.execute(f"INSERT OR IGNORE INTO users ({col_csv}) SELECT {col_csv} FROM users_legacy_backup;")
            conn.execute("DROP TABLE users_legacy_backup;")
            conn.execute("PRAGMA foreign_keys = ON;")
        else:
            conn.execute(USERS_TABLE_SQL)

        for col in ["session_token TEXT DEFAULT ''", "referral_code TEXT DEFAULT ''", "referred_by TEXT DEFAULT ''", "referrals_count INTEGER DEFAULT 0"]:
            _safe_add_column(conn, "users", col)
        conn.execute("CREATE TABLE IF NOT EXISTS wishlists (id INTEGER PRIMARY KEY AUTOINCREMENT, user_key TEXT NOT NULL, listing_id INTEGER NOT NULL, UNIQUE(user_key, listing_id))")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS listings (
                id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, category TEXT NOT NULL, state TEXT NOT NULL, city TEXT NOT NULL,
                locality TEXT NOT NULL, full_address TEXT NOT NULL, price INTEGER NOT NULL, price_unit TEXT NOT NULL,
                deposit INTEGER DEFAULT 0, allow_discount INTEGER NOT NULL DEFAULT 1, discount_percent INTEGER NOT NULL DEFAULT 0,
                online_delivery INTEGER NOT NULL DEFAULT 0, weekly_menu TEXT DEFAULT '{}', sunday_special TEXT DEFAULT '',
                extra_details TEXT DEFAULT '', variants TEXT DEFAULT '[]', owner_name TEXT NOT NULL, owner_phone TEXT NOT NULL,
                owner_email TEXT NOT NULL, owner_upi TEXT DEFAULT '', payment_instructions TEXT DEFAULT '',
                is_verified INTEGER NOT NULL DEFAULT 1, views_count INTEGER NOT NULL DEFAULT 0, available_slots INTEGER NOT NULL DEFAULT 5,
                video_tour_url TEXT DEFAULT '', latitude REAL NOT NULL, longitude REAL NOT NULL, amenities TEXT NOT NULL,
                whats_included TEXT NOT NULL, photos TEXT NOT NULL, description TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Available'
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT, booking_ref TEXT NOT NULL UNIQUE, listing_id INTEGER NOT NULL,
                listing_title TEXT NOT NULL, city TEXT NOT NULL, selected_variant TEXT DEFAULT 'Standard Plan',
                customer_name TEXT NOT NULL, customer_phone TEXT NOT NULL, customer_email TEXT NOT NULL,
                customer_id_proof TEXT NOT NULL, checkin_date TEXT NOT NULL, guests_count INTEGER NOT NULL,
                promo_used TEXT, discount_amount INTEGER DEFAULT 0, coins_redeemed INTEGER DEFAULT 0,
                payment_plan TEXT NOT NULL, total_amount INTEGER NOT NULL, paid_amount INTEGER NOT NULL,
                remaining_amount INTEGER NOT NULL, payment_method TEXT NOT NULL, utr_number TEXT DEFAULT '',
                payment_screenshot TEXT DEFAULT '', booking_status TEXT NOT NULL DEFAULT 'Pending Verification',
                special_requests TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (listing_id) REFERENCES listings(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute("CREATE TABLE IF NOT EXISTS visits (id INTEGER PRIMARY KEY AUTOINCREMENT, visit_ref TEXT NOT NULL UNIQUE, listing_id INTEGER NOT NULL, listing_title TEXT NOT NULL, city TEXT NOT NULL, visitor_name TEXT NOT NULL, visitor_phone TEXT NOT NULL, visit_type TEXT NOT NULL, visit_date TEXT NOT NULL, visit_slot TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        conn.execute("CREATE TABLE IF NOT EXISTS roommates (id INTEGER PRIMARY KEY AUTOINCREMENT, listing_id INTEGER NOT NULL, listing_title TEXT NOT NULL, city TEXT NOT NULL, seeker_name TEXT NOT NULL, seeker_phone TEXT NOT NULL, occupation TEXT NOT NULL, budget_share INTEGER NOT NULL, preferences TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        conn.execute("CREATE TABLE IF NOT EXISTS reviews (id INTEGER PRIMARY KEY AUTOINCREMENT, listing_id INTEGER NOT NULL, user_name TEXT NOT NULL, rating INTEGER NOT NULL, comment TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        conn.execute("CREATE TABLE IF NOT EXISTS reports (id INTEGER PRIMARY KEY AUTOINCREMENT, listing_id INTEGER NOT NULL, listing_title TEXT NOT NULL, reporter_name TEXT NOT NULL, reason TEXT NOT NULL, details TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'Open', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        conn.commit()
    if count_listings() == 0:
        seed_india_data()


def count_listings() -> int:
    with get_connection() as conn:
        return conn.execute("SELECT COUNT(*) as total FROM listings").fetchone()["total"]


def register_user(full_name: str, email: str, phone: str, role: str, password: str, city: str = "Phagwara", business_category: str = "", specialty: str = "", organization_name: str = "", profile_dp: str = "", bio: str = "") -> tuple[bool, str]:
    try:
        token = uuid.uuid4().hex[:16]
        with get_connection() as conn:
            cur = conn.execute(
                "INSERT INTO users (full_name, email, phone, role, password_hash, city, business_category, specialty, organization_name, profile_dp, bio, reward_coins, session_token) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (full_name.strip(), email.strip().lower(), phone.strip(), role, hash_password(password), city.strip(), business_category, specialty, organization_name.strip(), profile_dp or DEFAULT_AVATAR, bio.strip(), REFEREE_WELCOME_COINS, token),
            )
            new_id = cur.lastrowid
            prefix = "".join(ch for ch in full_name.upper() if ch.isalpha())[:4] or "NEAR"
            conn.execute("UPDATE users SET referral_code = ? WHERE id = ?", (f"NN{prefix}{new_id}8", new_id))
            conn.commit()
        return True, "Account created successfully!"
    except sqlite3.IntegrityError:
        other_role = "Business / Property Owner" if role == "Customer" else "Customer"
        return False, f"This email already has a '{role}' account. Please Log In — or you can create a '{other_role}' account with this Gmail!"


def authenticate_user(email: str, password: str, role: Optional[str] = None) -> Optional[Dict]:
    with get_connection() as conn:
        if role:
            row = conn.execute(
                "SELECT * FROM users WHERE LOWER(email) = ? AND password_hash = ? AND role = ?",
                (email.strip().lower(), hash_password(password), role),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM users WHERE LOWER(email) = ? AND password_hash = ?",
                (email.strip().lower(), hash_password(password)),
            ).fetchone()
        if not row:
            return None
        user = dict(row)
        token = user.get("session_token") or uuid.uuid4().hex[:16]
        conn.execute("UPDATE users SET session_token = ? WHERE id = ?", (token, user["id"]))
        conn.commit()
        user["session_token"] = token
        return user


def get_user_by_email(email: str, role: Optional[str] = None) -> Optional[Dict]:
    with get_connection() as conn:
        if role:
            row = conn.execute("SELECT * FROM users WHERE LOWER(email) = ? AND role = ?", (email.strip().lower(), role)).fetchone()
        else:
            row = conn.execute("SELECT * FROM users WHERE LOWER(email) = ?", (email.strip().lower(),)).fetchone()
        return dict(row) if row else None


def reset_user_password(email: str, new_password: str, role: Optional[str] = None) -> bool:
    with get_connection() as conn:
        if role:
            cur = conn.execute("UPDATE users SET password_hash = ? WHERE LOWER(email) = ? AND role = ?", (hash_password(new_password), email.strip().lower(), role))
        else:
            cur = conn.execute("UPDATE users SET password_hash = ? WHERE LOWER(email) = ?", (hash_password(new_password), email.strip().lower()))
        conn.commit()
        return cur.rowcount > 0


def get_user_by_token(token: str) -> Optional[Dict]:
    if not token:
        return None
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM users WHERE session_token = ?", (token,)).fetchone()
        return dict(row) if row else None


def get_all_owner_dps() -> Dict[str, str]:
    with get_connection() as conn:
        return {r["em"]: (r["profile_dp"] or DEFAULT_AVATAR) for r in conn.execute("SELECT LOWER(email) as em, profile_dp FROM users").fetchall()}


def get_all_rating_stats() -> Dict[int, tuple[float, int]]:
    with get_connection() as conn:
        return {int(r["listing_id"]): (float(r["avg_r"]), int(r["cnt"])) for r in conn.execute("SELECT listing_id, ROUND(AVG(rating), 1) as avg_r, COUNT(*) as cnt FROM reviews GROUP BY listing_id").fetchall()}


def get_wishlist_ids(user_key: str) -> List[int]:
    with get_connection() as conn:
        return [r["listing_id"] for r in conn.execute("SELECT listing_id FROM wishlists WHERE user_key = ?", (user_key,)).fetchall()]


def toggle_wishlist(user_key: str, listing_id: int) -> None:
    with get_connection() as conn:
        existing = conn.execute("SELECT id FROM wishlists WHERE user_key = ? AND listing_id = ?", (user_key, listing_id)).fetchone()
        if existing:
            conn.execute("DELETE FROM wishlists WHERE id = ?", (existing["id"],))
        else:
            conn.execute("INSERT OR IGNORE INTO wishlists (user_key, listing_id) VALUES (?, ?)", (user_key, listing_id))
        conn.commit()


def update_user_dp(user_id: int, dp_data: str) -> None:
    with get_connection() as conn:
        conn.execute("UPDATE users SET profile_dp = ? WHERE id = ?", (dp_data, user_id))
        conn.commit()


def update_user_profile(user_id: int, full_name: str, phone: str, city: str, business_category: str, specialty: str, organization_name: str, bio: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET full_name = ?, phone = ?, city = ?, business_category = ?, specialty = ?, organization_name = ?, bio = ? WHERE id = ?",
            (full_name.strip(), phone.strip(), city.strip(), business_category, specialty, organization_name.strip(), bio.strip(), user_id),
        )
        conn.commit()


def adjust_coins(email: str, delta: int, user_id: Optional[int] = None) -> None:
    with get_connection() as conn:
        if user_id is not None:
            conn.execute("UPDATE users SET reward_coins = MAX(0, reward_coins + ?) WHERE id = ?", (delta, user_id))
        else:
            conn.execute("UPDATE users SET reward_coins = MAX(0, reward_coins + ?) WHERE LOWER(email) = ?", (delta, email.strip().lower()))
        conn.commit()


def get_or_create_referral_code(user: Dict) -> str:
    with get_connection() as conn:
        row = conn.execute("SELECT referral_code FROM users WHERE id = ?", (user["id"],)).fetchone()
        existing = (row["referral_code"] or "").strip().upper() if row else ""
        if existing:
            return existing
        prefix = "".join(ch for ch in (user.get("full_name") or "NN").upper() if ch.isalpha())[:4] or "NEAR"
        code = f"NN{prefix}{user['id']}8"
        conn.execute("UPDATE users SET referral_code = ? WHERE id = ?", (code, user["id"]))
        conn.commit()
        return code


def find_referrer_by_code(ref_code_input: str) -> Optional[Dict]:
    code = (ref_code_input or "").strip().upper()
    if not code:
        return None
    with get_connection() as conn:
        for r in conn.execute("SELECT * FROM users").fetchall():
            rd = dict(r)
            saved_c = (rd.get("referral_code") or "").strip().upper()
            pfx = "".join(ch for ch in (rd.get("full_name") or "NN").upper() if ch.isalpha())[:4] or "NEAR"
            auto_c = f"NN{pfx}{rd['id']}8"
            if code in (saved_c, auto_c):
                return rd
    return None


def apply_referral_reward(ref_code_input: str, new_user_email: str, new_user_role: str = "") -> tuple[bool, str]:
    code = (ref_code_input or "").strip().upper()
    if not code:
        return False, ""
    referrer = find_referrer_by_code(code)
    if not referrer:
        return False, "Referral code not found."
    if referrer["email"].strip().lower() == new_user_email.strip().lower():
        return False, "Self-referral is not allowed."
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET reward_coins = COALESCE(reward_coins, 0) + ?, referrals_count = COALESCE(referrals_count, 0) + 1 WHERE id = ?",
            (REFERRER_BONUS_COINS, referrer["id"]),
        )
        if new_user_role:
            conn.execute(
                "UPDATE users SET reward_coins = COALESCE(reward_coins, 0) + ?, referred_by = ? WHERE LOWER(email) = ? AND role = ?",
                (REFEREE_WELCOME_COINS, code, new_user_email.strip().lower(), new_user_role),
            )
        else:
            conn.execute(
                "UPDATE users SET reward_coins = COALESCE(reward_coins, 0) + ?, referred_by = ? WHERE LOWER(email) = ?",
                (REFEREE_WELCOME_COINS, code, new_user_email.strip().lower()),
            )
        conn.commit()
    return True, referrer["full_name"]


def get_cities() -> List[str]:
    with get_connection() as conn:
        return ["All Cities"] + [r["city"] for r in conn.execute("SELECT DISTINCT city FROM listings ORDER BY city ASC").fetchall()]


def get_states() -> List[str]:
    with get_connection() as conn:
        return ["All States"] + [r["state"] for r in conn.execute("SELECT DISTINCT state FROM listings ORDER BY state ASC").fetchall()]


def seed_india_data() -> None:
    register_user("Sunita Devi", "owner@nearnest.in", "+919835100001", "Business / Property Owner", "owner123", city="Ranchi", business_category="Girls Hostel", specialty="Pure Veg Girls Hostel", organization_name="Royal Heritage Group", profile_dp="https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=300", bio="Safe stays & home-cooked meals in Lalpur, Ranchi.")
    register_user("Coach Vikramjeet", "gym@nearnest.in", "+919811200012", "Business / Property Owner", "gym123", city="New Delhi", business_category="Gym & Fitness", specialty="Unisex Gym & Cardio", organization_name="IronPulse Fitness Studio", profile_dp="https://images.unsplash.com/photo-1534438327276-14e5300c3a48?w=300", bio="Strength & Conditioning Coach | Rajouri Garden.")
    register_user("Ankit Sharma", "customer@nearnest.in", "+919800000001", "Customer", "user123", city="Phagwara", business_category="Customer", specialty="Veg & Non-Veg", organization_name="LPU B.Tech AI & ML", profile_dp="https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300", bio="Looking for clean stays & rides near Law Gate, Phagwara.")

    sample = [
        ("Law Gate Scholars Boys Hostel & PG", "Boys Hostel", "Punjab", "Phagwara", "Law Gate", "Opposite LPU Main Gate, Law Gate, Phagwara", 6200, "per month", 3000, 1, 10, 0, DEFAULT_WEEKLY_MENU, "Chole Bhature + Shahi Paneer & Gulab Jamun", "1-Seater & 2-Seater AC/Cooler", [{"name": "2-Seater Cooler", "price": 6200}, {"name": "2-Seater AC", "price": 7500}], "Harvinder Singh", "+919815500099", "lawgatehostel.pb@gmail.com", "lawgatehostel@okhdfcbank", "Pay 50% advance via UPI.", 1, 48, 4, 31.2536, 75.7037, ["Wi-Fi", "RO Water", "CCTV"], "Bed, Study Desk, 3 Daily Meals", ["https://images.unsplash.com/photo-1595526114035-0d45ed16cfbf?w=800"], "Student-friendly boys hostel at Law Gate."),
        ("Royal Heritage Girls Hostel", "Girls Hostel", "Jharkhand", "Ranchi", "Lalpur", "Circular Road, Lalpur, Ranchi", 6000, "per month", 3000, 1, 10, 0, DEFAULT_WEEKLY_MENU, "Shahi Paneer, Butter Naan & Gulab Jamun", "Female Warden & CCTV", [{"name": "2-Seater Cooler", "price": 6000}, {"name": "2-Seater AC", "price": 7600}], "Sunita Devi", "+919835100001", "owner@nearnest.in", "sunitahostel.ranchi@okicici", "Pay 50% advance via UPI.", 1, 64, 3, 23.3728, 85.3315, ["Wi-Fi", "Female Warden", "RO Water"], "Bed, Almirah, 3 Daily Meals", ["https://images.unsplash.com/photo-1555854877-bab0e564b8d5?w=800"], "Safe and clean girls hostel."),
        ("Homestyle Fresh Tiffin & Mess", "Tiffin & Mess", "Jharkhand", "Ranchi", "Lalpur", "Opposite Hariom Tower, Lalpur, Ranchi", 2800, "per month", 0, 1, 10, 1, DEFAULT_WEEKLY_MENU, "Special Biryani / Paneer Feast", "₹90 Trial Meal Available", [{"name": "Lunch + Dinner", "price": 2800}, {"name": "1-Time Trial", "price": 90}], "Sunita Devi", "+919835100001", "owner@nearnest.in", "sunitatiffin.rnc@okicici", "Pay 50% advance via UPI.", 1, 52, 15, 23.3715, 85.3328, ["Doorstep Delivery", "Pure Veg & Non-Veg"], "4 Butter Roti, Dal, Rice, Sabzi", ["https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=800"], "Hygienic monthly tiffin."),
        ("RideEasy Scooter & Bike Rentals", "Bike & Scooty Rental", "Punjab", "Jalandhar", "Model Town", "Near LPU Highway, Model Town, Jalandhar", 400, "per day", 1000, 1, 15, 1, {}, "", "Original DL Required | 2 Free Helmets", [{"name": "Honda Activa (Daily)", "price": 400}, {"name": "Royal Enfield (Daily)", "price": 950}], "Gurpreet Singh", "+919815500021", "rideeasy.jal@gmail.com", "rideeasy.jal@oksbi", "Pay 50% advance via UPI.", 1, 43, 6, 31.3095, 75.5792, ["Doorstep Delivery", "2 Free Helmets"], "Scooter/Bike + 2 ISI Helmets", ["https://images.unsplash.com/photo-1558981806-ec527fa84c39?w=800"], "Daily & monthly scooter rentals."),
    ]
    with get_connection() as conn:
        for t, cat, st_n, ct, loc, addr, pr, unit, dep, ad, dp, dl, wm, ss, ed, vr, on, op, oe, ou, pi, ver, vw, sl, lat, lng, am, wi, ph, desc in sample:
            cur = conn.execute(
                "INSERT INTO listings (title, category, state, city, locality, full_address, price, price_unit, deposit, allow_discount, discount_percent, online_delivery, weekly_menu, sunday_special, extra_details, variants, owner_name, owner_phone, owner_email, owner_upi, payment_instructions, is_verified, views_count, available_slots, video_tour_url, latitude, longitude, amenities, whats_included, photos, description, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?, ?, ?, ?, ?, 'Available')",
                (t, cat, st_n, ct, loc, addr, pr, unit, dep, ad, dp, dl, json.dumps(wm), ss, ed, json.dumps(vr), on, op, oe, ou, pi, ver, vw, sl, lat, lng, json.dumps(am), wi, json.dumps(ph), desc),
            )
            conn.execute("INSERT INTO reviews (listing_id, user_name, rating, comment) VALUES (?, 'Priya Verma', 5, 'Very clean and responsive!')", (cur.lastrowid,))
        conn.commit()


def add_listing(data: Dict) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO listings (title, category, state, city, locality, full_address, price, price_unit, deposit, allow_discount, discount_percent, online_delivery, weekly_menu, sunday_special, extra_details, variants, owner_name, owner_phone, owner_email, owner_upi, payment_instructions, is_verified, views_count, available_slots, video_tour_url, latitude, longitude, amenities, whats_included, photos, description, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?, ?, ?, ?, ?, ?, ?, 'Available')",
            (data["title"], data["category"], data["state"], data["city"], data["locality"], data["full_address"], data["price"], data["price_unit"], data["deposit"], int(data["allow_discount"]), int(data["discount_percent"]), int(data["online_delivery"]), json.dumps(data.get("weekly_menu", {})), data.get("sunday_special", ""), data.get("extra_details", ""), json.dumps(data.get("variants", [])), data["owner_name"], data["owner_phone"], data["owner_email"], data.get("owner_upi", ""), data.get("payment_instructions", ""), int(data.get("available_slots", 5)), data.get("video_tour_url", ""), float(data["latitude"]), float(data["longitude"]), json.dumps(data["amenities"]), data["whats_included"], json.dumps(data["photos"]), data["description"]),
        )
        conn.commit()
        return cur.lastrowid


def increment_listing_views(listing_id: int) -> None:
    with get_connection() as conn:
        conn.execute("UPDATE listings SET views_count = COALESCE(views_count, 0) + 1 WHERE id = ?", (listing_id,))
        conn.commit()


def adjust_listing_slots(listing_id: int, delta: int) -> None:
    with get_connection() as conn:
        row = conn.execute("SELECT available_slots FROM listings WHERE id = ?", (listing_id,)).fetchone()
        if not row:
            return
        ns = max(0, int(row["available_slots"] or 0) + delta)
        conn.execute("UPDATE listings SET available_slots = ?, status = ? WHERE id = ?", (ns, "Sold Out / Full" if ns == 0 else "Available", listing_id))
        conn.commit()


def update_listing_owner_controls(listing_id: int, new_status: str, new_price: int, allow_discount: bool, discount_percent: int, online_delivery: bool, sunday_special: str = "", latitude: Optional[float] = None, longitude: Optional[float] = None, full_address: Optional[str] = None, owner_upi: Optional[str] = None, payment_instructions: Optional[str] = None, variants: Optional[List[Dict]] = None, available_slots: Optional[int] = None, video_tour_url: Optional[str] = None) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE listings SET status = ?, price = ?, allow_discount = ?, discount_percent = ?, online_delivery = ?, sunday_special = ?, latitude = COALESCE(?, latitude), longitude = COALESCE(?, longitude), full_address = COALESCE(?, full_address), owner_upi = COALESCE(?, owner_upi), payment_instructions = COALESCE(?, payment_instructions), variants = COALESCE(?, variants), available_slots = COALESCE(?, available_slots), video_tour_url = COALESCE(?, video_tour_url) WHERE id = ?",
            (new_status, new_price, 1 if allow_discount else 0, discount_percent if allow_discount else 0, 1 if online_delivery else 0, sunday_special, latitude, longitude, full_address, owner_upi, payment_instructions, json.dumps(variants) if variants is not None else None, available_slots, video_tour_url, listing_id),
        )
        conn.commit()


def set_listing_verified(listing_id: int, is_verified: bool) -> None:
    with get_connection() as conn:
        conn.execute("UPDATE listings SET is_verified = ? WHERE id = ?", (1 if is_verified else 0, listing_id))
        conn.commit()


def delete_listing(listing_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM listings WHERE id = ?", (listing_id,))
        conn.commit()


def _hydrate_listing(r: sqlite3.Row) -> Dict:
    item = dict(r)
    for k, default in [("amenities", []), ("photos", []), ("weekly_menu", {}), ("variants", [])]:
        try:
            item[k] = json.loads(item[k]) if item.get(k) else default
        except Exception:
            item[k] = default
    return item


def get_listing_by_id(listing_id: int) -> Optional[Dict]:
    with get_connection() as conn:
        r = conn.execute("SELECT * FROM listings WHERE id = ?", (listing_id,)).fetchone()
        return _hydrate_listing(r) if r else None


def get_listings(state: str = "All States", city: str = "All Cities", category: str = "All Categories", max_price: Optional[int] = None, search_query: str = "", sort_by: str = "Newest First", owner_email_filter: str = "", only_discounted: bool = False, only_delivery: bool = False, only_verified: bool = False) -> List[Dict]:
    q = "SELECT * FROM listings WHERE 1=1"
    p = []
    if owner_email_filter.strip():
        q += " AND LOWER(owner_email) = ?"; p.append(owner_email_filter.strip().lower())
    if only_discounted:
        q += " AND allow_discount = 1 AND discount_percent > 0"
    if only_delivery:
        q += " AND online_delivery = 1"
    if only_verified:
        q += " AND is_verified = 1"
    if state != "All States":
        q += " AND state = ?"; p.append(state)
    if city != "All Cities":
        q += " AND city = ?"; p.append(city)
    if category != "All Categories":
        q += " AND category = ?"; p.append(category)
    if max_price and max_price > 0:
        q += " AND price <= ?"; p.append(max_price)
    if search_query.strip():
        t = f"%{search_query.strip()}%"
        q += " AND (title LIKE ? OR city LIKE ? OR locality LIKE ? OR category LIKE ?)"; p.extend([t] * 4)
    q += " ORDER BY price ASC" if sort_by == "Price: Low to High" else (" ORDER BY price DESC" if sort_by == "Price: High to Low" else " ORDER BY id DESC")
    with get_connection() as conn:
        return [_hydrate_listing(r) for r in conn.execute(q, p).fetchall()]


def create_booking(booking_data: Dict, owner_email: str = "", owner_name: str = "") -> str:
    ref = f"NN-{uuid.uuid4().hex[:6].upper()}"
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO bookings (booking_ref, listing_id, listing_title, city, selected_variant, customer_name, customer_phone, customer_email, customer_id_proof, checkin_date, guests_count, promo_used, discount_amount, coins_redeemed, payment_plan, total_amount, paid_amount, remaining_amount, payment_method, utr_number, payment_screenshot, booking_status, special_requests) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (ref, booking_data["listing_id"], booking_data["listing_title"], booking_data["city"], booking_data.get("selected_variant", "Standard Plan"), booking_data["customer_name"], booking_data["customer_phone"], booking_data["customer_email"], booking_data["customer_id_proof"], booking_data["checkin_date"], booking_data["guests_count"], booking_data["promo_used"], booking_data["discount_amount"], booking_data.get("coins_redeemed", 0), booking_data["payment_plan"], booking_data["total_amount"], booking_data["paid_amount"], booking_data["remaining_amount"], booking_data["payment_method"], booking_data.get("utr_number", ""), booking_data.get("payment_screenshot", ""), booking_data.get("booking_status", "Pending Verification"), booking_data["special_requests"]),
        )
        conn.commit()
    if booking_data.get("coins_redeemed", 0) > 0:
        adjust_coins(booking_data["customer_email"], -int(booking_data["coins_redeemed"]))
    adjust_coins(booking_data["customer_email"], 50)
    if owner_email:
        send_owner_booking_alert(owner_email, owner_name, booking_data, ref)
    return ref


def update_booking_status(booking_id: int, new_status: str) -> None:
    with get_connection() as conn:
        conn.execute("UPDATE bookings SET booking_status = ? WHERE id = ?", (new_status, booking_id))
        conn.commit()


def get_bookings(phone_or_email: str = "") -> List[Dict]:
    with get_connection() as conn:
        if phone_or_email.strip():
            t = f"%{phone_or_email.strip()}%"
            rows = conn.execute("SELECT b.*, l.owner_phone, l.owner_name FROM bookings b LEFT JOIN listings l ON b.listing_id = l.id WHERE b.customer_phone LIKE ? OR b.customer_email LIKE ? ORDER BY b.id DESC", (t, t)).fetchall()
        else:
            rows = conn.execute("SELECT b.*, l.owner_phone, l.owner_name FROM bookings b LEFT JOIN listings l ON b.listing_id = l.id ORDER BY b.id DESC").fetchall()
        return [dict(r) for r in rows]


def get_owner_bookings(owner_email: str) -> List[Dict]:
    with get_connection() as conn:
        return [dict(r) for r in conn.execute("SELECT b.*, l.category as listing_category FROM bookings b INNER JOIN listings l ON b.listing_id = l.id WHERE LOWER(l.owner_email) = ? ORDER BY b.id DESC", (owner_email.strip().lower(),)).fetchall()]


def get_roommate_posts(city_filter: str = "All Cities") -> List[Dict]:
    with get_connection() as conn:
        if city_filter != "All Cities":
            return [dict(r) for r in conn.execute("SELECT * FROM roommates WHERE city = ? ORDER BY id DESC", (city_filter,)).fetchall()]
        return [dict(r) for r in conn.execute("SELECT * FROM roommates ORDER BY id DESC").fetchall()]


def get_upi_qr_url(amount: int, note_ref: str, upi_id: str = "", payee_name: str = "NearNest India") -> str:
    upi = upi_id.strip() if upi_id and "@" in upi_id else PLATFORM_UPI_ID
    note = f"NearNest {note_ref}"
    uri = f"upi://pay?pa={upi}&pn={urllib.parse.quote(payee_name)}&am={amount}&cu=INR&tn={urllib.parse.quote(note)}"
    return f"https://api.qrserver.com/v1/create-qr-code/?size=210x210&data={urllib.parse.quote(uri)}"


def generate_receipt_text(bk: Dict) -> str:
    return (
        f"NEARNEST OFFICIAL RECEIPT\n"
        f"Ref: {bk['booking_ref']} | Status: {bk.get('booking_status', 'Pending Verification')}\n"
        f"Listing: {bk['listing_title']} ({bk['city']}) - {bk.get('selected_variant') or 'Standard'}\n"
        f"Customer: {bk['customer_name']} ({bk['customer_phone']})\n"
        f"Paid: INR {bk['paid_amount']:,} | Due: INR {bk['remaining_amount']:,}\n"
        f"UTR: {bk.get('utr_number') or 'Pay at Venue / Pending'}\n"
        f"Support: {SUPPORT_WHATSAPP_NUMBER} | {SUPPORT_EMAIL}\n"
    )


def run_smart_assistant(user_query: str, location_hint: str, listings: List[Dict]) -> tuple[str, List[Dict]]:
    q_low = f"{user_query} {location_hint}".lower()
    scored = []
    for item in listings:
        blob = f"{item['title']} {item['category']} {item['city']} {item['locality']} {item['whats_included']}".lower()
        score = sum(2 for w in re.findall(r"[a-z]{3,}", q_low) if w in blob)
        if location_hint.strip() and location_hint.strip().lower() in blob:
            score += 5
        scored.append((score, item))
    scored.sort(key=lambda x: x[0], reverse=True)
    top = [x[1] for x in scored[:6]] if scored else listings[:4]
    return f"Found {len(top)} verified matches.", top


# ==================== INIT STATE ====================
init_db()
defaults = {
    "welcome_dismissed": False, "pending_otp": None, "pending_otp_email": "", "reset_otp": None, "reset_email": "",
    "reset_role": "Customer", "incoming_ref": "", "biz_lat": 31.253600, "biz_lng": 75.703700, "ai_preset_query": "",
    "viewed_ids": set(), "qf_offers": False, "qf_under5k": False, "qf_delivery": False, "qf_verified": False,
    "auth_view": "signup", "su_step": 1, "su_role_val": "Customer", "su_name_val": "", "su_city_val": "Phagwara",
    "su_dp_data": DEFAULT_AVATAR, "su_biz_cat_val": "Boys Hostel", "su_org_val": "", "su_spec_val": "Veg & Non-Veg",
    "wiz_step": 1, "wiz_cat": "Boys Hostel", "wiz_title": "", "wiz_photos": [], "wiz_price": 5800,
    "wiz_unit": "per month", "wiz_deposit": 2500, "wiz_slots": 5,
    "wiz_variants_txt": CATEGORY_TEMPLATES["Boys Hostel"]["variants_default"],
    "wiz_included": CATEGORY_TEMPLATES["Boys Hostel"]["included"],
    "wiz_amenities": CATEGORY_TEMPLATES["Boys Hostel"]["amenities"],
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

qp = st.query_params
current_page = qp.get("page", "home")
if current_page not in ["home", "categories", "orders", "refer", "help", "account", "checkout", "admin"]:
    current_page = "home"
if qp.get("ref", "").strip():
    st.session_state.incoming_ref = qp.get("ref", "").strip().upper()
if qp.get("hero") == "explore":
    st.session_state.welcome_dismissed = True
elif qp.get("hero") == "partner":
    st.session_state.welcome_dismissed = True
    st.session_state.auth_view = "signup"
    st.session_state.su_step = 1
    st.session_state.su_role_val = "Business / Property Owner"

qf_toggle = qp.get("qf", "")
for fk, key in [("off", "qf_offers"), ("u5k", "qf_under5k"), ("del", "qf_delivery"), ("ver", "qf_verified")]:
    if qf_toggle == fk:
        st.session_state[key] = not st.session_state[key]

qf_offers, qf_under5k, qf_delivery, qf_verified = st.session_state.qf_offers, st.session_state.qf_under5k, st.session_state.qf_delivery, st.session_state.qf_verified
selected_cat = qp.get("cat", "All Categories")
if selected_cat not in CATEGORIES:
    selected_cat = "All Categories"
sub_tab, checkout_id_str, session_token = qp.get("sub", ""), qp.get("id", ""), qp.get("s", "")
curr_user = get_user_by_token(session_token) if session_token else None
user_key = f"{curr_user['email']}_{curr_user['role']}" if curr_user else "guest"
wishlist_ids = get_wishlist_ids(user_key)
wish_count = len(wishlist_ids)
coins_display = curr_user["reward_coins"] if curr_user else 100


def make_url(
    page: str,
    cat: Optional[str] = None,
    sub: Optional[str] = None,
    item_id: Optional[int] = None,
    include_session: bool = True,
    extra: Optional[Dict[str, str]] = None,
) -> str:
    params = {"page": page}
    if cat and cat != "All Categories":
        params["cat"] = cat
    if sub:
        params["sub"] = sub
    if item_id is not None:
        params["id"] = str(item_id)
    if include_session and session_token:
        params["s"] = session_token
    if not session_token and st.session_state.get("incoming_ref"):
        params["ref"] = st.session_state.incoming_ref
    if extra:
        params.update(extra)
    return "?" + urllib.parse.urlencode(params)


def toggle_filter_url(fk: str) -> str:
    return make_url("home", cat=selected_cat, extra={"qf": fk})


# ==================== CSS (DARK-MODE SAFE) ====================
st.markdown(
    """
    <style>
        #MainMenu {visibility: hidden;}
        header[data-testid="stHeader"] {background: transparent; height: 0;}
        .stAppDeployButton {display: none;}
        html, body, [class*="css"] {background-color: #0F172A !important; color: #F8FAFC !important;}
        .block-container {padding-top: 0.65rem !important; padding-bottom: 5.8rem !important; max-width: 1020px !important;}
        footer, [data-testid="stFooter"], [data-testid="stStatusWidget"], [data-testid="manage-app-button"], [class*="viewerBadge"], a[href*="streamlit.io"] {
            bottom: 74px !important; right: 8px !important; transform: scale(0.78); z-index: 999990 !important;
        }
        [data-testid="stAlert"], [data-testid="stAlert"] > div {background-color: #FEF3C7 !important; border: 1.5px solid #F59E0B !important; border-radius: 12px !important;}
        [data-testid="stAlert"] p, [data-testid="stAlert"] div {color: #78350F !important; font-weight: 700 !important;}
        [data-testid="stExpander"] details summary {background-color: #1E293B !important; color: #F8FAFC !important; border-radius: 10px !important;}

        .nn-header {background: #1E293B; border: 1px solid #334155; border-radius: 16px; padding: 10px 14px; display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px;}
        .nn-header-left {display: flex; align-items: center; gap: 10px;}
        .nn-avatar-top {width: 38px; height: 38px; border-radius: 50%; object-fit: cover; border: 2px solid #FBBF24;}
        .nn-brand {font-size: 1.15rem; font-weight: 800; color: #FFFFFF !important;}
        .nn-brand span {color: #FBBF24 !important;}
        .nn-subloc {font-size: 11.5px; color: #CBD5E1 !important; font-weight: 600;}
        .nn-header-actions {display: flex; align-items: center; gap: 7px;}
        .nn-icon-btn {background: #334155; color: #F8FAFC !important; text-decoration: none !important; padding: 6px 11px; border-radius: 999px; font-size: 12px; font-weight: 700; border: 1px solid #475569;}
        .nn-icon-btn-dark {background: #FBBF24; color: #0F172A !important; text-decoration: none !important; padding: 7px 14px; border-radius: 999px; font-size: 12px; font-weight: 800;}

        .nn-hero {background: linear-gradient(135deg, #1E293B 0%, #312E81 100%); border-radius: 18px; padding: 18px; margin-bottom: 12px; color: #FFF !important; border: 1px solid rgba(251,191,36,0.45);}
        .nn-hero-kicker {display: inline-block; background: #FBBF24; color: #0F172A !important; font-size: 10.5px; font-weight: 800; padding: 3px 9px; border-radius: 999px;}
        .nn-hero-title {font-size: 1.32rem; font-weight: 800; color: #FFF !important; margin: 6px 0 4px;}
        .nn-hero-sub {font-size: 12.5px; color: #E2E8F0 !important; margin-bottom: 12px;}
        .nn-hero-btns {display: flex; gap: 8px; flex-wrap: wrap;}
        .nn-hero-btn-gold {background: #FBBF24; color: #0F172A !important; text-decoration: none !important; font-weight: 800; font-size: 12.5px; padding: 9px 15px; border-radius: 10px;}
        .nn-hero-btn-ghost {background: rgba(255,255,255,0.12); color: #FFF !important; text-decoration: none !important; font-weight: 700; font-size: 12.5px; padding: 9px 15px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.25);}

        .nn-cat-scroll, .nn-chip-scroll, .nn-subnav {display: flex; gap: 8px; overflow-x: auto; padding-bottom: 8px; scrollbar-width: none;}
        .nn-cat-item {flex: 0 0 auto; text-align: center; text-decoration: none !important; width: 66px;}
        .nn-cat-circle {width: 50px; height: 50px; margin: 0 auto 5px; border-radius: 16px; background: #1E293B; border: 1.5px solid #334155; display: flex; align-items: center; justify-content: center; font-size: 21px;}
        .nn-cat-item.active .nn-cat-circle {background: #FBBF24; border-color: #FBBF24;}
        .nn-cat-label {font-size: 11px; font-weight: 700; color: #E2E8F0 !important;}
        .nn-filter-chip, .nn-sub-pill {flex: 0 0 auto; text-decoration: none !important; font-size: 12px; font-weight: 700; padding: 6px 12px; border-radius: 999px; background: #1E293B; color: #F8FAFC !important; border: 1px solid #334155;}
        .nn-filter-chip.active, .nn-sub-pill.active {background: #FBBF24; color: #0F172A !important; border-color: #FBBF24;}

        .badge-navy {display: inline-block; background: #334155; color: #FFF !important; font-size: 11px; font-weight: 700; padding: 3px 9px; border-radius: 7px;}
        .badge-gold {display: inline-block; background: #FEF3C7; color: #78350F !important; font-size: 11px; font-weight: 700; padding: 3px 9px; border-radius: 7px;}
        .badge-disc, .badge-avail {display: inline-block; background: #DCFCE7; color: #14532D !important; font-size: 11px; font-weight: 800; padding: 3px 9px; border-radius: 7px;}
        .badge-low {display: inline-block; background: #FFEDD5; color: #7C2D12 !important; font-size: 11px; font-weight: 800; padding: 3px 9px; border-radius: 7px;}
        .badge-full {display: inline-block; background: #FEE2E2; color: #7F1D1D !important; font-size: 11px; font-weight: 800; padding: 3px 9px; border-radius: 7px;}
        .badge-verified {display: inline-block; background: #DBEAFE; color: #1E3A8A !important; font-size: 11px; font-weight: 800; padding: 3px 9px; border-radius: 7px;}

        .price-tag {font-size: 1.25rem; font-weight: 800; color: #FFFFFF !important; margin-top: 4px;}
        .half-pay-badge {display: inline-block; background: #DCFCE7; color: #14532D !important; font-size: 11.5px; font-weight: 700; padding: 2px 8px; border-radius: 6px; margin: 3px 0 6px;}
        .included-box {background: #1E293B; border-left: 3px solid #FBBF24; padding: 7px 10px; border-radius: 0 8px 8px 0; font-size: 12px; color: #F8FAFC !important; margin-bottom: 8px;}
        .nn-checkout-btn {display: block; width: 100%; text-align: center; background: #FBBF24; color: #0F172A !important; text-decoration: none !important; font-weight: 800; font-size: 13px; padding: 10px 14px; border-radius: 11px;}
        .nn-back-btn {display: inline-block; background: #1E293B; color: #F8FAFC !important; border: 1px solid #334155; text-decoration: none !important; font-weight: 700; font-size: 12.5px; padding: 7px 14px; border-radius: 10px; margin-bottom: 10px;}

        .nn-cat-grid {display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 16px;}
        .nn-cat-tile {background: #1E293B; border: 1px solid #334155; border-radius: 14px; padding: 14px 8px; text-align: center; text-decoration: none !important;}
        .nn-cat-tile-icon {font-size: 24px; margin-bottom: 5px;}
        .nn-cat-tile-name {font-size: 12px; font-weight: 700; color: #F8FAFC !important;}

        .nn-stepper {display: flex; gap: 6px; margin-bottom: 10px;}
        .nn-step-dot {flex: 1; text-align: center; font-size: 11.5px; font-weight: 700; padding: 7px 6px; border-radius: 9px; background: #1E293B; color: #94A3B8 !important; border: 1px solid #334155;}
        .nn-step-dot.active {background: #FBBF24; color: #0F172A !important; border-color: #FBBF24;}
        .nn-step-dot.done {background: #DCFCE7; color: #14532D !important;}

        .nn-step-card, .nn-step-card * {background: #F8FAFC !important; color: #0F172A !important;}
        .nn-step-card {border: 1px solid #CBD5E1; border-left: 5px solid #F59E0B; padding: 12px 14px; border-radius: 10px; font-size: 13px; margin-bottom: 8px;}
        .nn-warn-card, .nn-warn-card * {background: #FEF2F2 !important; color: #7F1D1D !important;}
        .nn-warn-card {border: 1px solid #FECACA; padding: 13px; border-radius: 12px; font-size: 12.5px; line-height: 1.55; margin-bottom: 10px;}
        .nn-owner-support-card {background: #1E293B; color: #F8FAFC !important; padding: 15px; border-radius: 14px; border: 1px solid #FBBF24; margin-bottom: 10px;}
        .nn-owner-support-card a {color: #FBBF24 !important; font-weight: 700; text-decoration: none;}

        .dp-studio-preview {width: 88px; height: 88px; border-radius: 50%; object-fit: cover; border: 3px solid #FBBF24;}
        .nn-coins-card {background: #FFFBEB; border: 1.5px solid #F59E0B; border-radius: 14px; padding: 12px 14px; margin-bottom: 12px; color: #0F172A !important;}
        .nn-coins-card * {color: #0F172A !important;}
        .nn-coins-bar-bg {width: 100%; height: 9px; background: #FDE68A; border-radius: 999px; overflow: hidden; margin: 8px 0;}
        .nn-coins-bar-fill {height: 100%; background: #0F172A; border-radius: 999px;}

        .nn-bottom-nav {position: fixed; bottom: 0; left: 0; right: 0; height: 62px; background: #0F172A; border-top: 1px solid #334155; display: grid; grid-template-columns: repeat(6, 1fr); align-items: center; z-index: 999999;}
        .nn-nav-item {display: flex; flex-direction: column; align-items: center; justify-content: center; text-decoration: none !important; color: #94A3B8 !important; font-size: 10px; font-weight: 700; gap: 2px;}
        .nn-nav-item span:first-child {font-size: 17px;}
        .nn-nav-item.active {color: #FBBF24 !important; font-weight: 800;}
    </style>
    """,
    unsafe_allow_html=True,
)

# ==================== TOP HEADER ====================
avatar_src = (curr_user.get("profile_dp") or DEFAULT_AVATAR) if curr_user else DEFAULT_AVATAR
greeting_name = f"Hello, {curr_user['full_name'].split()[0]}" if curr_user else "NearNest"
city_lbl = curr_user["city"] if curr_user else "Stays & Local Services"
role_pill = f" • Partner ({curr_user.get('business_category') or 'Owner'})" if (curr_user and curr_user["role"] == "Business / Property Owner") else ""
acc_btn_label = f"🪙 {coins_display:,}" if curr_user else "Log In"
acc_btn_class = "nn-icon-btn" if curr_user else "nn-icon-btn-dark"

st.markdown(
    f'<div class="nn-header"><a href="{make_url("account")}" target="_self" class="nn-header-left" style="text-decoration:none;"><img src="{avatar_src}" class="nn-avatar-top" /><div><div class="nn-brand">{greeting_name}<span>.</span></div><div class="nn-subloc">📍 {city_lbl}{role_pill}</div></div></a><div class="nn-header-actions"><a href="{make_url("refer")}" target="_self" class="nn-icon-btn">🎁 Refer</a><a href="{make_url("help", sub="saved")}" target="_self" class="nn-icon-btn">❤️ {wish_count}</a><a href="{make_url("account")}" target="_self" class="{acc_btn_class}">{acc_btn_label}</a></div></div>',
    unsafe_allow_html=True,
)


def status_pill_html(s: str) -> str:
    return "<span class='badge-avail'>✔ Confirmed</span>" if s == "Confirmed" else ("<span class='badge-full'>✕ Declined</span>" if s == "Declined" else "<span class='badge-gold'>⏳ Pending Verification</span>")


def availability_badge_html(item: Dict) -> str:
    slots = int(item.get("available_slots", 5) or 0)
    if item.get("status", "Available") != "Available" or slots == 0:
        return "<span class='badge-full'>Sold Out</span>"
    return f"<span class='badge-low'>🔥 Only {slots} Left</span>" if slots <= 5 else "<span class='badge-avail'>Available</span>"


def render_coins_milestone_card(coins_balance: int) -> None:
    pct = min(100, int((coins_balance / COINS_REWARD_TARGET) * 100))
    rem = max(0, COINS_REWARD_TARGET - coins_balance)
    st.markdown(
        f'<div class="nn-coins-card"><div style="display:flex;justify-content:space-between;"><b>🪙 NearNest Reward Wallet</b><b>{coins_balance:,} / {COINS_REWARD_TARGET:,} Coins</b></div><div class="nn-coins-bar-bg"><div class="nn-coins-bar-fill" style="width:{max(pct, 3)}%;"></div></div><div style="font-size:12px;">Collect <b>{rem:,} more coins</b> for <b>{COINS_REWARD_DISCOUNT_PCT}% OFF Coupon</b> (+1,500/Refer • +50/Booking • +25/Review)</div></div>',
        unsafe_allow_html=True,
    )


def render_front_card(item: Dict, prefix: str = "main") -> None:
    with st.container(border=True):
        col_img, col_info = st.columns([1.1, 2.0])
        with col_img:
            if item["photos"]:
                st.image(item["photos"][0], use_container_width=True)
            in_wish = item["id"] in wishlist_ids
            if st.button("❤️ Saved" if in_wish else "🤍 Save", key=f"wish_{prefix}_{item['id']}", use_container_width=True):
                toggle_wishlist(user_key, item["id"])
                st.rerun()
        with col_info:
            disc_pct = int(item.get("discount_percent", 0))
            allow_disc = bool(item.get("allow_discount", 0))
            third_badge = f"<span class='badge-disc'>{disc_pct}% OFF</span>" if (allow_disc and disc_pct > 0 and item.get("status") == "Available") else availability_badge_html(item)
            st.markdown(f"<span class='badge-navy'>{item['category']}</span> <span class='badge-gold'>📍 {item['locality']}, {item['city']}</span> {third_badge}", unsafe_allow_html=True)
            st.markdown(f"#### {item['title']}")
            eff = item["price"] - int((item["price"] * disc_pct) / 100) if (allow_disc and disc_pct > 0) else item["price"]
            st.markdown(f"<div class='price-tag'>₹{eff:,} <span style='font-size:12px;color:#CBD5E1;'>({item['price_unit']})</span></div><div class='half-pay-badge'>50% Advance: ₹{eff // 2:,} Now</div>", unsafe_allow_html=True)
            st.markdown(f"<div class='included-box'><b>Included:</b> {item['whats_included']}</div>", unsafe_allow_html=True)
            st.markdown(f'<a href="{make_url("checkout", item_id=item["id"])}" target="_self" class="nn-checkout-btn">View Details & Book (₹{eff // 2:,} Adv) →</a>', unsafe_allow_html=True)


def render_checkout_page(item: Dict) -> None:
    if item["id"] not in st.session_state.viewed_ids:
        increment_listing_views(item["id"])
        st.session_state.viewed_ids.add(item["id"])
    st.markdown(f'<a href="{make_url("home")}" target="_self" class="nn-back-btn">← Back to Home</a>', unsafe_allow_html=True)
    owner_upi = (item.get("owner_upi") or "").strip() or PLATFORM_UPI_ID
    clean_phone = "".join(ch for ch in item["owner_phone"] if ch.isdigit())
    variants = item.get("variants") or [{"name": f"Standard ({item['price_unit']})", "price": int(item["price"])}]
    idx = st.selectbox("Select Plan", list(range(len(variants))), format_func=lambda i: f"{variants[i]['name']} — ₹{int(variants[i]['price']):,}", key=f"var_{item['id']}")
    v_name, base_p = variants[idx]["name"], int(variants[idx]["price"])
    half_p = base_p // 2

    st.markdown(f"### {item['title']}  •  ₹{base_p:,}")
    c1, c2 = st.columns([1.2, 1.8])
    with c1:
        if item["photos"]:
            st.image(item["photos"][0], use_container_width=True)
        if half_p > 0:
            st.image(get_upi_qr_url(half_p, f"ADV-{item['id']}", owner_upi, item["owner_name"]), caption=f"Scan UPI QR: ₹{half_p:,}")
    with c2:
        st.write(f"**Address:** {item['full_address']}")
        st.write(f"**Included:** {item['whats_included']}")
        st.write(f"**Direct UPI ID:** `{owner_upi}`")
        wa_text = f"Hello {item['owner_name']}, interested in {item['title']} ({v_name}) on NearNest."
        st.link_button("💬 WhatsApp Owner", f"https://wa.me/{clean_phone}?text={urllib.parse.quote(wa_text)}", use_container_width=True)
        st.link_button("🧭 Google Maps Directions", f"https://www.google.com/maps/search/?api=1&query={item['latitude']},{item['longitude']}", use_container_width=True)

    with st.form(key=f"bk_{item['id']}"):
        st.markdown("#### Confirm Booking (50% Advance)")
        b1, b2 = st.columns(2)
        c_name = b1.text_input("Full Name *", value=curr_user["full_name"] if curr_user else "")
        c_phone = b2.text_input("Mobile *", value=curr_user["phone"] if curr_user else "")
        b3, b4 = st.columns(2)
        c_email = b3.text_input("Email *", value=curr_user["email"] if curr_user else "")
        c_id = b4.text_input("ID Proof / Address *", placeholder="College ID / Address")
        b5, b6 = st.columns(2)
        c_date = b5.date_input("Start Date *", min_value=date.today())
        utr = b6.text_input("12-Digit UPI UTR (Optional)")
        if st.form_submit_button("Confirm Booking & Generate Slip", type="primary", use_container_width=True):
            if c_name.strip() and c_phone.strip() and c_email.strip() and c_id.strip():
                payload = {
                    "listing_id": item["id"], "listing_title": item["title"], "city": item["city"],
                    "selected_variant": v_name, "customer_name": c_name.strip(), "customer_phone": c_phone.strip(),
                    "customer_email": c_email.strip(), "customer_id_proof": c_id.strip(), "checkin_date": str(c_date),
                    "guests_count": 1, "promo_used": "", "discount_amount": 0, "coins_redeemed": 0,
                    "payment_plan": "50% Half Advance", "total_amount": base_p, "paid_amount": half_p,
                    "remaining_amount": base_p - half_p, "payment_method": f"UPI ({owner_upi})",
                    "utr_number": utr.strip(), "payment_screenshot": "", "booking_status": "Pending Verification", "special_requests": "",
                }
                ref = create_booking(payload, owner_email=item["owner_email"], owner_name=item["owner_name"])
                wa_slip = build_whatsapp_booking_slip_url(item["owner_phone"], item["owner_name"], payload, ref)
                st.success(f"Booking Confirmed! Ref: **{ref}** (+50 Coins earned)")
                st.link_button("📲 Send Booking Slip on WhatsApp", wa_slip, use_container_width=True)
            else:
                st.error("Please fill all required (*) fields.")


# ==================== PAGES ====================
if current_page == "admin":
    st.markdown(f'<a href="{make_url("home")}" target="_self" class="nn-back-btn">← Exit Admin</a>', unsafe_allow_html=True)
    st.subheader("🛡️ NearNest Private Admin Console")
    if st.text_input("Admin Password", type="password") == ADMIN_PASSWORD:
        with get_connection() as conn:
            users = [dict(r) for r in conn.execute("SELECT id, full_name, email, phone, role, business_category, organization_name, city, referral_code, referred_by, referrals_count, reward_coins FROM users ORDER BY id DESC").fetchall()]
        all_lst = get_listings()
        all_bk = get_bookings()
        m1, m2, m3 = st.columns(3)
        m1.metric("Users", len(users)); m2.metric("Listings", len(all_lst)); m3.metric("Bookings", len(all_bk))
        if users:
            st.dataframe(pd.DataFrame(users), use_container_width=True, hide_index=True)
            st.download_button("📥 Download Users CSV", pd.DataFrame(users).to_csv(index=False).encode("utf-8"), "NearNest_Users.csv", "text/csv")
        st.markdown("#### Manage Listings")
        for lst in all_lst:
            a1, a2, a3 = st.columns([3, 1, 1])
            a1.write(f"**{lst['title']}** ({lst['city']}) — ₹{lst['price']:,}")
            if a2.button("Unverify" if lst.get("is_verified") else "✔ Verify", key=f"adm_v_{lst['id']}", use_container_width=True):
                set_listing_verified(lst["id"], not bool(lst.get("is_verified"))); st.rerun()
            if a3.button("Delete", key=f"adm_d_{lst['id']}", use_container_width=True):
                delete_listing(lst["id"]); st.rerun()

elif current_page == "checkout":
    obj = get_listing_by_id(int(checkout_id_str)) if checkout_id_str.isdigit() else None
    if obj:
        render_checkout_page(obj)
    else:
        st.warning("Listing not found.")

elif current_page == "home":
    if not curr_user and not st.session_state.welcome_dismissed:
        st.markdown(f'<div class="nn-hero"><span class="nn-hero-kicker">🏡 NEARNEST INDIA</span><div class="nn-hero-title">Find Trusted Stays & Services</div><div class="nn-hero-sub">Verified hostels, PGs, homestyle tiffins & daily essentials — book with 50% advance.</div><div class="nn-hero-btns"><a href="{make_url("home", extra={"hero": "explore"})}" target="_self" class="nn-hero-btn-gold">🔍 Explore Near You</a><a href="{make_url("account", extra={"hero": "partner"})}" target="_self" class="nn-hero-btn-ghost">🚀 List Business</a></div></div>', unsafe_allow_html=True)
    sc1, sc2 = st.columns([2.4, 1.1])
    search_text = sc1.text_input("Search", placeholder="Search hostels, rooms, tiffin, bikes...", label_visibility="collapsed")
    selected_city = sc2.selectbox("City", get_cities(), label_visibility="collapsed")
    cats_html = "".join(f'<a href="{make_url("home", cat=c)}" target="_self" class="nn-cat-item {"active" if selected_cat == c else ""}"><div class="nn-cat-circle">{CATEGORY_META[c][0]}</div><div class="nn-cat-label">{CATEGORY_META[c][1]}</div></a>' for c in CATEGORIES)
    st.markdown(f'<div class="nn-cat-scroll">{cats_html}</div>', unsafe_allow_html=True)
    chips_html = "".join(f'<a href="{toggle_filter_url(fk)}" target="_self" class="nn-filter-chip {"active" if on else ""}">{lbl}</a>' for fk, lbl, on in [("off", "🔥 Offers", qf_offers), ("u5k", "💰 Under ₹5k", qf_under5k), ("del", "🚚 Delivery", qf_delivery), ("ver", "✔ Verified", qf_verified)])
    st.markdown(f'<div class="nn-chip-scroll">{chips_html}</div>', unsafe_allow_html=True)
    listings = get_listings(city=selected_city, category=selected_cat, max_price=5000 if qf_under5k else None, search_query=search_text, only_discounted=qf_offers, only_delivery=qf_delivery, only_verified=qf_verified)
    if not listings:
        st.info("No listings matched your filters.")
    for item in listings:
        render_front_card(item, prefix="home")

elif current_page == "categories":
    st.subheader("All Categories")
    tiles = "".join(f'<a href="{make_url("home", cat=c)}" target="_self" class="nn-cat-tile"><div class="nn-cat-tile-icon">{CATEGORY_META[c][0]}</div><div class="nn-cat-tile-name">{c}</div></a>' for c in CATEGORIES[1:])
    st.markdown(f'<div class="nn-cat-grid">{tiles}</div>', unsafe_allow_html=True)

elif current_page == "orders":
    st.subheader("My Orders & Bookings")
    bks = get_bookings(curr_user["email"] if curr_user else "")
    if not bks:
        st.info("No bookings yet.")
    for bk in bks:
        with st.container(border=True):
            c1, c2 = st.columns([2.2, 1.1])
            c1.markdown(f"**{bk['booking_ref']}** — {bk['listing_title']} {status_pill_html(bk.get('booking_status', 'Pending Verification'))}", unsafe_allow_html=True)
            c1.write(f"Paid: ₹{bk['paid_amount']:,} | Due: ₹{bk['remaining_amount']:,} | Date: {bk['checkin_date']}")
            c2.download_button("📄 Receipt", generate_receipt_text(bk), f"NearNest_{bk['booking_ref']}.txt", key=f"rec_{bk['id']}", use_container_width=True)
            if bk.get("owner_phone"):
                c2.link_button("📲 WhatsApp Slip", build_whatsapp_booking_slip_url(bk["owner_phone"], bk.get("owner_name") or "Owner", bk, bk["booking_ref"]), use_container_width=True)

elif current_page == "refer":
    st.markdown(f'<div class="nn-hero"><span class="nn-hero-kicker">🎁 REFERRAL FESTIVAL</span><div class="nn-hero-title">Refer & Earn {REFERRER_BONUS_COINS:,} Coins!</div><div class="nn-hero-sub">You get <b>{REFERRER_BONUS_COINS:,} Coins</b> on every verified signup & your friend gets <b>{REFEREE_WELCOME_COINS} Extra Coins</b> instantly!</div></div>', unsafe_allow_html=True)
    if not curr_user:
        st.info("Log in to Account to unlock your personal referral link.")
        if st.button("🚀 Log In / Create Account →", type="primary", use_container_width=True):
            st.query_params["page"] = "account"; st.rerun()
    else:
        code = get_or_create_referral_code(curr_user)
        link = f"https://nearnest-web.vercel.app/?ref={code}"
        with get_connection() as conn:
            u_row = conn.execute("SELECT referrals_count, reward_coins FROM users WHERE id = ?", (curr_user["id"],)).fetchone()
        refs = int(u_row["referrals_count"] or 0) if u_row else 0
        coins = int(u_row["reward_coins"] or 0) if u_row else 0
        c1, c2, c3 = st.columns(3)
        c1.metric("Friends Joined", refs); c2.metric("Referral Coins", f"🪙 {refs * REFERRER_BONUS_COINS:,}"); c3.metric("Wallet Coins", f"🪙 {coins:,}")
        render_coins_milestone_card(coins)
        st.text_input("Your Shareable Referral Link", value=link)
        wa_msg = f"Heyyy, just found something amazing 😍\n\n🏡 *NearNest* Referral Festival is live!\nVerified Hostels, Rooms, PGs, Tiffins & Bike Rentals.\n\n🎁 You get *{REFEREE_WELCOME_COINS} Extra Bonus Coins* when you join!\n💰 I earn *{REFERRER_BONUS_COINS:,} Coins* too!\n🔑 Referral Code: *{code}*\n\nHave a look 👉 {link}"
        st.link_button(f"📲 Share on WhatsApp (Earn {REFERRER_BONUS_COINS:,} Coins)", f"https://wa.me/?text={urllib.parse.quote(wa_msg)}", type="primary", use_container_width=True)

elif current_page == "help":
    active_sub = sub_tab if sub_tab in ["guide", "ai", "roommates", "compare", "saved"] else "guide"
    sub_items = [("guide", "📖 Guide"), ("ai", "✨ Smart Finder"), ("roommates", "🤝 Roommates"), ("compare", "⚖️ Compare"), ("saved", f"❤️ Saved ({wish_count})")]
    st.markdown('<div class="nn-subnav">' + "".join(f'<a href="{make_url("help", sub=k)}" target="_self" class="nn-sub-pill {"active" if active_sub == k else ""}">{lbl}</a>' for k, lbl in sub_items) + '</div>', unsafe_allow_html=True)

    if active_sub == "guide":
        st.subheader("How NearNest Works — Simple Guide & Support")
        st.markdown("#### 1. Customer Roadmap (4 Simple Steps)")
        st.markdown(
            f'<div class="nn-step-card"><b>1. Browse by City & Category:</b> Pick your city, swipe categories, or tap quick filters.</div>'
            f'<div class="nn-step-card"><b>2. View Details & Contact Owner:</b> Check room plans, live available slots, UPI ID, and WhatsApp.</div>'
            f'<div class="nn-step-card"><b>3. Pay 50% Advance Safely:</b> Confirm with owner, pay direct UPI, and send WhatsApp booking slip.</div>'
            f'<div class="nn-step-card"><b>4. Earn Coins:</b> +{REFEREE_WELCOME_COINS} Welcome, +{REFERRER_BONUS_COINS:,} Referral, +50 Booking, +25 Review.</div>',
            unsafe_allow_html=True,
        )
        st.markdown("#### 2. Business & Property Owner Roadmap (3 Simple Steps)")
        st.markdown(
            '<div class="nn-step-card"><b>1. Create Owner Account:</b> Open Account → choose <b>Business / Property Owner</b> → select your Category & Specialty → verify OTP. (You can also have a separate Customer account with the same Gmail!)</div>'
            '<div class="nn-step-card"><b>2. Add Listing in 3 Steps:</b> Add photos, plans, available beds/slots, address & direct UPI ID.</div>'
            '<div class="nn-step-card"><b>3. Manage Orders & Slots:</b> Update slots with 1-tap + / - buttons and approve customer bookings in Orders.</div>',
            unsafe_allow_html=True,
        )
        st.markdown("#### 3. Safety & Priority Support")
        st.markdown(
            f'<div class="nn-warn-card"><b>⚠️ Safety Rules:</b> Confirm availability before paying advance; never share OTP or UPI PIN.</div>'
            f'<div class="nn-owner-support-card"><b>🛡️ Direct Support:</b> WhatsApp <a href="https://wa.me/{SUPPORT_WHATSAPP_DIGITS}" target="_blank">{SUPPORT_WHATSAPP_NUMBER}</a> • Email <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></div>',
            unsafe_allow_html=True,
        )
    elif active_sub == "ai":
        q = st.text_input("What are you looking for?", placeholder="e.g. Boys hostel, Tiffin...")
        loc = st.text_input("City / Area", value=curr_user["city"] if curr_user else "")
        if st.button("Find Best Matches", type="primary", use_container_width=True):
            msg, matches = run_smart_assistant(q, loc, get_listings())
            st.info(msg)
            for m in matches:
                render_front_card(m, prefix="ai")
    elif active_sub == "roommates":
        for rp in get_roommate_posts():
            with st.container(border=True):
                st.write(f"**{rp['seeker_name']}** ({rp['city']}) — ₹{rp['budget_share']:,}/mo • {rp['preferences']}")
    elif active_sub == "compare":
        all_p = get_listings()
        if len(all_p) >= 2:
            st.table(pd.DataFrame([{"Name": p["title"], "City": p["city"], "Price": f"₹{p['price']:,}"} for p in all_p[:4]]))
    else:
        saved = [x for x in get_listings() if x["id"] in wishlist_ids]
        if not saved:
            st.info("No saved items yet.")
        for item in saved:
            render_front_card(item, prefix="wish")

elif current_page == "account":
    if not curr_user:
        m1, m2 = st.columns(2)
        if m1.button("✨ Create Account (3 Easy Steps)", type="primary" if st.session_state.auth_view == "signup" else "secondary", use_container_width=True):
            st.session_state.auth_view = "signup"; st.rerun()
        if m2.button("🔑 Log In", type="primary" if st.session_state.auth_view == "login" else "secondary", use_container_width=True):
            st.session_state.auth_view = "login"; st.rerun()

        if st.session_state.auth_view == "login":
            with st.form("login_form"):
                st.caption("Same Gmail se aap Customer aur Owner dono alag login kar sakte hain.")
                st.caption("Demo Owner: `owner@nearnest.in` / `owner123` • Demo Customer: `customer@nearnest.in` / `user123`")
                l_role = st.radio("Log In As *", ["Customer", "Business / Property Owner"], horizontal=True)
                le = st.text_input("Email Address *", placeholder="name@gmail.com")
                lp = st.text_input("Password *", type="password")
                if st.form_submit_button("Log In", type="primary", use_container_width=True):
                    u = authenticate_user(le, lp, role=l_role)
                    if u:
                        st.query_params["s"] = u["session_token"]; st.rerun()
                    else:
                        other_r = "Business / Property Owner" if l_role == "Customer" else "Customer"
                        if authenticate_user(le, lp, role=other_r):
                            st.warning(f"This password belongs to your **{other_r}** account. Select **{other_r}** above to log in.")
                        else:
                            st.error("Invalid email, password, or account type.")
            with st.expander("Forgot Password? Reset via OTP"):
                fp_role = st.radio("Account Type to Reset", ["Customer", "Business / Property Owner"], horizontal=True, key="fp_role")
                fp_e = st.text_input("Registered Email", key="fp_e")
                if st.button("Send Reset OTP", key="fp_send"):
                    fu = get_user_by_email(fp_e, role=fp_role)
                    if fu:
                        rotp = str(random.randint(100000, 999999))
                        st.session_state.reset_otp = rotp; st.session_state.reset_email = fu["email"]; st.session_state.reset_role = fp_role
                        _, msg_r = send_otp_to_gmail(fu["email"], rotp, fu["full_name"], "Password Reset")
                        st.success(msg_r)
                    else:
                        st.error(f"No '{fp_role}' account found with this email.")
                if st.session_state.reset_otp and st.session_state.reset_email == fp_e.strip().lower() and st.session_state.reset_role == fp_role:
                    ro = st.text_input("Enter 6-Digit OTP", max_chars=6, key="fp_o")
                    rpw = st.text_input("New Password", type="password", key="fp_p")
                    if st.button("Reset Password", type="primary", key="fp_ok"):
                        if ro.strip() == st.session_state.reset_otp and len(rpw.strip()) >= 4:
                            reset_user_password(st.session_state.reset_email, rpw.strip(), role=fp_role)
                            st.session_state.reset_otp = None; st.success("Password updated! Log in above.")
                        else:
                            st.error("Invalid OTP or password too short.")
        else:
            step = st.session_state.su_step
            st.markdown(f'<div class="nn-stepper"><div class="nn-step-dot {"done" if step > 1 else "active"}">1. About You</div><div class="nn-step-dot {"done" if step > 2 else ("active" if step == 2 else "")}">2. Your DP</div><div class="nn-step-dot {"active" if step == 3 else ""}">3. Quick Verify</div></div>', unsafe_allow_html=True)

            with st.container(border=True):
                if step == 1:
                    st.markdown("#### Choose Your Account Type")
                    st.caption("💡 Tip: Ek hi Gmail se aap **1 Customer** aur **1 Business / Property Owner** dono alag accounts bana sakte hain!")
                    rc1, rc2 = st.columns(2)
                    is_cust_sel = st.session_state.su_role_val == "Customer"
                    if rc1.button("🎓 Find Stays & Services\n(Customer)", type="primary" if is_cust_sel else "secondary", use_container_width=True):
                        st.session_state.su_role_val = "Customer"; st.rerun()
                    if rc2.button("🏢 List My Business\n(Property / Service Owner)", type="primary" if not is_cust_sel else "secondary", use_container_width=True):
                        st.session_state.su_role_val = "Business / Property Owner"; st.rerun()

                    sn = st.text_input("Full Name *", value=st.session_state.su_name_val, placeholder="e.g. Rahul Kumar")
                    sc = st.text_input("City / Area *", value=st.session_state.su_city_val, placeholder="e.g. Phagwara, Ranchi, Delhi")

                    if st.session_state.su_role_val == "Business / Property Owner":
                        st.markdown("##### 🏢 Business Details (Aap Kya Offer / Sale Karte Hain?)")
                        def_idx = CATEGORIES[1:].index(st.session_state.su_biz_cat_val) if st.session_state.su_biz_cat_val in CATEGORIES[1:] else 0
                        bcat = st.selectbox(
                            "Select Your Business / Service Category *",
                            CATEGORIES[1:],
                            index=def_idx,
                            format_func=lambda c: f"{CATEGORY_META[c][0]} {c}",
                            key="su_bcat_sel",
                        )
                        spec_opts = OWNER_SPECIALTY_OPTIONS.get(bcat, ["Standard Service"])
                        spec_idx = spec_opts.index(st.session_state.su_spec_val) if st.session_state.su_spec_val in spec_opts else 0
                        spec = st.selectbox(f"{bcat} Specialty *", spec_opts, index=spec_idx, key="su_spec_sel")
                        org = st.text_input(f"{bcat} Business / Property Name *", value=st.session_state.su_org_val, placeholder=f"e.g. Royal {bcat}")
                    else:
                        bcat = "Customer"
                        org = st.text_input("College or Company Name (Optional)", value=st.session_state.su_org_val, placeholder="e.g. LPU / TCS")
                        diet_opts = ["Veg & Non-Veg", "Pure Veg", "Eggetarian", "Not Applicable"]
                        d_idx = diet_opts.index(st.session_state.su_spec_val) if st.session_state.su_spec_val in diet_opts else 0
                        spec = st.selectbox("Dietary / Lifestyle Preference", diet_opts, index=d_idx)

                    if st.button("Continue to Set DP →", type="primary", use_container_width=True):
                        if not sn.strip() or not sc.strip():
                            st.error("Please enter your name and city.")
                        elif st.session_state.su_role_val == "Business / Property Owner" and not org.strip():
                            st.error(f"Please enter your {bcat} Business / Property Name.")
                        else:
                            st.session_state.su_name_val = sn.strip()
                            st.session_state.su_city_val = sc.strip()
                            st.session_state.su_biz_cat_val = bcat
                            st.session_state.su_org_val = org.strip()
                            st.session_state.su_spec_val = spec
                            st.session_state.su_step = 2
                            st.rerun()

                elif step == 2:
                    st.markdown(f"#### Set Your DP ({st.session_state.su_role_val})")
                    st.session_state.su_dp_data = render_dp_studio(st.session_state.su_dp_data, "onboard_dp")
                    c1, c2 = st.columns(2)
                    if c1.button("← Back", use_container_width=True):
                        st.session_state.su_step = 1; st.rerun()
                    if c2.button("Next: Quick Verify →", type="primary", use_container_width=True):
                        st.session_state.su_step = 3; st.rerun()

                else:
                    st.markdown(f"#### Final Step: Verify ({st.session_state.su_role_val}) & Unlock Coins")
                    s_ph = st.text_input("WhatsApp / Mobile Number *", placeholder="+9198XXXXXXXX", key="su3_phone")
                    s_em = st.text_input("Gmail Address *", placeholder="name@gmail.com", key="su3_email")
                    s_pw = st.text_input("Create Password *", type="password", placeholder="Min 4 characters", key="su3_pass")
                    if "su3_ref" not in st.session_state and st.session_state.get("incoming_ref"):
                        st.session_state["su3_ref"] = st.session_state["incoming_ref"]
                    s_ref = st.text_input("Referral Code (Optional)", placeholder="e.g. NNRAHU18", key="su3_ref")
                    if s_ref.strip():
                        found_ref = find_referrer_by_code(s_ref)
                        if found_ref:
                            st.success(f"✔ Valid Referral Code by {found_ref['full_name']}! You'll get +{REFEREE_WELCOME_COINS} extra coins & they'll get +{REFERRER_BONUS_COINS:,} coins.")
                        else:
                            st.warning("⚠️ Referral code not found.")

                    if st.button("📩 Send 6-Digit Verification OTP", use_container_width=True):
                        ok_e, msg_e = validate_real_email(s_em)
                        if not (s_ph.strip() and s_pw.strip()):
                            st.error("Enter mobile and password first.")
                        elif not ok_e:
                            st.error(msg_e)
                        else:
                            otp = str(random.randint(100000, 999999))
                            st.session_state.pending_otp = otp; st.session_state.pending_otp_email = s_em.strip().lower()
                            _, m = send_otp_to_gmail(s_em.strip().lower(), otp, st.session_state.su_name_val)
                            st.success(m)

                    if st.session_state.get("pending_otp") and st.session_state.get("pending_otp_email") == s_em.strip().lower():
                        ent = st.text_input("Enter 6-Digit OTP *", max_chars=6, key="su3_otp_in")
                        if st.button("🎉 Verify & Launch Profile", type="primary", use_container_width=True):
                            if ent.strip() == st.session_state.pending_otp:
                                ok, msg = register_user(
                                    st.session_state.su_name_val, s_em, s_ph, st.session_state.su_role_val, s_pw,
                                    city=st.session_state.su_city_val,
                                    business_category=st.session_state.su_biz_cat_val,
                                    specialty=st.session_state.su_spec_val,
                                    organization_name=st.session_state.su_org_val,
                                    profile_dp=st.session_state.su_dp_data,
                                )
                                if ok:
                                    ref_ok, _ = apply_referral_reward(s_ref, s_em, new_user_role=st.session_state.su_role_val)
                                    if ref_ok:
                                        st.session_state.incoming_ref = ""
                                    st.session_state.pending_otp = None; st.session_state.su_step = 1
                                    u_new = authenticate_user(s_em, s_pw, role=st.session_state.su_role_val)
                                    if u_new:
                                        st.query_params["s"] = u_new["session_token"]
                                    st.rerun()
                                else:
                                    st.error(msg)
                            else:
                                st.error("Incorrect OTP.")

                    if st.button("← Back to DP", use_container_width=True):
                        st.session_state.su_step = 2; st.rerun()
    else:
        is_owner = curr_user["role"] == "Business / Property Owner"
        if is_owner:
            valid_subs = ["listings", "inbox", "analytics", "list", "profile"]
            active_sub = sub_tab if sub_tab in valid_subs else "listings"
            pending_cnt = sum(1 for b in get_owner_bookings(curr_user["email"]) if b.get("booking_status") == "Pending Verification")
            o_tabs = [("listings", "🏢 My Listings"), ("inbox", f"📥 Orders ({pending_cnt})"), ("analytics", "📊 Analytics"), ("list", "➕ Add Listing"), ("profile", "👤 Profile")]
            st.markdown(f"#### Partner Business Hub — {curr_user.get('organization_name') or curr_user['full_name']}")
            st.caption(f"Category: **{curr_user.get('business_category') or 'Business'}** • Specialty: **{curr_user.get('specialty') or 'Standard'}**")
            st.markdown('<div class="nn-subnav">' + "".join(f'<a href="{make_url("account", sub=k)}" target="_self" class="nn-sub-pill {"active" if active_sub == k else ""}">{lbl}</a>' for k, lbl in o_tabs) + '</div>', unsafe_allow_html=True)
        else:
            active_sub = "profile"

        # ---- OWNER: MY LISTINGS ----
        if is_owner and active_sub == "listings":
            my_props = get_listings(owner_email_filter=curr_user["email"])
            if not my_props:
                st.info("No listings yet. Tap **➕ Add Listing** above to publish your first property/service!")
            for mp in my_props:
                with st.container(border=True):
                    st.markdown(f"**{mp['title']}** ({mp['category']} • {mp['city']}) — 👁️ {mp.get('views_count', 0)} views {availability_badge_html(mp)}", unsafe_allow_html=True)
                    sl1, sl2, sl3, sl4 = st.columns([1.8, 0.7, 0.7, 1.3])
                    sl1.markdown(f"**Live Available Slots:** `{int(mp.get('available_slots', 5) or 0)}`")
                    if sl2.button("➖ 1", key=f"sub_sl_{mp['id']}", use_container_width=True):
                        adjust_listing_slots(mp["id"], -1); st.rerun()
                    if sl3.button("➕ 1", key=f"add_sl_{mp['id']}", use_container_width=True):
                        adjust_listing_slots(mp["id"], 1); st.rerun()
                    sl4.link_button("👁️ Preview", make_url("checkout", item_id=mp["id"]), use_container_width=True)
                    with st.expander("✏️ Edit Price, Plans & UPI"):
                        e1, e2, e3, e4 = st.columns(4)
                        nst = e1.selectbox("Status", ["Available", "Sold Out / Full"], index=0 if mp["status"] == "Available" else 1, key=f"st_{mp['id']}")
                        npr = e2.number_input("Price (₹)", value=int(mp["price"]), step=50, key=f"pr_{mp['id']}")
                        ndel = e3.checkbox("Delivery", value=bool(mp["online_delivery"]), key=f"dl_{mp['id']}")
                        ndisc = e4.checkbox("Discount", value=bool(mp["allow_discount"]), key=f"ad_{mp['id']}")
                        npct = st.number_input("Discount %", 0, 80, int(mp["discount_percent"]), 5, disabled=not ndisc, key=f"dp_{mp['id']}")
                        nvars = st.text_area("Plans (Name: Price)", value=format_variants_text(mp.get("variants") or []), height=80, key=f"vr_{mp['id']}")
                        nupi = st.text_input("Owner UPI ID", value=mp.get("owner_upi", ""), key=f"up_{mp['id']}")
                        if st.button("Save Updates", key=f"sv_{mp['id']}", type="primary", use_container_width=True):
                            update_listing_owner_controls(mp["id"], nst, int(npr), ndisc, int(npct), ndel, owner_upi=nupi, variants=parse_variants_text(nvars))
                            st.success("Updated live!"); st.rerun()

        # ---- OWNER: INCOMING ORDERS ----
        elif is_owner and active_sub == "inbox":
            st.subheader("Incoming Customer Orders")
            obks = get_owner_bookings(curr_user["email"])
            if not obks:
                st.info("No incoming orders yet.")
            for obk in obks:
                with st.container(border=True):
                    st.markdown(f"<span class='badge-navy'>{obk['booking_ref']}</span> <span class='badge-gold'>{obk['listing_title']}</span> {status_pill_html(obk.get('booking_status', 'Pending Verification'))}", unsafe_allow_html=True)
                    ic1, ic2 = st.columns([2, 1])
                    ic1.write(f"**Customer:** {obk['customer_name']} ({obk['customer_phone']}) | **Plan:** {obk.get('selected_variant') or 'Standard'}")
                    ic1.write(f"**Paid:** ₹{obk['paid_amount']:,} | **Due:** ₹{obk['remaining_amount']:,} | **UTR:** `{obk.get('utr_number') or 'Pending'}`")
                    with ic2:
                        if obk.get("booking_status") == "Pending Verification":
                            if st.button("✔ Approve", key=f"app_{obk['id']}", type="primary", use_container_width=True):
                                update_booking_status(obk["id"], "Confirmed"); st.rerun()
                            if st.button("✕ Decline", key=f"dec_{obk['id']}", use_container_width=True):
                                update_booking_status(obk["id"], "Declined"); st.rerun()
                        c_ph = "".join(ch for ch in obk["customer_phone"] if ch.isdigit())
                        st.link_button("💬 WhatsApp", f"https://wa.me/{c_ph}", use_container_width=True)

        # ---- OWNER: ANALYTICS ----
        elif is_owner and active_sub == "analytics":
            st.subheader("Business Analytics")
            my_props = get_listings(owner_email_filter=curr_user["email"])
            my_bks = get_owner_bookings(curr_user["email"])
            a1, a2, a3 = st.columns(3)
            a1.metric("Listings", len(my_props))
            a2.metric("Total Views", sum(int(p.get("views_count", 0)) for p in my_props))
            a3.metric("Total Orders", len(my_bks))

        # ---- OWNER: 3-STEP ADD LISTING WIZARD ----
        elif is_owner and active_sub == "list":
            w_step = st.session_state.wiz_step
            st.markdown(f'<div class="nn-stepper"><div class="nn-step-dot {"done" if w_step > 1 else "active"}">1. Basics & Photos</div><div class="nn-step-dot {"done" if w_step > 2 else ("active" if w_step == 2 else "")}">2. Plans & Slots</div><div class="nn-step-dot {"active" if w_step == 3 else ""}">3. Address & UPI</div></div>', unsafe_allow_html=True)
            with st.container(border=True):
                if w_step == 1:
                    default_owner_cat = curr_user.get("business_category") if curr_user.get("business_category") in CATEGORIES[1:] else st.session_state.wiz_cat
                    chosen_cat = st.selectbox("Category *", CATEGORIES[1:], index=CATEGORIES[1:].index(default_owner_cat))
                    if chosen_cat != st.session_state.wiz_cat:
                        tpl = CATEGORY_TEMPLATES.get(chosen_cat, CATEGORY_TEMPLATES["Room"])
                        st.session_state.wiz_cat = chosen_cat; st.session_state.wiz_price = tpl["price"]; st.session_state.wiz_unit = tpl["unit"]
                        st.session_state.wiz_slots = tpl["slots"]; st.session_state.wiz_variants_txt = tpl["variants_default"]
                        st.session_state.wiz_included = tpl["included"]; st.session_state.wiz_amenities = tpl["amenities"]; st.rerun()
                    w_title = st.text_input("Business / Property Title *", value=st.session_state.wiz_title or curr_user.get("organization_name", ""))
                    w_files = st.file_uploader("Upload Real Photos", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True)
                    if st.button("Next: Plans & Pricing →", type="primary", use_container_width=True):
                        if not w_title.strip():
                            st.error("Please enter title.")
                        else:
                            st.session_state.wiz_title = w_title.strip()
                            if w_files:
                                st.session_state.wiz_photos = [encode_image_file(f) for f in w_files]
                            st.session_state.wiz_step = 2; st.rerun()
                elif w_step == 2:
                    p1, p2, p3 = st.columns(3)
                    w_pr = p1.number_input("Price (₹) *", 0, value=int(st.session_state.wiz_price), step=50)
                    w_un = p2.text_input("Unit *", value=st.session_state.wiz_unit)
                    w_sl = p3.number_input("Available Slots *", 1, 200, int(st.session_state.wiz_slots))
                    w_vars = st.text_area("Plans (Plan Name: Price)", value=st.session_state.wiz_variants_txt, height=85)
                    w_inc = st.text_input("What's Included *", value=st.session_state.wiz_included)
                    b1, b2 = st.columns(2)
                    if b1.button("← Back", use_container_width=True):
                        st.session_state.wiz_step = 1; st.rerun()
                    if b2.button("Next: Address & UPI →", type="primary", use_container_width=True):
                        st.session_state.wiz_price = int(w_pr); st.session_state.wiz_unit = w_un.strip(); st.session_state.wiz_slots = int(w_sl)
                        st.session_state.wiz_variants_txt = w_vars; st.session_state.wiz_included = w_inc.strip(); st.session_state.wiz_step = 3; st.rerun()
                else:
                    l1, l2, l3 = st.columns(3)
                    w_st = l1.text_input("State *", value="Punjab")
                    w_ct = l2.text_input("City *", value=curr_user.get("city") or "Phagwara")
                    w_lc = l3.text_input("Locality *", placeholder="e.g. Law Gate")
                    w_ad = st.text_input("Full Address *", placeholder="Street, Landmark, PIN")
                    w_upi = st.text_input("Your Direct UPI ID *", placeholder="yourname@okicici")
                    b1, b2 = st.columns(2)
                    if b1.button("← Back", use_container_width=True):
                        st.session_state.wiz_step = 2; st.rerun()
                    if b2.button("🚀 Publish Live", type="primary", use_container_width=True):
                        if w_ct.strip() and w_lc.strip() and w_ad.strip() and w_upi.strip():
                            parsed_v = parse_variants_text(st.session_state.wiz_variants_txt)
                            add_listing({
                                "title": st.session_state.wiz_title, "category": st.session_state.wiz_cat,
                                "state": w_st.strip(), "city": w_ct.strip(), "locality": w_lc.strip(),
                                "full_address": w_ad.strip(), "price": parsed_v[0]["price"] if parsed_v else st.session_state.wiz_price,
                                "price_unit": st.session_state.wiz_unit, "deposit": st.session_state.wiz_deposit,
                                "allow_discount": 1, "discount_percent": 10, "online_delivery": 0,
                                "variants": parsed_v, "owner_name": curr_user["full_name"], "owner_phone": curr_user["phone"],
                                "owner_email": curr_user["email"], "owner_upi": w_upi.strip(),
                                "available_slots": st.session_state.wiz_slots, "latitude": st.session_state.biz_lat,
                                "longitude": st.session_state.biz_lng, "amenities": [x.strip() for x in st.session_state.wiz_amenities.split(",") if x.strip()],
                                "whats_included": st.session_state.wiz_included,
                                "photos": st.session_state.wiz_photos or ["https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?w=800"],
                                "description": f"Verified {st.session_state.wiz_cat} in {w_lc.strip()}, {w_ct.strip()}.",
                            })
                            st.session_state.wiz_step = 1; st.session_state.wiz_title = ""; st.session_state.wiz_photos = []
                            st.query_params["sub"] = "listings"; st.rerun()
                        else:
                            st.error("Please fill City, Locality, Address & UPI ID.")

        # ---- PROFILE (CUSTOMER & OWNER) ----
        if active_sub == "profile":
            pt1, pt2, pt3 = st.tabs(["👤 Overview & Coins", "✏️ Edit Profile", "📷 Change DP & Refer"])
            with pt1:
                code = get_or_create_referral_code(curr_user)
                st.markdown(f"### {curr_user['full_name']}  •  🪙 {curr_user['reward_coins']:,} Coins  •  Code: `{code}`")
                st.markdown(
                    f"<span class='badge-navy'>{curr_user['role']}</span> "
                    f"<span class='badge-gold'>{curr_user.get('business_category') or 'Customer'}</span> "
                    f"<span class='badge-verified'>{curr_user.get('specialty') or ''}</span>",
                    unsafe_allow_html=True,
                )
                st.caption(f"📍 {curr_user.get('city', 'Phagwara')}  |  📞 {curr_user['phone']}  |  📧 {curr_user['email']}")
                if curr_user.get("organization_name"):
                    st.write(f"🏢 **Business / College:** {curr_user['organization_name']}")
                render_coins_milestone_card(int(curr_user.get("reward_coins", 100)))
                c1, c2 = st.columns(2)
                c1.link_button(f"🎁 Refer & Earn {REFERRER_BONUS_COINS:,} Coins →", make_url("refer"), use_container_width=True)
                if c2.button("🚪 Log Out", use_container_width=True):
                    if "s" in st.query_params:
                        del st.query_params["s"]
                    st.rerun()
            with pt2:
                with st.form("edit_prof"):
                    en = st.text_input("Full Name *", value=curr_user["full_name"])
                    ep = st.text_input("Phone *", value=curr_user["phone"])
                    ec = st.text_input("City *", value=curr_user.get("city", "Phagwara"))
                    if is_owner:
                        ecat = st.selectbox("Business Category", CATEGORIES[1:], index=CATEGORIES[1:].index(curr_user.get("business_category")) if curr_user.get("business_category") in CATEGORIES[1:] else 0)
                        espec = st.selectbox("Specialty", OWNER_SPECIALTY_OPTIONS.get(ecat, ["Standard Service"]))
                    else:
                        ecat = "Customer"
                        espec = curr_user.get("specialty", "Veg & Non-Veg")
                    eo = st.text_input("Business / College Name", value=curr_user.get("organization_name", ""))
                    eb = st.text_area("Bio", value=curr_user.get("bio", ""), height=70)
                    if st.form_submit_button("Save Changes", type="primary", use_container_width=True):
                        update_user_profile(curr_user["id"], en, ep, ec, ecat, espec, eo, eb)
                        st.success("Profile updated!"); st.rerun()
            with pt3:
                new_dp = render_dp_studio(curr_user.get("profile_dp") or DEFAULT_AVATAR, "prof_dp")
                if st.button("Save New DP", type="primary", use_container_width=True):
                    update_user_dp(curr_user["id"], new_dp); st.success("DP updated!"); st.rerun()

# ==================== BOTTOM NAV ====================
st.markdown(
    f'<div class="nn-bottom-nav"><a href="{make_url("home")}" target="_self" class="nn-nav-item {"active" if current_page in ["home", "checkout"] else ""}"><span>🏠</span><span>Home</span></a><a href="{make_url("categories")}" target="_self" class="nn-nav-item {"active" if current_page == "categories" else ""}"><span>🎛️</span><span>Categories</span></a><a href="{make_url("orders")}" target="_self" class="nn-nav-item {"active" if current_page == "orders" else ""}"><span>📦</span><span>Orders</span></a><a href="{make_url("refer")}" target="_self" class="nn-nav-item {"active" if current_page == "refer" else ""}"><span>🎁</span><span>Refer</span></a><a href="{make_url("help")}" target="_self" class="nn-nav-item {"active" if current_page == "help" else ""}"><span>❓</span><span>Help</span></a><a href="{make_url("account")}" target="_self" class="nn-nav-item {"active" if current_page == "account" else ""}"><span>👤</span><span>Account</span></a></div>',
    unsafe_allow_html=True,
)
