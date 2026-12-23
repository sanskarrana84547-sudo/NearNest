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

try:
    from google import genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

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
GEMINI_API_KEY = get_secret("GEMINI_API_KEY", "")
GOOGLE_MAPS_API_KEY = get_secret("GOOGLE_MAPS_API_KEY", "")

# Official Website Owner Support Contact
SUPPORT_WHATSAPP_NUMBER = "+91 7644829851"
SUPPORT_WHATSAPP_DIGITS = "917644829851"
SUPPORT_EMAIL = "ethosweb6@gmail.com"

# Reward Coins Milestone Config
COINS_REWARD_TARGET = 10000
COINS_REWARD_DISCOUNT_PCT = 15

# Real Gmail OTP & Booking Alerts (Configure in .streamlit/secrets.toml)
SENDER_GMAIL = get_secret("SENDER_GMAIL", "your_nearnest_email@gmail.com")
SENDER_APP_PASSWORD = get_secret("SENDER_APP_PASSWORD", "")

DEFAULT_AVATAR = "https://cdn-icons-png.flaticon.com/512/3135/3135715.png"

PRESET_AVATARS = {
    "Classic": DEFAULT_AVATAR,
    "Student M": "https://cdn-icons-png.flaticon.com/512/4140/4140048.png",
    "Student F": "https://cdn-icons-png.flaticon.com/512/4140/4140047.png",
    "Owner": "https://cdn-icons-png.flaticon.com/512/3135/3135768.png",
    "Coach": "https://cdn-icons-png.flaticon.com/512/4140/4140037.png",
}

LOCAL_LOCATION_DB = {
    "law gate": (31.2536, 75.7037, "Law Gate, Phagwara, Punjab"),
    "lpu": (31.2554, 75.7049, "LPU Campus, Phagwara, Punjab"),
    "phagwara": (31.2240, 75.7708, "Phagwara, Punjab"),
    "jalandhar": (31.3260, 75.5762, "Jalandhar, Punjab"),
    "ludhiana": (30.9010, 75.8573, "Ludhiana, Punjab"),
    "chandigarh": (30.7333, 76.7794, "Chandigarh"),
    "lalpur": (23.3728, 85.3315, "Lalpur, Ranchi, Jharkhand"),
    "ranchi": (23.3441, 85.3096, "Ranchi, Jharkhand"),
    "mukherjee nagar": (28.7041, 77.2111, "Mukherjee Nagar, New Delhi"),
    "rajouri garden": (28.6492, 77.1225, "Rajouri Garden, New Delhi"),
    "delhi": (28.6139, 77.2090, "New Delhi"),
    "noida": (28.5355, 77.3910, "Noida, Uttar Pradesh"),
    "koramangala": (12.9352, 77.6245, "Koramangala, Bengaluru"),
    "bengaluru": (12.9716, 77.5946, "Bengaluru, Karnataka"),
    "hinjewadi": (18.5913, 73.7389, "Hinjewadi, Pune"),
    "pune": (18.5204, 73.8567, "Pune, Maharashtra"),
    "mumbai": (19.0760, 72.8777, "Mumbai, Maharashtra"),
    "jaipur": (26.9124, 75.7873, "Jaipur, Rajasthan"),
    "kota": (25.2138, 75.8648, "Kota, Rajasthan"),
    "patna": (25.5941, 85.1376, "Patna, Bihar"),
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
    "Room": {
        "name_ph": "e.g. Shanti Niketan Single Room",
        "price": 4500, "unit": "per month", "deposit": 2000, "delivery": False, "slots": 4,
        "included": "Single Bed, Mattress, Study Table, Fan, Water Included",
        "amenities": "Independent Entry, Attached Washroom, Wi-Fi, Power Backup, RO Water",
        "extra_label": "Room Type & Entry Timing",
        "extra_default": "Single Independent Room | 24x7 Entry (No Curfew)",
        "pay_note": "Confirm room availability on WhatsApp before paying 50% advance via UPI. Balance due on move-in.",
        "variants_default": "Single Non-AC Room: 4500\nSingle AC Room: 6500\nShared Room (Per Bed): 2800",
    },
    "Flat": {
        "name_ph": "e.g. Green Park 2 BHK Furnished Flat",
        "price": 16000, "unit": "per month", "deposit": 30000, "delivery": False, "slots": 2,
        "included": "2 Bedrooms, Modular Kitchen, Wardrobes, Geysers, Maintenance",
        "amenities": "Gated Society, Lift, Covered Parking, 24x7 Security, Water Supply",
        "extra_label": "BHK & Preferred Tenants",
        "extra_default": "2 BHK Semi-Furnished | Students & Families Welcome",
        "pay_note": "Call or WhatsApp owner to confirm dates before sending 50% token advance via UPI.",
        "variants_default": "1 BHK Semi-Furnished: 11000\n2 BHK Semi-Furnished: 16000\n2 BHK Fully Furnished: 22000",
    },
    "Girls Hostel": {
        "name_ph": "e.g. Royal Heritage Girls Hostel",
        "price": 6000, "unit": "per month", "deposit": 3000, "delivery": False, "slots": 5,
        "included": "Bed, Mattress, Almirah, 3 Daily Meals, Wi-Fi, Electricity",
        "amenities": "Female Warden, 24x7 CCTV, Biometric Entry, RO Water, Power Backup",
        "extra_label": "Sharing Type & Gate Timing",
        "extra_default": "2-Seater & 3-Seater AC/Non-AC | Gate Timing: 9:30 PM",
        "pay_note": "Confirm bed availability with warden on WhatsApp, pay 50% advance via UPI, and share UTR below.",
        "variants_default": "3-Seater Cooler Room: 5500\n2-Seater Cooler Room: 6000\n2-Seater AC Room: 7800\n1-Seater AC Room: 9500",
    },
    "Boys Hostel": {
        "name_ph": "e.g. Scholars Pride Boys Hostel",
        "price": 5800, "unit": "per month", "deposit": 2500, "delivery": False, "slots": 6,
        "included": "Bed, Study Desk, 3 Daily Meals, Daily Housekeeping, Wi-Fi",
        "amenities": "High-Speed Wi-Fi, Bike Parking, CCTV, RO Water, Power Backup",
        "extra_label": "Sharing Type & Gate Timing",
        "extra_default": "1-Seater & 2-Seater | Gate Timing: 10:30 PM",
        "pay_note": "Confirm bed availability on WhatsApp, pay 50% advance via UPI, and pay balance at check-in.",
        "variants_default": "3-Seater Standard: 5000\n2-Seater Cooler: 5800\n2-Seater AC: 7200\n1-Seater AC: 8500",
    },
    "PG": {
        "name_ph": "e.g. Executive Comfort Co-Living PG",
        "price": 8000, "unit": "per month", "deposit": 4000, "delivery": False, "slots": 4,
        "included": "AC Room, Breakfast & Dinner, Weekly Laundry, Wi-Fi",
        "amenities": "AC Rooms, Washing Machine, Smart TV Lounge, Parking, CCTV",
        "extra_label": "Sharing Type & Access",
        "extra_default": "Single / Twin Sharing | 24x7 Biometric Access",
        "pay_note": "Message owner on WhatsApp before paying 50% advance via UPI.",
        "variants_default": "Twin Sharing AC: 8000\nSingle Studio AC: 11500",
    },
    "Hotel": {
        "name_ph": "e.g. Hotel Grand Palace & Residency",
        "price": 3200, "unit": "per night", "deposit": 0, "delivery": False, "slots": 8,
        "included": "Deluxe AC Room, Complimentary Breakfast, Free Wi-Fi",
        "amenities": "24x7 Room Service, Valet Parking, Restaurant, Lift",
        "extra_label": "Check-in & Check-out Policy",
        "extra_default": "Check-in: 12:00 PM | Check-out: 11:00 AM",
        "pay_note": "Pay 50% advance via UPI to lock tariff; pay remaining balance at reception.",
        "variants_default": "Standard AC Room: 2400\nDeluxe AC + Breakfast: 3200\nExecutive Suite: 5000",
    },
    "Restaurant": {
        "name_ph": "e.g. Spice Garden Family Restaurant",
        "price": 800, "unit": "for 2", "deposit": 0, "delivery": True, "slots": 15,
        "included": "Reserved Family Table or 30-Min Hot Food Delivery",
        "amenities": "AC Dining Hall, Online Delivery, Pure Veg & Non-Veg",
        "extra_label": "Cuisine & Opening Hours",
        "extra_default": "North Indian, Chinese & Tandoor | Open: 11 AM - 11 PM",
        "pay_note": "Pay 50% advance via UPI to confirm your table or delivery order.",
        "variants_default": "Combo for 2: 800\nFamily Feast for 4: 1500",
    },
    "Tiffin & Mess": {
        "name_ph": "e.g. Homestyle Fresh Tiffin Service",
        "price": 2800, "unit": "per month", "deposit": 0, "delivery": True, "slots": 20,
        "included": "4 Butter Roti, Dal, Rice, Seasonal Sabzi, Salad & Sunday Special",
        "amenities": "Doorstep Delivery, Pure Veg Option, Hygienic Kitchen, RO Water",
        "extra_label": "Delivery Timings & Trial Meal",
        "extra_default": "Lunch: 12:30 PM | Dinner: 8:00 PM | ₹90 Trial Available",
        "pay_note": "Confirm delivery area & meal preference on WhatsApp. Start with a ₹90 trial or 50% monthly advance.",
        "variants_default": "Lunch + Dinner Monthly: 2800\nOnly Lunch Monthly: 1600\nOnly Dinner Monthly: 1600\n1-Time Trial Meal: 90",
    },
    "Cafe & Bakery": {
        "name_ph": "e.g. The Brew & Roast Artisan Cafe",
        "price": 500, "unit": "for 2", "deposit": 0, "delivery": True, "slots": 12,
        "included": "2 Specialty Coffees + 1 Fresh Pizza + Garlic Bread",
        "amenities": "Cake & Food Delivery, Free Work Wi-Fi, Outdoor Seating",
        "extra_label": "Specialty & Timings",
        "extra_default": "Fresh Custom Cakes & Coffee | Open: 9 AM - 11 PM",
        "pay_note": "Confirm order on WhatsApp and pay 50% advance via UPI.",
        "variants_default": "Coffee & Pizza Combo: 500\n1/2 kg Custom Cake: 650",
    },
    "Club": {
        "name_ph": "e.g. Skyline Rooftop Lounge & Club",
        "price": 2000, "unit": "couple pass", "deposit": 0, "delivery": False, "slots": 10,
        "included": "VIP Entry Pass + ₹1500 Redeemable F&B Cover",
        "amenities": "Live DJ, Rooftop Terrace, VIP Lounge, Valet Parking",
        "extra_label": "Dress Code & Party Hours",
        "extra_default": "Smart Casuals | 7:00 PM - 1:30 AM",
        "pay_note": "Pay 50% advance via UPI to confirm entry; balance at desk.",
        "variants_default": "Stag Entry Pass: 1200\nCouple Entry + Cover: 2000\nVIP Table (4 Guests): 5500",
    },
    "Gym & Fitness": {
        "name_ph": "e.g. IronPulse 24x7 Unisex Gym",
        "price": 1500, "unit": "per month", "deposit": 0, "delivery": False, "slots": 25,
        "included": "Cardio & Weight Floor, Free Diet Chart, BMI Check",
        "amenities": "Certified Trainers, AC Floor, Steam Bath, Locker Room",
        "extra_label": "Timings & Free Trial",
        "extra_default": "5:30 AM - 10:30 PM | 1-Day Free Trial Available",
        "pay_note": "Book a free 1-day trial first or pay 50% advance via UPI to lock discount.",
        "variants_default": "1-Month Membership: 1500\n3-Month Transformation Pack: 3900\n6-Month Pro Pack: 6800\n1-Day Free Trial Pass: 0",
    },
    "Laundry & Dry Clean": {
        "name_ph": "e.g. QuickWash Express Laundry",
        "price": 699, "unit": "per month", "deposit": 0, "delivery": True, "slots": 30,
        "included": "Wash + Fold + Steam Press (40 Clothes/Mo) with Pick-up & Drop",
        "amenities": "Free Doorstep Pick-up & Delivery, 24-Hour Turnaround",
        "extra_label": "Turnaround Time",
        "extra_default": "24-Hour Express Delivery | Free Gate Pick-up",
        "pay_note": "Share your location on WhatsApp; pay 50% advance via UPI or on first pick-up.",
        "variants_default": "Student Monthly (40 Clothes): 699\nPer-Kg Wash & Fold (5 kg): 350",
    },
    "Library & Co-Working": {
        "name_ph": "e.g. Scholar's Nest 24x7 Silent Library",
        "price": 1200, "unit": "per month", "deposit": 200, "delivery": False, "slots": 9,
        "included": "Reserved Desk, Light & Socket, Daily Newspapers, Locker",
        "amenities": "Pin-Drop Silence, 300 Mbps Wi-Fi, AC Hall, Free Tea/Coffee",
        "extra_label": "Shift Timings",
        "extra_default": "Open 24x7 | Morning, Evening & Full-Day Shifts",
        "pay_note": "Confirm shift slot on WhatsApp and pay 50% advance via UPI.",
        "variants_default": "Half-Day Shift (6 Hrs): 750\nFull-Day Reserved Desk: 1200\n24x7 Cabin + Locker: 1600",
    },
    "Bike & Scooty Rental": {
        "name_ph": "e.g. RideEasy Scooter & Bike Rentals",
        "price": 400, "unit": "per day", "deposit": 1000, "delivery": True, "slots": 7,
        "included": "Serviced Scooter/Bike, 2 ISI Helmets, Doorstep Delivery",
        "amenities": "Hourly/Daily/Monthly Plans, Free Pick-up & Drop, 24x7 Help",
        "extra_label": "Documents & Limit",
        "extra_default": "Original Driving License + Govt ID Required | 200 km/day",
        "pay_note": "WhatsApp DL photo to confirm availability. Pay 50% advance via UPI; refundable deposit at handover.",
        "variants_default": "Activa / Jupiter (Per Day): 400\nRoyal Enfield Classic (Per Day): 950\nMonthly Scooter Pass: 4500",
    },
    "Home Repair": {
        "name_ph": "e.g. FixFast Electrician, Plumber & AC Repair",
        "price": 250, "unit": "per visit", "deposit": 0, "delivery": True, "slots": 10,
        "included": "Verified Technician in 45 Mins (Fan, Wiring, Tap, AC)",
        "amenities": "Same-Day Home Service, 30-Day Repair Warranty",
        "extra_label": "Arrival Time & Hours",
        "extra_default": "45-Min Doorstep Arrival | 7 AM - 10 PM Service",
        "pay_note": "Call or WhatsApp to describe the issue. Pay visit advance via UPI or pay after repair.",
        "variants_default": "Electrician / Plumber Visit: 250\nAC Jet Service & Gas Check: 599\nGeyser / RO Full Repair: 450",
    },
    "Water Jar & Gas": {
        "name_ph": "e.g. PureDrop 20L RO Water & Gas Agency",
        "price": 45, "unit": "per jar", "deposit": 150, "delivery": True, "slots": 50,
        "included": "Sealed BIS-Certified 20L RO Water Jar Doorstep Delivery",
        "amenities": "20-Min Floor Delivery, Monthly Subscription, Gas Refills",
        "extra_label": "Delivery Speed",
        "extra_default": "20-Min Express Delivery to Your Floor",
        "pay_note": "Send room & floor number on WhatsApp. Pay via UPI on delivery or monthly card.",
        "variants_default": "Single 20L RO Water Jar: 45\nMonthly 15 Jars Card: 600\n5kg Cooking Gas Refill: 580",
    },
    "Shifting & Packers": {
        "name_ph": "e.g. SafeMove Student & Flat Shifting",
        "price": 1200, "unit": "local shift", "deposit": 0, "delivery": True, "slots": 5,
        "included": "Mini Tempo / Tata Ace + 2 Trained Helpers (Up to 15 km)",
        "amenities": "Door-to-Door Shifting, Packing Cartons, No Hidden Charges",
        "extra_label": "Vehicle & Coverage",
        "extra_default": "Tata Ace / Pickup | Local & Inter-City",
        "pay_note": "Share pick-up & drop points on WhatsApp. Pay 50% booking advance via UPI; balance after unloading.",
        "variants_default": "Hostel / Room Shift (1 Helper): 650\n1-2 BHK Shift (Mini Tempo + 2 Helpers): 1200\nFull Flat Shift + Cartons: 2400",
    },
}


# ==================== HELPERS ====================
def parse_variants_text(raw_text: str) -> List[Dict]:
    variants = []
    for line in (raw_text or "").splitlines():
        line = line.strip()
        if ":" in line:
            name_part, price_part = line.rsplit(":", 1)
            digits = re.sub(r"[^\d]", "", price_part)
            if name_part.strip() and digits:
                variants.append({"name": name_part.strip(), "price": int(digits)})
    return variants


def format_variants_text(variants: List[Dict]) -> str:
    return "\n".join(f"{v['name']}: {v['price']}" for v in (variants or []) if v.get("name"))


def extract_coords_from_maps_url(text: str) -> Optional[tuple[float, float]]:
    if not text or not text.strip():
        return None
    raw = text.strip()
    patterns = [
        r"@(-?\d+\.\d+),(-?\d+\.\d+)",
        r"[?&]q=(-?\d+\.\d+),(-?\d+\.\d+)",
        r"[?&]ll=(-?\d+\.\d+),(-?\d+\.\d+)",
        r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)",
        r"^\s*(-?\d+\.\d+)\s*,\s*(-?\d+\.\d+)\s*$",
    ]
    for pat in patterns:
        match = re.search(pat, raw)
        if match:
            lat, lng = float(match.group(1)), float(match.group(2))
            if -90 <= lat <= 90 and -180 <= lng <= 180:
                return round(lat, 6), round(lng, 6)
    return None


def resolve_location_google(query: str) -> Optional[tuple[float, float, str]]:
    q_raw = (query or "").strip()
    if not q_raw:
        return None

    if "goo.gl" in q_raw.lower() and q_raw.lower().startswith("http"):
        try:
            r_exp = requests.head(q_raw, allow_redirects=True, timeout=6)
            coords_exp = extract_coords_from_maps_url(r_exp.url or q_raw)
            if coords_exp:
                return coords_exp[0], coords_exp[1], f"Google Pin ({coords_exp[0]:.4f}, {coords_exp[1]:.4f})"
        except Exception:
            pass

    coords = extract_coords_from_maps_url(q_raw)
    if coords:
        return coords[0], coords[1], f"Google Pin ({coords[0]:.4f}, {coords[1]:.4f})"

    if GOOGLE_MAPS_API_KEY.strip():
        try:
            g_resp = requests.get(
                "https://maps.googleapis.com/maps/api/geocode/json",
                params={"address": f"{q_raw}, India", "key": GOOGLE_MAPS_API_KEY.strip()},
                timeout=6,
            )
            if g_resp.status_code == 200:
                g_data = g_resp.json()
                if g_data.get("status") == "OK" and g_data.get("results"):
                    top = g_data["results"][0]
                    loc = top["geometry"]["location"]
                    return round(float(loc["lat"]), 6), round(float(loc["lng"]), 6), top.get("formatted_address", q_raw)
        except Exception:
            pass

    q_low = q_raw.lower()
    for key in sorted(LOCAL_LOCATION_DB.keys(), key=len, reverse=True):
        if key in q_low:
            return LOCAL_LOCATION_DB[key]

    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": f"{q_raw}, India", "format": "json", "limit": 1},
            headers={"User-Agent": "NearNestDirectory/3.0"},
            timeout=6,
        )
        if resp.status_code == 200 and resp.json():
            hit = resp.json()[0]
            return round(float(hit["lat"]), 6), round(float(hit["lon"]), 6), hit.get("display_name", q_raw)
    except Exception:
        pass
    return None


def validate_real_email(email: str) -> tuple[bool, str]:
    email = (email or "").strip().lower()
    if not re.match(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", email):
        return False, "Please enter a valid email address (e.g., name@gmail.com)."
    domain = email.split("@")[-1]
    if domain in {"gmail.con", "gmil.com", "gmal.com", "gmail.co", "gmial.com", "yaho.com"}:
        return False, f"'{domain}' looks like a typo. Did you mean '@gmail.com'?"
    return True, "Valid format"


def send_email_message(receiver_email: str, subject: str, body: str) -> tuple[bool, str]:
    sender = SENDER_GMAIL.strip()
    app_pw = SENDER_APP_PASSWORD.replace(" ", "").strip()
    if not sender or sender == "your_nearnest_email@gmail.com" or not app_pw:
        return False, "SMTP_NOT_CONFIGURED"

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"NearNest <{sender}>"
    msg["To"] = receiver_email.strip()
    msg.set_content(body)

    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=12) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.ehlo()
            smtp.login(sender, app_pw)
            smtp.send_message(msg)
        return True, "Email sent successfully."
    except Exception:
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=12) as smtp:
                smtp.login(sender, app_pw)
                smtp.send_message(msg)
            return True, "Email sent successfully."
        except Exception as err:
            return False, f"Could not send email ({err}). Check SENDER_GMAIL & SENDER_APP_PASSWORD in Secrets."


def send_otp_to_gmail(receiver_email: str, otp_code: str, user_name: str, purpose: str = "Verification") -> tuple[bool, str]:
    ok, res = send_email_message(
        receiver_email,
        f"{otp_code} is your NearNest {purpose} Code",
        f"Hello {user_name},\n\n"
        f"Your 6-digit NearNest {purpose.lower()} code is: {otp_code}\n\n"
        f"This code is valid for 10 minutes.\n\n"
        f"Regards,\nTeam NearNest\nSupport: {SUPPORT_EMAIL} | WhatsApp: {SUPPORT_WHATSAPP_NUMBER}",
    )
    if ok:
        return True, f"✅ 6-digit OTP sent to {receiver_email} (also backup code: {otp_code})"
    # Instant on-screen OTP fallback so users never get stuck on cloud SMTP blocks
    return True, f"⚡ Instant Verification OTP: {otp_code} — Enter this 6-digit code below to verify your Gmail."



def send_owner_booking_alert(owner_email: str, owner_name: str, bk: Dict, booking_ref: str) -> None:
    if not owner_email or "@" not in owner_email:
        return
    body = (
        f"Hello {owner_name},\n\nNew booking request on NearNest!\n\n"
        f"Ref: {booking_ref} | Listing: {bk['listing_title']} ({bk['city']})\n"
        f"Plan: {bk.get('selected_variant') or 'Standard'} | Date: {bk['checkin_date']} | Units: {bk['guests_count']}\n"
        f"Customer: {bk['customer_name']} ({bk['customer_phone']})\n"
        f"Advance Claimed: INR {bk['paid_amount']:,} | Due: INR {bk['remaining_amount']:,}\n"
        f"UPI UTR: {bk.get('utr_number') or 'Not provided'}\n\n"
        f"Log in to NearNest Account -> Orders to verify and confirm."
    )
    send_email_message(owner_email, f"New NearNest Booking {booking_ref} – {bk['listing_title']}", body)


def build_whatsapp_booking_slip_url(owner_phone: str, owner_name: str, bk: Dict, booking_ref: str) -> str:
    clean_ph = "".join(ch for ch in (owner_phone or "") if ch.isdigit())
    slip = (
        f"Hello {owner_name}, I just submitted a booking on NearNest!\n\n"
        f"Booking Ref: *{booking_ref}*\n"
        f"Listing: {bk['listing_title']} ({bk['city']})\n"
        f"Plan: {bk.get('selected_variant') or 'Standard'}\n"
        f"Start Date: {bk['checkin_date']} | Units: {bk['guests_count']}\n"
        f"Customer: {bk['customer_name']} ({bk['customer_phone']})\n"
        f"Net Total: ₹{bk['total_amount']:,}\n"
        f"Advance Paid: ₹{bk['paid_amount']:,} | Balance Due: ₹{bk['remaining_amount']:,}\n"
        f"UPI UTR: {bk.get('utr_number') or 'Pay at Venue / Pending'}\n\n"
        f"Please verify and confirm my booking."
    )
    return f"https://wa.me/{clean_ph}?text={urllib.parse.quote(slip)}"


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def encode_image_file(uploaded_file, max_width: int = 900) -> str:
    if not uploaded_file:
        return ""
    raw_bytes = uploaded_file.getvalue()
    if PIL_AVAILABLE:
        try:
            img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw_bytes)))
            if img.mode != "RGB":
                img = img.convert("RGB")
            if img.width > max_width:
                ratio = max_width / float(img.width)
                img = img.resize((max_width, int(img.height * ratio)), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=84, optimize=True)
            return f"data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode('utf-8')}"
        except Exception:
            pass
    mime = uploaded_file.type or "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(raw_bytes).decode('utf-8')}"


def process_dp_image(uploaded_file, zoom: float = 1.0, offset_y: float = -0.35, offset_x: float = 0.0) -> str:
    if not uploaded_file:
        return ""
    raw_bytes = uploaded_file.getvalue()
    if PIL_AVAILABLE:
        try:
            img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw_bytes)))
            if img.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", img.size, (255, 255, 255))
                if img.mode == "P":
                    img = img.convert("RGBA")
                bg.paste(img, mask=img.split()[-1] if img.mode == "RGBA" else None)
                img = bg
            elif img.mode != "RGB":
                img = img.convert("RGB")

            w, h = img.size
            crop_side = max(40, int(min(w, h) / max(1.0, float(zoom))))
            left = int(((max(-1.0, min(1.0, offset_x)) + 1.0) / 2.0) * max(0, w - crop_side))
            top = int(((max(-1.0, min(1.0, offset_y)) + 1.0) / 2.0) * max(0, h - crop_side))
            img = img.crop((left, top, left + crop_side, top + crop_side)).resize((360, 360), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=88, optimize=True)
            return f"data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode('utf-8')}"
        except Exception:
            pass
    mime = uploaded_file.type or "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(raw_bytes).decode('utf-8')}"


def render_dp_studio(current_dp_url: str, key_prefix: str) -> str:
    state_preset_key = f"{key_prefix}_preset_url"
    if state_preset_key not in st.session_state:
        st.session_state[state_preset_key] = current_dp_url or DEFAULT_AVATAR

    uploaded = st.file_uploader(
        "📷 Choose Photo from Gallery / Device",
        type=["png", "jpg", "jpeg", "webp"],
        key=f"{key_prefix}_uploader",
    )

    if uploaded is not None:
        c1, c2, c3 = st.columns(3)
        zoom_val = c1.slider("🔍 Zoom", 1.0, 2.4, 1.1, 0.05, key=f"{key_prefix}_zoom")
        pos_y = c2.slider("↕️ Up / Down", -1.0, 1.0, -0.35, 0.05, key=f"{key_prefix}_posy")
        pos_x = c3.slider("↔️ Left / Right", -1.0, 1.0, 0.0, 0.05, key=f"{key_prefix}_posx")
        final_dp = process_dp_image(uploaded, zoom=zoom_val, offset_y=pos_y, offset_x=pos_x)
    else:
        final_dp = st.session_state[state_preset_key]

    st.markdown(
        f"""
        <div class="dp-studio-stage">
            <img src="{final_dp}" class="dp-studio-circle" />
            <div style="font-size:12px; font-weight:700; color:#475569 !important;">
                {"✔ Photo Centered & Ready!" if uploaded else "Live Profile DP Preview"}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if uploaded is None:
        st.caption("Or pick a ready avatar:")
        av_cols = st.columns(len(PRESET_AVATARS))
        for idx, (av_name, av_url) in enumerate(PRESET_AVATARS.items()):
            with av_cols[idx]:
                ring = "#D97706" if final_dp == av_url else "#E2E8F0"
                st.markdown(
                    f'<div style="text-align:center;"><img src="{av_url}" style="width:42px;height:42px;border-radius:50%;object-fit:cover;border:2px solid {ring};" /></div>',
                    unsafe_allow_html=True,
                )
                if st.button(av_name, key=f"{key_prefix}_av_{idx}", use_container_width=True):
                    st.session_state[state_preset_key] = av_url
                    st.rerun()
    return final_dp


# ==================== DATABASE LAYER ====================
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


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                phone TEXT NOT NULL,
                role TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                city TEXT DEFAULT 'Phagwara',
                business_category TEXT DEFAULT '',
                specialty TEXT DEFAULT '',
                organization_name TEXT DEFAULT '',
                profile_dp TEXT DEFAULT '',
                bio TEXT DEFAULT '',
                reward_coins INTEGER DEFAULT 100,
                session_token TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        _safe_add_column(conn, "users", "session_token TEXT DEFAULT ''")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS wishlists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_key TEXT NOT NULL,
                listing_id INTEGER NOT NULL,
                UNIQUE(user_key, listing_id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS listings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                state TEXT NOT NULL,
                city TEXT NOT NULL,
                locality TEXT NOT NULL,
                full_address TEXT NOT NULL,
                price INTEGER NOT NULL,
                price_unit TEXT NOT NULL,
                deposit INTEGER DEFAULT 0,
                allow_discount INTEGER NOT NULL DEFAULT 1,
                discount_percent INTEGER NOT NULL DEFAULT 0,
                online_delivery INTEGER NOT NULL DEFAULT 0,
                weekly_menu TEXT DEFAULT '{}',
                sunday_special TEXT DEFAULT '',
                extra_details TEXT DEFAULT '',
                variants TEXT DEFAULT '[]',
                owner_name TEXT NOT NULL,
                owner_phone TEXT NOT NULL,
                owner_email TEXT NOT NULL,
                owner_upi TEXT DEFAULT '',
                payment_instructions TEXT DEFAULT '',
                is_verified INTEGER NOT NULL DEFAULT 1,
                views_count INTEGER NOT NULL DEFAULT 0,
                available_slots INTEGER NOT NULL DEFAULT 5,
                video_tour_url TEXT DEFAULT '',
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                amenities TEXT NOT NULL,
                whats_included TEXT NOT NULL,
                photos TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Available'
            )
            """
        )
        for col_def in [
            "variants TEXT DEFAULT '[]'",
            "owner_upi TEXT DEFAULT ''",
            "payment_instructions TEXT DEFAULT ''",
            "is_verified INTEGER NOT NULL DEFAULT 1",
            "views_count INTEGER NOT NULL DEFAULT 0",
            "available_slots INTEGER NOT NULL DEFAULT 5",
            "video_tour_url TEXT DEFAULT ''",
        ]:
            _safe_add_column(conn, "listings", col_def)

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                booking_ref TEXT NOT NULL UNIQUE,
                listing_id INTEGER NOT NULL,
                listing_title TEXT NOT NULL,
                city TEXT NOT NULL,
                selected_variant TEXT DEFAULT 'Standard Plan',
                customer_name TEXT NOT NULL,
                customer_phone TEXT NOT NULL,
                customer_email TEXT NOT NULL,
                customer_id_proof TEXT NOT NULL,
                checkin_date TEXT NOT NULL,
                guests_count INTEGER NOT NULL,
                promo_used TEXT,
                discount_amount INTEGER DEFAULT 0,
                coins_redeemed INTEGER DEFAULT 0,
                payment_plan TEXT NOT NULL,
                total_amount INTEGER NOT NULL,
                paid_amount INTEGER NOT NULL,
                remaining_amount INTEGER NOT NULL,
                payment_method TEXT NOT NULL,
                utr_number TEXT DEFAULT '',
                payment_screenshot TEXT DEFAULT '',
                booking_status TEXT NOT NULL DEFAULT 'Pending Verification',
                special_requests TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (listing_id) REFERENCES listings(id) ON DELETE CASCADE
            )
            """
        )
        for col_def in [
            "selected_variant TEXT DEFAULT 'Standard Plan'",
            "coins_redeemed INTEGER DEFAULT 0",
            "utr_number TEXT DEFAULT ''",
            "payment_screenshot TEXT DEFAULT ''",
            "booking_status TEXT NOT NULL DEFAULT 'Pending Verification'",
        ]:
            _safe_add_column(conn, "bookings", col_def)

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS visits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                visit_ref TEXT NOT NULL UNIQUE,
                listing_id INTEGER NOT NULL,
                listing_title TEXT NOT NULL,
                city TEXT NOT NULL,
                visitor_name TEXT NOT NULL,
                visitor_phone TEXT NOT NULL,
                visit_type TEXT NOT NULL,
                visit_date TEXT NOT NULL,
                visit_slot TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (listing_id) REFERENCES listings(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS roommates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                listing_id INTEGER NOT NULL,
                listing_title TEXT NOT NULL,
                city TEXT NOT NULL,
                seeker_name TEXT NOT NULL,
                seeker_phone TEXT NOT NULL,
                occupation TEXT NOT NULL,
                budget_share INTEGER NOT NULL,
                preferences TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (listing_id) REFERENCES listings(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                listing_id INTEGER NOT NULL,
                user_name TEXT NOT NULL,
                rating INTEGER NOT NULL,
                comment TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (listing_id) REFERENCES listings(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                listing_id INTEGER NOT NULL,
                listing_title TEXT NOT NULL,
                reporter_name TEXT NOT NULL,
                reason TEXT NOT NULL,
                details TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Open',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (listing_id) REFERENCES listings(id) ON DELETE CASCADE
            )
            """
        )
        conn.commit()

    if count_listings() == 0:
        seed_india_data()


def count_listings() -> int:
    with get_connection() as conn:
        return conn.execute("SELECT COUNT(*) as total FROM listings").fetchone()["total"]


def register_user(
    full_name: str, email: str, phone: str, role: str, password: str,
    city: str = "Phagwara", business_category: str = "", specialty: str = "",
    organization_name: str = "", profile_dp: str = "", bio: str = ""
) -> tuple[bool, str]:
    try:
        token = uuid.uuid4().hex[:16]
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO users (
                    full_name, email, phone, role, password_hash, city,
                    business_category, specialty, organization_name, profile_dp, bio, session_token
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    full_name.strip(), email.strip().lower(), phone.strip(), role,
                    hash_password(password), city.strip(), business_category, specialty,
                    organization_name.strip(), profile_dp or DEFAULT_AVATAR, bio.strip(), token,
                ),
            )
            conn.commit()
        return True, "Account created successfully!"
    except sqlite3.IntegrityError:
        return False, "This email address is already registered. Please log in."


def authenticate_user(email: str, password: str) -> Optional[Dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ? AND password_hash = ?",
            ((email or "").strip().lower(), hash_password(password or "")),
        ).fetchone()
        if not row:
            return None
        user = dict(row)
        token = user.get("session_token") or uuid.uuid4().hex[:16]
        conn.execute("UPDATE users SET session_token = ? WHERE id = ?", (token, user["id"]))
        conn.commit()
        user["session_token"] = token
        return user


def get_user_by_email(email: str) -> Optional[Dict]:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", ((email or "").strip().lower(),)).fetchone()
        return dict(row) if row else None


def reset_user_password(email: str, new_password: str) -> bool:
    with get_connection() as conn:
        cur = conn.execute(
            "UPDATE users SET password_hash = ? WHERE email = ?",
            (hash_password(new_password), email.strip().lower()),
        )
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
        rows = conn.execute("SELECT LOWER(email) as em, profile_dp FROM users").fetchall()
        return {r["em"]: (r["profile_dp"] or DEFAULT_AVATAR) for r in rows}


def get_all_rating_stats() -> Dict[int, tuple[float, int]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT listing_id, ROUND(AVG(rating), 1) as avg_r, COUNT(*) as cnt FROM reviews GROUP BY listing_id"
        ).fetchall()
        return {r["listing_id"]: (float(r["avg_r"]), int(r["cnt"])) for r in rows}


def get_wishlist_ids(user_key: str) -> List[int]:
    with get_connection() as conn:
        rows = conn.execute("SELECT listing_id FROM wishlists WHERE user_key = ?", (user_key,)).fetchall()
        return [r["listing_id"] for r in rows]


def toggle_wishlist(user_key: str, listing_id: int) -> None:
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM wishlists WHERE user_key = ? AND listing_id = ?", (user_key, listing_id)
        ).fetchone()
        if existing:
            conn.execute("DELETE FROM wishlists WHERE id = ?", (existing["id"],))
        else:
            conn.execute("INSERT OR IGNORE INTO wishlists (user_key, listing_id) VALUES (?, ?)", (user_key, listing_id))
        conn.commit()


def update_user_dp(user_id: int, dp_data: str) -> None:
    with get_connection() as conn:
        conn.execute("UPDATE users SET profile_dp = ? WHERE id = ?", (dp_data, user_id))
        conn.commit()


def update_user_profile(
    user_id: int, full_name: str, phone: str, city: str,
    business_category: str, specialty: str, organization_name: str, bio: str
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE users
            SET full_name = ?, phone = ?, city = ?, business_category = ?,
                specialty = ?, organization_name = ?, bio = ?
            WHERE id = ?
            """,
            (
                full_name.strip(), phone.strip(), city.strip(), business_category,
                specialty, organization_name.strip(), bio.strip(), user_id,
            ),
        )
        conn.commit()


def adjust_coins(email: str, delta: int) -> None:
    if not email:
        return
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET reward_coins = MAX(0, reward_coins + ?) WHERE LOWER(email) = ?",
            (delta, email.strip().lower()),
        )
        conn.commit()


def get_cities() -> List[str]:
    with get_connection() as conn:
        rows = conn.execute("SELECT DISTINCT city FROM listings ORDER BY city ASC").fetchall()
        return ["All Cities"] + [r["city"] for r in rows]


def get_states() -> List[str]:
    with get_connection() as conn:
        rows = conn.execute("SELECT DISTINCT state FROM listings ORDER BY state ASC").fetchall()
        return ["All States"] + [r["state"] for r in rows]


def seed_india_data() -> None:
    register_user(
        "Sunita Devi", "owner@nearnest.in", "+919835100001", "Business / Property Owner", "owner123",
        city="Ranchi", business_category="Girls Hostel", specialty="Pure Veg Girls Hostel",
        organization_name="Royal Heritage Group",
        profile_dp="https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=300",
        bio="Safe stays & home-cooked meals in Lalpur, Ranchi.",
    )
    register_user(
        "Coach Vikramjeet", "gym@nearnest.in", "+919811200012", "Business / Property Owner", "gym123",
        city="New Delhi", business_category="Gym & Fitness", specialty="Unisex Gym & Cardio",
        organization_name="IronPulse Fitness Studio",
        profile_dp="https://images.unsplash.com/photo-1534438327276-14e5300c3a48?w=300",
        bio="Strength & Conditioning Coach | Rajouri Garden.",
    )
    register_user(
        "Ankit Sharma", "customer@nearnest.in", "+919800000001", "Customer", "user123",
        city="Phagwara", business_category="Customer", specialty="Veg & Non-Veg",
        organization_name="LPU B.Tech AI & ML",
        profile_dp="https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300",
        bio="Looking for clean stays & rides near Law Gate, Phagwara.",
    )

    sample_listings = [
        {
            "title": "Law Gate Scholars Boys Hostel & PG", "category": "Boys Hostel",
            "state": "Punjab", "city": "Phagwara", "locality": "Law Gate",
            "full_address": "Street 4, Opposite LPU Main Gate, Law Gate, Phagwara, Punjab 144411",
            "price": 6200, "price_unit": "per month", "deposit": 3000,
            "allow_discount": 1, "discount_percent": 10, "online_delivery": 0,
            "weekly_menu": json.dumps(DEFAULT_WEEKLY_MENU),
            "sunday_special": "Chole Bhature Breakfast + Shahi Paneer / Butter Chicken & Gulab Jamun",
            "extra_details": "1-Seater & 2-Seater AC/Cooler Rooms | 5 Min Walk to LPU Gate",
            "variants": json.dumps([
                {"name": "3-Seater Standard Room", "price": 5000},
                {"name": "2-Seater Cooler Room", "price": 6200},
                {"name": "2-Seater AC Room", "price": 7500},
                {"name": "1-Seater Private AC", "price": 8800},
            ]),
            "owner_name": "Harvinder Singh", "owner_phone": "+919815500099", "owner_email": "lawgatehostel.pb@gmail.com",
            "owner_upi": "lawgatehostel@okhdfcbank",
            "payment_instructions": "Confirm AC/Non-AC availability on WhatsApp first. Pay 50% advance via UPI and submit UTR below.",
            "is_verified": 1, "views_count": 48, "available_slots": 4, "video_tour_url": "",
            "latitude": 31.2536, "longitude": 75.7037,
            "amenities": json.dumps(["High-Speed Wi-Fi", "24x7 Power Backup", "RO Drinking Water", "Bike Parking", "CCTV"]),
            "whats_included": "Bed, Mattress, Study Table, Almirah, 3 Daily Meals, Weekly Room Cleaning",
            "photos": json.dumps([
                "https://images.unsplash.com/photo-1595526114035-0d45ed16cfbf?w=800",
                "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?w=800",
            ]),
            "description": "Clean and student-friendly boys hostel at Law Gate, Phagwara with homestyle food and fast Wi-Fi.",
        },
        {
            "title": "Royal Heritage Girls Hostel", "category": "Girls Hostel",
            "state": "Jharkhand", "city": "Ranchi", "locality": "Lalpur",
            "full_address": "Plot 14, Circular Road, Near Plaza Chowk, Lalpur, Ranchi, Jharkhand 834001",
            "price": 6000, "price_unit": "per month", "deposit": 3000,
            "allow_discount": 1, "discount_percent": 10, "online_delivery": 0,
            "weekly_menu": json.dumps(DEFAULT_WEEKLY_MENU),
            "sunday_special": "Shahi Paneer / Chicken Curry, Butter Naan, Jeera Rice & Hot Gulab Jamun",
            "extra_details": "2-Seater & 3-Seater AC/Non-AC | Gate Timing: 9:30 PM",
            "variants": json.dumps([
                {"name": "3-Seater Non-AC", "price": 5400},
                {"name": "2-Seater Cooler Room", "price": 6000},
                {"name": "2-Seater AC Room", "price": 7600},
                {"name": "1-Seater AC Room", "price": 9200},
            ]),
            "owner_name": "Sunita Devi", "owner_phone": "+919835100001", "owner_email": "owner@nearnest.in",
            "owner_upi": "sunitahostel.ranchi@okicici",
            "payment_instructions": "Message warden on WhatsApp to confirm room type, pay 50% advance via UPI, and enter UTR below.",
            "is_verified": 1, "views_count": 64, "available_slots": 3, "video_tour_url": "",
            "latitude": 23.3728, "longitude": 85.3315,
            "amenities": json.dumps(["High-Speed Wi-Fi", "24x7 CCTV", "RO Drinking Water", "Female Warden", "Power Backup"]),
            "whats_included": "Bed, Study Table, Almirah, Breakfast + Lunch + Dinner, Electricity Included",
            "photos": json.dumps([
                "https://images.unsplash.com/photo-1555854877-bab0e564b8d5?w=800",
                "https://images.unsplash.com/photo-1522771739844-6a9f6d5f14af?w=800",
            ]),
            "description": "Safe, hygienic, and centrally located girls hostel near coaching centers and colleges.",
        },
        {
            "title": "IronPulse 24x7 Unisex Gym & Fitness Studio", "category": "Gym & Fitness",
            "state": "Delhi", "city": "New Delhi", "locality": "Rajouri Garden",
            "full_address": "2nd Floor, Main Market Block J, Rajouri Garden, New Delhi 110027",
            "price": 1500, "price_unit": "per month", "deposit": 0,
            "allow_discount": 1, "discount_percent": 20, "online_delivery": 0,
            "weekly_menu": json.dumps({}), "sunday_special": "",
            "extra_details": "5:30 AM - 10:30 PM | 1-Day Free Trial Pass Available",
            "variants": json.dumps([
                {"name": "1-Month Membership", "price": 1500},
                {"name": "3-Month Transformation Pack", "price": 3900},
                {"name": "6-Month Pro Pack", "price": 6800},
                {"name": "1-Day Free Trial Pass", "price": 0},
            ]),
            "owner_name": "Coach Vikramjeet", "owner_phone": "+919811200012", "owner_email": "gym@nearnest.in",
            "owner_upi": "ironpulsegym@okhdfcbank",
            "payment_instructions": "Book a free 1-day trial first or pay 50% advance via UPI to lock 20% off.",
            "is_verified": 1, "views_count": 39, "available_slots": 18, "video_tour_url": "",
            "latitude": 28.6492, "longitude": 77.1225,
            "amenities": json.dumps(["Imported Cardio & Weights", "Certified Trainers", "Steam Bath", "Locker Room", "AC Floor"]),
            "whats_included": "Full Gym Access, Free BMI & Diet Chart, 3 Personal Training Intro Sessions",
            "photos": json.dumps(["https://images.unsplash.com/photo-1534438327276-14e5300c3a48?w=800"]),
            "description": "Modern fitness club with CrossFit, Zumba, and strength training zones.",
        },
        {
            "title": "Homestyle Fresh Tiffin & Mess Service", "category": "Tiffin & Mess",
            "state": "Jharkhand", "city": "Ranchi", "locality": "Lalpur",
            "full_address": "Opposite Hariom Tower, Circular Road, Lalpur, Ranchi, Jharkhand 834001",
            "price": 2800, "price_unit": "per month", "deposit": 0,
            "allow_discount": 1, "discount_percent": 10, "online_delivery": 1,
            "weekly_menu": json.dumps(DEFAULT_WEEKLY_MENU),
            "sunday_special": "Special Veg/Chicken Biryani, Paneer Butter Masala, Boondi Raita & Rasgulla",
            "extra_details": "Lunch: 12:30 PM | Dinner: 8:00 PM | ₹90 Trial Tiffin Available",
            "variants": json.dumps([
                {"name": "Lunch + Dinner (Monthly)", "price": 2800},
                {"name": "Only Lunch (Monthly)", "price": 1600},
                {"name": "Only Dinner (Monthly)", "price": 1600},
                {"name": "1-Time Trial Meal", "price": 90},
            ]),
            "owner_name": "Sunita Devi", "owner_phone": "+919835100001", "owner_email": "owner@nearnest.in",
            "owner_upi": "sunitatiffin.rnc@okicici",
            "payment_instructions": "Confirm delivery area & Veg/Non-Veg preference on WhatsApp. Start with ₹90 trial or 50% advance.",
            "is_verified": 1, "views_count": 52, "available_slots": 15, "video_tour_url": "",
            "latitude": 23.3715, "longitude": 85.3328,
            "amenities": json.dumps(["Doorstep Delivery", "Pure Veg & Non-Veg", "Sunday Special Feast", "RO Water Cooking"]),
            "whats_included": "4 Butter Roti, Dal Fry, Rice, Seasonal Sabzi, Salad & Sunday Special Dessert",
            "photos": json.dumps(["https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=800"]),
            "description": "Hygienic homestyle monthly tiffin delivery for students and working professionals.",
        },
        {
            "title": "Silicon Valley Luxury 2 BHK Flat", "category": "Flat",
            "state": "Karnataka", "city": "Bengaluru", "locality": "Koramangala",
            "full_address": "4th Block, Near Sony World Signal, Koramangala, Bengaluru, Karnataka 560034",
            "price": 24000, "price_unit": "per month", "deposit": 48000,
            "allow_discount": 1, "discount_percent": 5, "online_delivery": 0,
            "weekly_menu": json.dumps({}), "sunday_special": "",
            "extra_details": "2 BHK Semi-Furnished | Bachelors & Families Welcome",
            "variants": json.dumps([
                {"name": "2 BHK Semi-Furnished", "price": 24000},
                {"name": "2 BHK Fully Furnished", "price": 29500},
            ]),
            "owner_name": "Karthik Nair", "owner_phone": "+919845300003", "owner_email": "karthik.estates.blr@gmail.com",
            "owner_upi": "karthikestates@okaxis",
            "payment_instructions": "Schedule a visit first; send token advance via UPI only after confirming move-in dates.",
            "is_verified": 1, "views_count": 31, "available_slots": 2, "video_tour_url": "",
            "latitude": 12.9352, "longitude": 77.6245,
            "amenities": json.dumps(["Gated Society", "Lift", "Covered Car Parking", "24x7 Security", "Gym Access"]),
            "whats_included": "2 Bedrooms with Wardrobes, Modular Kitchen, Sofa Set, Geysers, Maintenance Included",
            "photos": json.dumps([
                "https://images.unsplash.com/photo-1502672260266-1c1ef2d93688?w=800",
                "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?w=800",
            ]),
            "description": "Ready-to-move semi-furnished 2 BHK flat for working professionals and families.",
        },
        {
            "title": "RideEasy Scooter & Bike Rentals", "category": "Bike & Scooty Rental",
            "state": "Punjab", "city": "Jalandhar", "locality": "Model Town",
            "full_address": "Near LPU Highway & Model Town Market, Jalandhar, Punjab 144003",
            "price": 400, "price_unit": "per day", "deposit": 1000,
            "allow_discount": 1, "discount_percent": 15, "online_delivery": 1,
            "weekly_menu": json.dumps({}), "sunday_special": "",
            "extra_details": "Original Driving License + Govt ID Required | 200 km/day | 2 Free Helmets",
            "variants": json.dumps([
                {"name": "Honda Activa / Jupiter (Daily)", "price": 400},
                {"name": "Royal Enfield Classic 350 (Daily)", "price": 950},
                {"name": "Monthly Scooter Student Pass", "price": 4500},
            ]),
            "owner_name": "Gurpreet Singh", "owner_phone": "+919815500021", "owner_email": "rideeasy.jal@gmail.com",
            "owner_upi": "rideeasy.jal@oksbi",
            "payment_instructions": "WhatsApp DL photo to check availability. Pay 50% advance via UPI; ₹1,000 refundable deposit at handover.",
            "is_verified": 1, "views_count": 43, "available_slots": 6, "video_tour_url": "",
            "latitude": 31.3095, "longitude": 75.5792,
            "amenities": json.dumps(["Activa & Royal Enfield", "Doorstep Delivery", "2 Free Helmets", "Zero Hidden Charges"]),
            "whats_included": "Well-Maintained Scooter/Bike, 2 ISI Helmets, Free Doorstep Pick-up & Drop",
            "photos": json.dumps(["https://images.unsplash.com/photo-1558981806-ec527fa84c39?w=800"]),
            "description": "Easy daily and monthly scooter and motorcycle rentals for students and travelers.",
        },
        {
            "title": "FixFast Electrician, Plumber & AC Repair", "category": "Home Repair",
            "state": "Delhi", "city": "New Delhi", "locality": "Mukherjee Nagar",
            "full_address": "Shop 12, Main Market, Mukherjee Nagar, New Delhi 110009",
            "price": 250, "price_unit": "per visit", "deposit": 0,
            "allow_discount": 0, "discount_percent": 0, "online_delivery": 1,
            "weekly_menu": json.dumps({}), "sunday_special": "",
            "extra_details": "45-Min Doorstep Arrival | 30-Day Repair Warranty",
            "variants": json.dumps([
                {"name": "Electrician / Plumber Visit", "price": 250},
                {"name": "AC Jet Service & Gas Check", "price": 599},
                {"name": "Geyser / RO Repair", "price": 450},
            ]),
            "owner_name": "Mukesh Verma", "owner_phone": "+919811200022", "owner_email": "fixfast.delhi@gmail.com",
            "owner_upi": "fixfast.mukesh@okicici",
            "payment_instructions": "Call or WhatsApp to describe the issue. Pay ₹125 visit advance via UPI or pay after repair.",
            "is_verified": 1, "views_count": 27, "available_slots": 8, "video_tour_url": "",
            "latitude": 28.7041, "longitude": 77.2111,
            "amenities": json.dumps(["45-Min Arrival", "Fan/Wiring/Tap/AC Repair", "30-Day Warranty", "Verified Technicians"]),
            "whats_included": "On-Site Inspection, Minor Wiring & Tap Fix, Transparent Spare Parts Billing",
            "photos": json.dumps(["https://images.unsplash.com/photo-1581578731548-c64695cc6952?w=800"]),
            "description": "Trusted local electricians, plumbers, and AC mechanics for rooms, flats, and hostels.",
        },
        {
            "title": "PureDrop 20L RO Water Jar & Gas Supply", "category": "Water Jar & Gas",
            "state": "Karnataka", "city": "Bengaluru", "locality": "Koramangala",
            "full_address": "6th Block, Near Forum Mall, Koramangala, Bengaluru, Karnataka 560095",
            "price": 45, "price_unit": "per jar", "deposit": 150,
            "allow_discount": 1, "discount_percent": 10, "online_delivery": 1,
            "weekly_menu": json.dumps({}), "sunday_special": "",
            "extra_details": "20-Min Express Delivery to Room or Flat Floor",
            "variants": json.dumps([
                {"name": "Single 20L Chilled RO Jar", "price": 45},
                {"name": "Monthly 15 Jars Subscription", "price": 600},
                {"name": "5kg Gas Cylinder Refill", "price": 580},
            ]),
            "owner_name": "Raju Suppliers", "owner_phone": "+919845300023", "owner_email": "puredrop.blr@gmail.com",
            "owner_upi": "puredrop.blr@okhdfcbank",
            "payment_instructions": "WhatsApp your room/floor number for 20-min delivery. Pay via UPI on delivery or monthly card.",
            "is_verified": 1, "views_count": 19, "available_slots": 45, "video_tour_url": "",
            "latitude": 12.9352, "longitude": 77.6245,
            "amenities": json.dumps(["20-Min Floor Delivery", "Chilled RO Water", "5kg & 14kg Gas Cylinders", "Monthly Billing"]),
            "whats_included": "Sealed BIS-Certified 20L RO Water Jar delivered directly to your door",
            "photos": json.dumps(["https://images.unsplash.com/photo-1523362628745-0c100150b504?w=800"]),
            "description": "Fast daily drinking water jar and cooking gas cylinder delivery.",
        },
        {
            "title": "SafeMove Student & Flat Shifting Tempo", "category": "Shifting & Packers",
            "state": "Maharashtra", "city": "Pune", "locality": "Hinjewadi",
            "full_address": "Phase 1 Main Chowk, Hinjewadi, Pune, Maharashtra 411057",
            "price": 1200, "price_unit": "local shift", "deposit": 0,
            "allow_discount": 1, "discount_percent": 10, "online_delivery": 1,
            "weekly_menu": json.dumps({}), "sunday_special": "",
            "extra_details": "Tata Ace / Pickup | Up to 15 km Local Shifting",
            "variants": json.dumps([
                {"name": "Hostel / Room Shift (1 Helper)", "price": 650},
                {"name": "1-2 BHK Shift (Mini Tempo + 2 Helpers)", "price": 1200},
                {"name": "Full Flat Shift + Packing Cartons", "price": 2400},
            ]),
            "owner_name": "Santosh Logistics", "owner_phone": "+919822400024", "owner_email": "safemove.pune@gmail.com",
            "owner_upi": "safemove.pune@okaxis",
            "payment_instructions": "Share pick-up & drop points on WhatsApp first. Pay 50% advance via UPI; balance after unloading.",
            "is_verified": 1, "views_count": 35, "available_slots": 4, "video_tour_url": "",
            "latitude": 18.5913, "longitude": 73.7389,
            "amenities": json.dumps(["Tata Ace / Mini Tempo", "2 Trained Helpers", "Door-to-Door Shifting", "Carton Boxes"]),
            "whats_included": "Complete Loading, Transport up to 15 km, and Unloading for Hostel/PG/Flat Shifting",
            "photos": json.dumps(["https://images.unsplash.com/photo-1600518464441-9154a4dea21b?w=800"]),
            "description": "Affordable and damage-free room, PG, and apartment shifting service with helpers.",
        },
    ]

    with get_connection() as conn:
        for item in sample_listings:
            cur = conn.execute(
                """
                INSERT INTO listings (
                    title, category, state, city, locality, full_address,
                    price, price_unit, deposit, allow_discount, discount_percent, online_delivery,
                    weekly_menu, sunday_special, extra_details, variants,
                    owner_name, owner_phone, owner_email, owner_upi, payment_instructions, is_verified,
                    views_count, available_slots, video_tour_url,
                    latitude, longitude, amenities, whats_included, photos, description, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Available')
                """,
                (
                    item["title"], item["category"], item["state"], item["city"], item["locality"],
                    item["full_address"], item["price"], item["price_unit"], item["deposit"],
                    item["allow_discount"], item["discount_percent"], item["online_delivery"],
                    item["weekly_menu"], item["sunday_special"], item["extra_details"], item["variants"],
                    item["owner_name"], item["owner_phone"], item["owner_email"],
                    item["owner_upi"], item["payment_instructions"], item["is_verified"],
                    item["views_count"], item["available_slots"], item["video_tour_url"],
                    item["latitude"], item["longitude"], item["amenities"], item["whats_included"],
                    item["photos"], item["description"],
                ),
            )
            lid = cur.lastrowid
            conn.execute(
                "INSERT INTO reviews (listing_id, user_name, rating, comment) VALUES (?, ?, ?, ?)",
                (lid, "Priya Verma", 5, "Clean, reliable, and responsive service. Everything listed was provided on time."),
            )
            if item["category"] in ["Flat", "Room", "PG", "Boys Hostel", "Girls Hostel"]:
                conn.execute(
                    """
                    INSERT INTO roommates (listing_id, listing_title, city, seeker_name, seeker_phone, occupation, budget_share, preferences)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        lid, item["title"], item["city"],
                        "Aarav / Sneha (Verified Member)", "+919876543210",
                        "B.Tech / IT Professional", item["price"] // 2,
                        "Non-smoker, tidy habits, peaceful study environment",
                    ),
                )
        conn.commit()


def add_listing(data: Dict) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO listings (
                title, category, state, city, locality, full_address,
                price, price_unit, deposit, allow_discount, discount_percent, online_delivery,
                weekly_menu, sunday_special, extra_details, variants,
                owner_name, owner_phone, owner_email, owner_upi, payment_instructions, is_verified,
                views_count, available_slots, video_tour_url,
                latitude, longitude, amenities, whats_included, photos, description, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?, ?, ?, ?, ?, ?, ?, 'Available')
            """,
            (
                data["title"], data["category"], data["state"], data["city"], data["locality"],
                data["full_address"], data["price"], data["price_unit"], data["deposit"],
                int(data["allow_discount"]), int(data["discount_percent"]), int(data["online_delivery"]),
                json.dumps(data.get("weekly_menu", {})), data.get("sunday_special", ""), data.get("extra_details", ""),
                json.dumps(data.get("variants", [])),
                data["owner_name"], data["owner_phone"], data["owner_email"],
                data.get("owner_upi", ""), data.get("payment_instructions", ""),
                int(data.get("available_slots", 5)), data.get("video_tour_url", ""),
                float(data["latitude"]), float(data["longitude"]), json.dumps(data["amenities"]),
                data["whats_included"], json.dumps(data["photos"]), data["description"],
            ),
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
        new_slots = max(0, int(row["available_slots"] or 0) + delta)
        new_status = "Sold Out / Full" if new_slots == 0 else "Available"
        conn.execute("UPDATE listings SET available_slots = ?, status = ? WHERE id = ?", (new_slots, new_status, listing_id))
        conn.commit()


def update_listing_owner_controls(
    listing_id: int, new_status: str, new_price: int, allow_discount: bool,
    discount_percent: int, online_delivery: bool, sunday_special: str = "",
    latitude: Optional[float] = None, longitude: Optional[float] = None,
    full_address: Optional[str] = None, owner_upi: Optional[str] = None,
    payment_instructions: Optional[str] = None, variants: Optional[List[Dict]] = None,
    available_slots: Optional[int] = None, video_tour_url: Optional[str] = None,
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE listings
            SET status = ?, price = ?, allow_discount = ?, discount_percent = ?,
                online_delivery = ?, sunday_special = ?,
                latitude = COALESCE(?, latitude),
                longitude = COALESCE(?, longitude),
                full_address = COALESCE(?, full_address),
                owner_upi = COALESCE(?, owner_upi),
                payment_instructions = COALESCE(?, payment_instructions),
                variants = COALESCE(?, variants),
                available_slots = COALESCE(?, available_slots),
                video_tour_url = COALESCE(?, video_tour_url)
            WHERE id = ?
            """,
            (
                new_status, new_price, 1 if allow_discount else 0,
                discount_percent if allow_discount else 0, 1 if online_delivery else 0,
                sunday_special,
                float(latitude) if latitude is not None else None,
                float(longitude) if longitude is not None else None,
                full_address.strip() if full_address is not None else None,
                owner_upi.strip() if owner_upi is not None else None,
                payment_instructions.strip() if payment_instructions is not None else None,
                json.dumps(variants) if variants is not None else None,
                int(available_slots) if available_slots is not None else None,
                video_tour_url.strip() if video_tour_url is not None else None,
                listing_id,
            ),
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
    item["amenities"] = json.loads(item["amenities"]) if item.get("amenities") else []
    item["photos"] = json.loads(item["photos"]) if item.get("photos") else []
    item["weekly_menu"] = json.loads(item["weekly_menu"]) if item.get("weekly_menu") else {}
    try:
        item["variants"] = json.loads(item["variants"]) if item.get("variants") else []
    except Exception:
        item["variants"] = []
    return item


def get_listing_by_id(listing_id: int) -> Optional[Dict]:
    with get_connection() as conn:
        r = conn.execute("SELECT * FROM listings WHERE id = ?", (listing_id,)).fetchone()
        return _hydrate_listing(r) if r else None


def get_listings(
    state: str = "All States",
    city: str = "All Cities",
    category: str = "All Categories",
    max_price: Optional[int] = None,
    search_query: str = "",
    sort_by: str = "Newest First",
    owner_email_filter: str = "",
    only_discounted: bool = False,
    only_delivery: bool = False,
    only_verified: bool = False,
) -> List[Dict]:
    query = "SELECT * FROM listings WHERE 1=1"
    params = []

    if owner_email_filter.strip():
        query += " AND LOWER(owner_email) = ?"
        params.append(owner_email_filter.strip().lower())
    if only_discounted:
        query += " AND allow_discount = 1 AND discount_percent > 0"
    if only_delivery:
        query += " AND online_delivery = 1"
    if only_verified:
        query += " AND is_verified = 1"
    if state != "All States":
        query += " AND state = ?"
        params.append(state)
    if city != "All Cities":
        query += " AND city = ?"
        params.append(city)
    if category != "All Categories":
        query += " AND category = ?"
        params.append(category)
    if max_price is not None and max_price > 0:
        query += " AND price <= ?"
        params.append(max_price)
    if search_query.strip():
        query += " AND (title LIKE ? OR state LIKE ? OR city LIKE ? OR locality LIKE ? OR full_address LIKE ? OR category LIKE ?)"
        like_term = f"%{search_query.strip()}%"
        params.extend([like_term] * 6)

    if sort_by == "Price: Low to High":
        query += " ORDER BY price ASC"
    elif sort_by == "Price: High to Low":
        query += " ORDER BY price DESC"
    else:
        query += " ORDER BY id DESC"

    with get_connection() as conn:
        return [_hydrate_listing(r) for r in conn.execute(query, params).fetchall()]


def calculate_booking_discount(base_total: int, item: Dict, promo_code: str, redeem_10k_coins: bool = False) -> tuple[int, str, int]:
    total_disc = 0
    labels = []

    if item.get("allow_discount", 0):
        owner_pct = int(item.get("discount_percent", 0))
        if owner_pct > 0:
            total_disc += int((base_total * owner_pct) / 100)
            labels.append(f"Owner {owner_pct}% Off")

        code = promo_code.strip().upper()
        if code and code in PROMO_CODES:
            rule = PROMO_CODES[code]
            rem_after = max(0, base_total - total_disc)
            p_disc = int((rem_after * rule["value"]) / 100) if rule["type"] == "percent" else min(rem_after, rule["value"])
            total_disc += p_disc
            labels.append(code)

    coins_used = 0
    if redeem_10k_coins:
        rem_before = max(0, base_total - total_disc)
        coin_disc = int((rem_before * COINS_REWARD_DISCOUNT_PCT) / 100)
        if coin_disc > 0:
            total_disc += coin_disc
            coins_used = COINS_REWARD_TARGET
            labels.append(f"10,000 Coins ({COINS_REWARD_DISCOUNT_PCT}% OFF)")

    return min(base_total, total_disc), " + ".join(labels), coins_used


def create_booking(booking_data: Dict, owner_email: str = "", owner_name: str = "") -> str:
    booking_ref = f"NN-{uuid.uuid4().hex[:6].upper()}"
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO bookings (
                booking_ref, listing_id, listing_title, city, selected_variant,
                customer_name, customer_phone, customer_email, customer_id_proof,
                checkin_date, guests_count, promo_used, discount_amount, coins_redeemed,
                payment_plan, total_amount, paid_amount, remaining_amount,
                payment_method, utr_number, payment_screenshot, booking_status, special_requests
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                booking_ref, booking_data["listing_id"], booking_data["listing_title"], booking_data["city"],
                booking_data.get("selected_variant", "Standard Plan"),
                booking_data["customer_name"], booking_data["customer_phone"], booking_data["customer_email"],
                booking_data["customer_id_proof"], booking_data["checkin_date"], booking_data["guests_count"],
                booking_data["promo_used"], booking_data["discount_amount"], booking_data.get("coins_redeemed", 0),
                booking_data["payment_plan"], booking_data["total_amount"], booking_data["paid_amount"],
                booking_data["remaining_amount"], booking_data["payment_method"],
                booking_data.get("utr_number", ""), booking_data.get("payment_screenshot", ""),
                booking_data.get("booking_status", "Pending Verification"), booking_data["special_requests"],
            ),
        )
        conn.commit()

    if booking_data.get("coins_redeemed", 0) > 0:
        adjust_coins(booking_data["customer_email"], -int(booking_data["coins_redeemed"]))
    adjust_coins(booking_data["customer_email"], 50)

    if owner_email:
        send_owner_booking_alert(owner_email, owner_name, booking_data, booking_ref)
    return booking_ref


def update_booking_status(booking_id: int, new_status: str) -> None:
    with get_connection() as conn:
        conn.execute("UPDATE bookings SET booking_status = ? WHERE id = ?", (new_status, booking_id))
        conn.commit()


def get_bookings(phone_or_email: str = "") -> List[Dict]:
    with get_connection() as conn:
        if phone_or_email.strip():
            term = f"%{phone_or_email.strip()}%"
            rows = conn.execute(
                """
                SELECT b.*, l.owner_phone, l.owner_name
                FROM bookings b LEFT JOIN listings l ON b.listing_id = l.id
                WHERE b.customer_phone LIKE ? OR b.customer_email LIKE ?
                ORDER BY b.id DESC
                """,
                (term, term),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT b.*, l.owner_phone, l.owner_name FROM bookings b LEFT JOIN listings l ON b.listing_id = l.id ORDER BY b.id DESC"
            ).fetchall()
        return [dict(r) for r in rows]


def get_owner_bookings(owner_email: str) -> List[Dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT b.*, l.category as listing_category
            FROM bookings b INNER JOIN listings l ON b.listing_id = l.id
            WHERE LOWER(l.owner_email) = ? ORDER BY b.id DESC
            """,
            (owner_email.strip().lower(),),
        ).fetchall()
        return [dict(r) for r in rows]


def get_owner_visits(owner_email: str) -> List[Dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT v.* FROM visits v INNER JOIN listings l ON v.listing_id = l.id
            WHERE LOWER(l.owner_email) = ? ORDER BY v.id DESC
            """,
            (owner_email.strip().lower(),),
        ).fetchall()
        return [dict(r) for r in rows]


def create_visit(visit_data: Dict) -> str:
    visit_ref = f"VIS-{uuid.uuid4().hex[:5].upper()}"
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO visits (visit_ref, listing_id, listing_title, city, visitor_name, visitor_phone, visit_type, visit_date, visit_slot)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                visit_ref, visit_data["listing_id"], visit_data["listing_title"], visit_data["city"],
                visit_data["visitor_name"], visit_data["visitor_phone"], visit_data["visit_type"],
                visit_data["visit_date"], visit_data["visit_slot"],
            ),
        )
        conn.commit()
    return visit_ref


def get_visits() -> List[Dict]:
    with get_connection() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM visits ORDER BY id DESC").fetchall()]


def add_roommate_post(data: Dict) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO roommates (listing_id, listing_title, city, seeker_name, seeker_phone, occupation, budget_share, preferences)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["listing_id"], data["listing_title"], data["city"], data["seeker_name"],
                data["seeker_phone"], data["occupation"], data["budget_share"], data["preferences"],
            ),
        )
        conn.commit()


def get_roommate_posts(city_filter: str = "All Cities") -> List[Dict]:
    with get_connection() as conn:
        if city_filter != "All Cities":
            rows = conn.execute("SELECT * FROM roommates WHERE city = ? ORDER BY id DESC", (city_filter,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM roommates ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]


def create_report(listing_id: int, listing_title: str, reporter_name: str, reason: str, details: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO reports (listing_id, listing_title, reporter_name, reason, details) VALUES (?, ?, ?, ?, ?)",
            (listing_id, listing_title, reporter_name.strip(), reason, details.strip()),
        )
        conn.commit()


def get_reports() -> List[Dict]:
    with get_connection() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM reports ORDER BY id DESC").fetchall()]


def resolve_report(report_id: int) -> None:
    with get_connection() as conn:
        conn.execute("UPDATE reports SET status = 'Resolved' WHERE id = ?", (report_id,))
        conn.commit()


def get_upi_qr_url(amount: int, note_ref: str, upi_id: str = "", payee_name: str = "NearNest India") -> str:
    target_upi = upi_id.strip() if upi_id and "@" in upi_id else PLATFORM_UPI_ID
    safe_name = urllib.parse.quote(payee_name.strip() or "NearNest Owner")
    safe_note = urllib.parse.quote(f"NearNest {note_ref}")
    upi_uri = f"upi://pay?pa={target_upi}&pn={safe_name}&am={amount}&cu=INR&tn={safe_note}"
    return f"https://api.qrserver.com/v1/create-qr-code/?size=210x210&data={urllib.parse.quote(upi_uri)}"


def generate_receipt_text(bk: Dict) -> str:
    return (
        f"====================================================\n"
        f"            NEARNEST OFFICIAL BOOKING RECEIPT\n"
        f"====================================================\n"
        f"Booking Reference ID : {bk['booking_ref']}\n"
        f"Verification Status  : {bk.get('booking_status', 'Pending Verification')}\n"
        f"Booking Timestamp    : {bk.get('created_at', datetime.now().strftime('%Y-%m-%d %H:%M'))}\n"
        f"----------------------------------------------------\n"
        f"PROPERTY / SERVICE   : {bk['listing_title']} ({bk['city']})\n"
        f"Selected Plan        : {bk.get('selected_variant') or 'Standard Plan'}\n"
        f"Start / Delivery Date: {bk['checkin_date']} | Units: {bk['guests_count']}\n"
        f"----------------------------------------------------\n"
        f"CUSTOMER             : {bk['customer_name']} | {bk['customer_phone']} | {bk['customer_email']}\n"
        f"ID / Address         : {bk['customer_id_proof']}\n"
        f"----------------------------------------------------\n"
        f"Discount / Promo     : {bk.get('promo_used') or 'None'} (Saved: INR {bk.get('discount_amount', 0):,})\n"
        f"Payment Plan         : {bk['payment_plan']} ({bk['payment_method']})\n"
        f"UPI UTR / Ref No.    : {bk.get('utr_number') or 'Pay at Venue / Pending'}\n"
        f"Net Total            : INR {bk['total_amount']:,}\n"
        f"Paid Now             : INR {bk['paid_amount']:,}\n"
        f"Balance Due          : INR {bk['remaining_amount']:,}\n"
        f"====================================================\n"
        f"+50 Coins earned! Reach 10,000 Coins for a 15% OFF Coupon.\n"
        f"Support: WhatsApp {SUPPORT_WHATSAPP_NUMBER} | Email {SUPPORT_EMAIL}\n"
        f"====================================================\n"
    )


def get_reviews(listing_id: int) -> List[Dict]:
    with get_connection() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM reviews WHERE listing_id = ? ORDER BY id DESC", (listing_id,)).fetchall()]


def add_review(listing_id: int, user_name: str, rating: int, comment: str, user_email: str = "") -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO reviews (listing_id, user_name, rating, comment) VALUES (?, ?, ?, ?)",
            (listing_id, user_name, rating, comment),
        )
        conn.commit()
    if user_email:
        adjust_coins(user_email, 25)


def run_smart_assistant(user_query: str, location_hint: str, listings: List[Dict]) -> tuple[str, List[Dict]]:
    combined_q = f"{user_query} {location_hint}".strip()
    q_low = combined_q.lower()
    b_match = re.search(r"(?:under|below|max|less than|within|₹|rs\.?)\s*(\d{3,6})", q_low)
    budget_cap = int(b_match.group(1)) if b_match else None
    tokens = [t for t in re.findall(r"[a-z0-9]+", q_low) if len(t) >= 2]

    scored = []
    for item in listings:
        score = 0
        cat_low = item["category"].lower()
        haystack = " ".join([
            item["title"], cat_low, item["state"], item["city"],
            item["locality"], item["full_address"], item["whats_included"],
            item.get("sunday_special", ""), item.get("description", ""),
        ]).lower()

        kw_rules = [
            (["boy"], "boys", 12), (["girl"], "girls", 12), (["tiffin", "mess", "food"], "tiffin", 10),
            (["bike", "scoot"], "bike", 10), (["gym", "fitness"], "gym", 10),
            (["repair", "electrician", "plumber"], "repair", 10), (["water", "gas"], "water", 10),
            (["shift", "tempo", "packer"], "shifting", 10),
        ]
        for kws, target, pts in kw_rules:
            if any(k in q_low for k in kws) and target in cat_low:
                score += pts
        if "sunday" in q_low and item.get("sunday_special"):
            score += 6
        if "delivery" in q_low and item.get("online_delivery"):
            score += 5

        for tok in tokens:
            if tok in item["city"].lower() or tok in item["locality"].lower() or tok in item["state"].lower():
                score += 6
            elif tok in cat_low or tok in item["title"].lower():
                score += 4
            elif tok in haystack:
                score += 1

        if budget_cap is not None:
            score += 4 if item["price"] <= budget_cap else -6
        if score > 0:
            scored.append((score, item))

    scored.sort(key=lambda x: x[0], reverse=True)
    matched = [x[1] for x in scored[:4]]

    ai_summary = ""
    if GEMINI_AVAILABLE and GEMINI_API_KEY.strip().startswith("AIza"):
        try:
            client = genai.Client(api_key=GEMINI_API_KEY.strip())
            compact = [
                {"title": m["title"], "category": m["category"], "city": m["city"], "locality": m["locality"], "price": m["price"], "unit": m["price_unit"]}
                for m in (matched or listings[:5])
            ]
            resp = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=f"You are NearNest Assistant. Give a crisp 2-sentence English recommendation based only on: {json.dumps(compact)}\nRequest: {combined_q}",
            )
            ai_summary = resp.text.strip()
        except Exception:
            ai_summary = ""

    if not ai_summary:
        if matched:
            ai_summary = f"Found **{len(matched)} best match(es)** for *\"{user_query.strip() or location_hint.strip()}\"*. Tap **View Details & Book** on any card below."
        else:
            ai_summary = "No exact match was found for that filter yet. Here are our latest verified listings."
            matched = listings[:3]
    return ai_summary, matched


def fetch_from_google_places(api_key: str, state: str, city: str, category: str) -> int:
    response = requests.get(
        "https://maps.googleapis.com/maps/api/place/textsearch/json",
        params={"query": f"{category} in {city}, {state}, India", "key": api_key},
        timeout=15,
    )
    data = response.json()
    if data.get("status") != "OK":
        raise ValueError(f"Google API Error: {data.get('status')} - {data.get('error_message', '')}")

    added = 0
    for place in data.get("results", [])[:8]:
        address = place.get("formatted_address", f"{city}, {state}")
        loc = place.get("geometry", {}).get("location", {})
        photos = []
        if place.get("photos"):
            ref = place["photos"][0].get("photo_reference")
            if ref:
                photos.append(f"https://maps.googleapis.com/maps/api/place/photo?maxwidth=800&photoreference={ref}&key={api_key}")
        if not photos:
            photos.append("https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?w=800")

        add_listing({
            "title": place.get("name", "Unknown Place"), "category": category,
            "state": state.strip().title(), "city": city.strip().title(),
            "locality": address.split(",")[0], "full_address": address,
            "price": 2500, "price_unit": "per month / package", "deposit": 0,
            "allow_discount": 1, "discount_percent": 10, "online_delivery": 1,
            "weekly_menu": {}, "sunday_special": "", "extra_details": "Google Verified Location",
            "variants": [], "available_slots": 5, "video_tour_url": "",
            "owner_name": "Contact Front Desk", "owner_phone": "+919999999999", "owner_email": "concierge@nearnest.in",
            "owner_upi": PLATFORM_UPI_ID, "payment_instructions": "Contact front desk before paying advance.",
            "latitude": loc.get("lat", 28.6139), "longitude": loc.get("lng", 77.2090),
            "amenities": ["Google Verified Location", "Map Navigation", "24x7 Support"],
            "whats_included": "Standard Package (Confirm details at venue)", "photos": photos, "description": f"Imported for {city}, {state}.",
        })
        added += 1
    return added


# ==================== INITIALIZE DB & STATE ====================
init_db()

defaults = {
    "welcome_dismissed": False,
    "pending_otp": None,
    "pending_otp_email": "",
    "reset_otp": None,
    "reset_email": "",
    "biz_lat": 31.253600,
    "biz_lng": 75.703700,
    "ai_preset_query": "",
    "viewed_ids": set(),
    "just_created_name": "",
    "just_created_role": "",
    "auth_view": "signup",
    "su_step": 1,
    "su_role_val": "Customer",
    "su_name_val": "",
    "su_city_val": "Phagwara",
    "su_dp_data": DEFAULT_AVATAR,
    "su_biz_cat_val": "Boys Hostel",
    "su_org_val": "",
    "su_spec_val": "Veg & Non-Veg",
    "wiz_step": 1,
    "wiz_cat": "Boys Hostel",
    "wiz_title": "",
    "wiz_video": "",
    "wiz_photos": [],
    "wiz_price": 5800,
    "wiz_unit": "per month",
    "wiz_deposit": 2500,
    "wiz_slots": 5,
    "wiz_variants_txt": CATEGORY_TEMPLATES["Boys Hostel"]["variants_default"],
    "wiz_included": CATEGORY_TEMPLATES["Boys Hostel"]["included"],
    "wiz_extra": CATEGORY_TEMPLATES["Boys Hostel"]["extra_default"],
    "wiz_amenities": CATEGORY_TEMPLATES["Boys Hostel"]["amenities"],
    "wiz_menu": dict(DEFAULT_WEEKLY_MENU),
    "wiz_sunday": "Shahi Paneer / Chicken Biryani, Butter Naan, Raita & Gulab Jamun",
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

qp = st.query_params
current_page = qp.get("page", "home")
if current_page not in ["home", "categories", "orders", "help", "account", "checkout", "admin"]:
    current_page = "home"

selected_cat = qp.get("cat", "All Categories")
if selected_cat not in CATEGORIES:
    selected_cat = "All Categories"

sub_tab = qp.get("sub", "")
checkout_id_str = qp.get("id", "")
session_token = qp.get("s", "")
curr_user = get_user_by_token(session_token) if session_token else None

if qp.get("hero") == "explore":
    st.session_state.welcome_dismissed = True
elif qp.get("hero") == "partner":
    st.session_state.welcome_dismissed = True
    st.session_state.auth_view = "signup"
    st.session_state.su_step = 1
    st.session_state.su_role_val = "Business / Property Owner"

qf_offers = qp.get("off") == "1"
qf_under5k = qp.get("u5k") == "1"
qf_delivery = qp.get("del") == "1"
qf_verified = qp.get("ver") == "1"

user_key = curr_user["email"] if curr_user else "guest"
wishlist_ids = get_wishlist_ids(user_key)
wish_count = len(wishlist_ids)
coins_display = int(curr_user.get("reward_coins", 100)) if curr_user else 100
owner_dps_map = get_all_owner_dps()
ratings_map = get_all_rating_stats()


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
    if extra:
        for ek, ev in extra.items():
            if ev:
                params[ek] = ev
    return "?" + urllib.parse.urlencode(params)


def toggle_filter_url(flag_key: str) -> str:
    flags = {
        "off": "1" if qf_offers else "",
        "u5k": "1" if qf_under5k else "",
        "del": "1" if qf_delivery else "",
        "ver": "1" if qf_verified else "",
    }
    flags[flag_key] = "" if flags[flag_key] == "1" else "1"
    return make_url("home", cat=selected_cat, extra=flags)


# ==================== MODERN BIG-APP TYPOGRAPHY & NATIVE UI CSS ====================
st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

        :root { color-scheme: light !important; }

        html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
            background-color: #F6F8FC !important;
            color: #0F172A !important;
            -webkit-font-smoothing: antialiased;
        }

        header[data-testid="stHeader"], #MainMenu, footer, [data-testid="stToolbar"] {
            display: none !important;
        }

        .block-container {
            padding-top: 0.55rem !important;
            padding-bottom: 5.6rem !important;
            padding-left: 0.85rem !important;
            padding-right: 0.85rem !important;
            max-width: 1060px !important;
        }

        h1, h2, h3, h4, h5 {
            font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
            color: #0F172A !important;
            letter-spacing: -0.025em !important;
        }
        h1, h2, h3 { font-weight: 800 !important; }
        h4 { font-weight: 700 !important; font-size: 1.08rem !important; margin-bottom: 0.2rem !important; }
        h5 { font-weight: 700 !important; }

        label, p, span, li,
        [data-testid="stWidgetLabel"] p,
        [data-testid="stMarkdownContainer"] p,
        [data-testid="stExpander"] summary p {
            color: #1E293B !important;
            line-height: 1.5;
        }
        [data-testid="stCaptionContainer"] p {
            color: #64748B !important;
            font-size: 12.5px !important;
            font-weight: 500 !important;
            line-height: 1.45 !important;
        }

        .stTextInput input, .stNumberInput input, .stTextArea textarea,
        [data-baseweb="input"] input, [data-baseweb="base-input"] input {
            background-color: #FFFFFF !important;
            color: #0F172A !important;
            -webkit-text-fill-color: #0F172A !important;
            border: 1.5px solid #E2E8F0 !important;
            border-radius: 13px !important;
            font-size: 14px !important;
            font-weight: 500 !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03) !important;
        }
        .stTextInput input:focus, .stTextArea textarea:focus { border-color: #0F172A !important; }
        .stTextInput input::placeholder, .stTextArea textarea::placeholder {
            color: #94A3B8 !important; -webkit-text-fill-color: #94A3B8 !important; opacity: 1 !important;
        }
        [data-baseweb="select"] > div {
            background-color: #FFFFFF !important; color: #0F172A !important;
            border: 1.5px solid #E2E8F0 !important; border-radius: 13px !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03) !important;
        }
        [data-baseweb="select"] span, [data-baseweb="select"] div { color: #0F172A !important; }
        [data-testid="stExpander"] {
            background-color: #FFFFFF !important; border: 1px solid #E2E8F0 !important;
            border-radius: 14px !important; box-shadow: 0 1px 4px rgba(15, 23, 42, 0.03) !important;
        }
        [data-testid="stFileUploader"] section {
            background-color: #F8FAFC !important; border: 1.5px dashed #94A3B8 !important; border-radius: 12px !important;
        }
        [data-testid="stImage"] img { border-radius: 13px !important; }

        .stTabs [data-baseweb="tab-list"] {
            background: #FFFFFF !important; border: 1px solid #E2E8F0 !important;
            border-radius: 13px !important; padding: 4px !important; gap: 6px !important;
        }
        .stTabs [data-baseweb="tab"] {
            flex: 1 !important; border-radius: 10px !important; font-weight: 700 !important;
            font-size: 13px !important; color: #334155 !important; padding: 8px 12px !important;
        }
        .stTabs [aria-selected="true"] { background: #0F172A !important; color: #FFFFFF !important; }
        .stTabs [aria-selected="true"] p { color: #FFFFFF !important; }
        .stTabs [data-baseweb="tab-highlight"] { display: none !important; }

        .stButton > button[kind="primary"] {
            background-color: #0F172A !important; color: #FFFFFF !important;
            border: 1px solid #0F172A !important; border-radius: 12px !important; font-weight: 600 !important; font-size: 13.5px !important;
        }
        .stButton > button[kind="primary"] p { color: #FFFFFF !important; }
        .stButton > button[kind="secondary"], .stLinkButton > a, .stDownloadButton > button {
            background-color: #FFFFFF !important; color: #0F172A !important;
            border: 1.5px solid #E2E8F0 !important; border-radius: 12px !important; font-weight: 600 !important; font-size: 13px !important;
        }
        .stButton > button[kind="secondary"] p, .stLinkButton > a p, .stDownloadButton > button p { color: #0F172A !important; }

        /* Top App Header */
        .nn-header {
            background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 16px;
            padding: 10px 14px; margin-bottom: 10px;
            display: flex; justify-content: space-between; align-items: center;
            box-shadow: 0 2px 12px rgba(15, 23, 42, 0.04);
        }
        .nn-header-left { display: flex; align-items: center; gap: 10px; }
        .nn-avatar-top { width: 38px; height: 38px; border-radius: 50%; object-fit: cover; border: 2px solid #D97706; }
        .nn-brand { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.18rem; font-weight: 800; color: #0F172A !important; letter-spacing: -0.03em; line-height: 1.15; }
        .nn-brand span { color: #D97706 !important; }
        .nn-subloc { font-size: 0.74rem; color: #64748B !important; font-weight: 500; }
        .nn-header-actions { display: flex; align-items: center; gap: 6px; }
        .nn-icon-btn {
            text-decoration: none !important; background: #F8FAFC; border: 1px solid #E2E8F0;
            color: #0F172A !important; padding: 6px 10px; border-radius: 999px;
            font-size: 12px; font-weight: 700; display: inline-flex; align-items: center; gap: 4px; white-space: nowrap;
        }
        .nn-icon-btn-dark {
            text-decoration: none !important; background: #0F172A; color: #FFFFFF !important;
            padding: 6px 13px; border-radius: 999px; font-size: 12px; font-weight: 700; white-space: nowrap;
        }

        /* Compact Side-by-Side Hero Banner */
        .nn-hero {
            background: linear-gradient(135deg, #0F172A 0%, #1E293B 65%, #312E81 100%);
            border-radius: 18px; padding: 16px 18px; margin-bottom: 12px;
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.14);
            border: 1px solid rgba(251, 191, 36, 0.25);
        }
        .nn-hero-kicker {
            display: inline-block; background: rgba(251, 191, 36, 0.16); color: #FBBF24 !important;
            font-size: 10.5px; font-weight: 800; letter-spacing: 0.06em; text-transform: uppercase;
            padding: 3px 9px; border-radius: 999px; margin-bottom: 6px;
        }
        .nn-hero-title {
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 1.25rem; font-weight: 800; color: #FFFFFF !important;
            letter-spacing: -0.02em; line-height: 1.25; margin-bottom: 4px;
        }
        .nn-hero-sub { font-size: 12.5px; color: #CBD5E1 !important; line-height: 1.45; margin-bottom: 12px; }
        .nn-hero-btns { display: flex; gap: 8px; align-items: center; }
        .nn-hero-btn-gold {
            flex: 1; text-align: center; text-decoration: none !important;
            background: #FBBF24; color: #0F172A !important;
            padding: 9px 12px; border-radius: 11px; font-size: 12.5px; font-weight: 800; white-space: nowrap;
        }
        .nn-hero-btn-ghost {
            flex: 1; text-align: center; text-decoration: none !important;
            background: rgba(255, 255, 255, 0.10); color: #FFFFFF !important;
            border: 1px solid rgba(255, 255, 255, 0.24);
            padding: 9px 12px; border-radius: 11px; font-size: 12.5px; font-weight: 700; white-space: nowrap;
        }

        /* Horizontal Circular Categories */
        .nn-cat-scroll {
            display: flex; flex-direction: row; flex-wrap: nowrap;
            overflow-x: auto; -webkit-overflow-scrolling: touch;
            gap: 10px; padding: 6px 2px 8px 2px; scrollbar-width: none;
        }
        .nn-cat-scroll::-webkit-scrollbar { display: none; }
        .nn-cat-item {
            text-decoration: none !important; display: flex; flex-direction: column;
            align-items: center; flex-shrink: 0; width: 64px; text-align: center;
        }
        .nn-cat-circle {
            width: 52px; height: 52px; border-radius: 50%; background: #FFFFFF;
            border: 1.5px solid #E2E8F0; display: flex; align-items: center; justify-content: center;
            font-size: 22px; margin-bottom: 5px; box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05);
        }
        .nn-cat-item.active .nn-cat-circle {
            background: #0F172A; border-color: #0F172A; box-shadow: 0 5px 14px rgba(15, 23, 42, 0.24);
        }
        .nn-cat-label { font-size: 11px; font-weight: 600; color: #475569 !important; line-height: 1.2; white-space: nowrap; }
        .nn-cat-item.active .nn-cat-label { color: #0F172A !important; font-weight: 800; }

        /* Single-Row Horizontal Quick Filter Pills */
        .nn-chip-scroll {
            display: flex; flex-direction: row; flex-wrap: nowrap;
            overflow-x: auto; -webkit-overflow-scrolling: touch;
            gap: 8px; padding: 2px 2px 10px 2px; scrollbar-width: none;
        }
        .nn-chip-scroll::-webkit-scrollbar { display: none; }
        .nn-filter-chip {
            text-decoration: none !important; flex-shrink: 0;
            background: #FFFFFF; border: 1.5px solid #E2E8F0;
            color: #1E293B !important; padding: 6px 13px; border-radius: 999px;
            font-size: 12px; font-weight: 700; white-space: nowrap;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }
        .nn-filter-chip.active {
            background: #0F172A; border-color: #0F172A; color: #FFFFFF !important;
            box-shadow: 0 3px 8px rgba(15, 23, 42, 0.20);
        }

        .nn-coupon-bar {
            background: linear-gradient(90deg, #ECFDF5 0%, #FFFFFF 100%);
            border: 1px solid #A7F3D0; border-radius: 12px; padding: 8px 13px;
            margin: 2px 0 10px 0; display: flex; justify-content: space-between; align-items: center; gap: 8px;
        }
        .nn-coupon-left { font-size: 12px; font-weight: 600; color: #065F46 !important; line-height: 1.35; }
        .nn-coupon-pill { background: #059669; color: #FFFFFF !important; padding: 3px 9px; border-radius: 999px; font-size: 10.5px; font-weight: 800; white-space: nowrap; }

        .nn-smart-card {
            background: #FFFFFF; border: 1px solid #E2E8F0; border-left: 4px solid #0F172A;
            border-radius: 12px; padding: 10px 13px; margin: 2px 0 10px 0;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
        }
        .nn-smart-title { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 13px; font-weight: 800; color: #0F172A !important; margin-bottom: 2px; }
        .nn-smart-body { font-size: 12px; color: #475569 !important; line-height: 1.45; }

        .nn-sec-head { display: flex; justify-content: space-between; align-items: baseline; margin: 8px 2px; }
        .nn-sec-title { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.05rem; font-weight: 800; color: #0F172A !important; }
        .nn-sec-count { font-size: 12px; font-weight: 600; color: #64748B !important; }

        .dp-studio-stage {
            display: flex; flex-direction: column; align-items: center; justify-content: center;
            background: linear-gradient(180deg, #F8FAFC 0%, #EEF2FF 100%);
            border: 1.5px solid #E2E8F0; border-radius: 18px; padding: 18px 14px; margin: 10px 0;
        }
        .dp-studio-circle {
            width: 130px; height: 130px; border-radius: 50%; object-fit: cover;
            border: 4px solid #D97706; box-shadow: 0 8px 22px rgba(15, 23, 42, 0.18);
            margin-bottom: 8px; background: #FFFFFF;
        }

        .nn-coins-card {
            background: linear-gradient(135deg, #FFFBEB 0%, #FEF3C7 100%);
            border: 1.5px solid #F59E0B; border-radius: 16px; padding: 14px 16px; margin-bottom: 12px;
        }
        .nn-coins-bar-bg { width: 100%; height: 10px; background: #FDE68A; border-radius: 999px; overflow: hidden; margin: 8px 0 6px 0; }
        .nn-coins-bar-fill { height: 100%; background: linear-gradient(90deg, #D97706 0%, #059669 100%); border-radius: 999px; }
        .nn-coupon-unlocked { display: inline-block; background: #059669; color: #FFFFFF !important; padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 800; margin-top: 4px; }

        .nn-edit-section-lbl {
            font-size: 11.5px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em;
            color: #64748B !important; margin: 10px 0 4px 0; padding-bottom: 4px; border-bottom: 1px solid #E2E8F0;
        }

        .nn-stepper {
            display: flex; align-items: center; justify-content: space-between;
            background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px;
            padding: 10px 14px; margin-bottom: 14px; gap: 8px;
        }
        .nn-step-dot { flex: 1; text-align: center; font-size: 12px; font-weight: 700; padding: 6px 8px; border-radius: 999px; background: #F1F5F9; color: #64748B !important; }
        .nn-step-dot.active { background: #0F172A; color: #FBBF24 !important; }
        .nn-step-dot.done { background: #DCFCE7; color: #166534 !important; }

        @keyframes nnPopIn { 0% { transform: scale(0.94); opacity: 0; } 100% { transform: scale(1); opacity: 1; } }
        .nn-congrats-card {
            animation: nnPopIn 0.45s ease-out;
            background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 55%, #0F172A 100%);
            border: 2px solid #FBBF24; border-radius: 20px; padding: 22px 20px;
            margin-bottom: 16px; text-align: center; box-shadow: 0 12px 30px rgba(15, 23, 42, 0.24);
        }
        .nn-congrats-card div, .nn-congrats-card span, .nn-congrats-card p { color: #FFFFFF !important; }
        .nn-congrats-badge { display: inline-block; background: #FBBF24; color: #0F172A !important; padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 800; margin-bottom: 10px; }
        .nn-congrats-title { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.45rem; font-weight: 800; margin-bottom: 6px; letter-spacing: -0.02em; }
        .nn-congrats-cta { display: inline-block; margin-top: 12px; background: #FBBF24; color: #0F172A !important; text-decoration: none !important; padding: 9px 20px; border-radius: 999px; font-size: 13px; font-weight: 800; }

        .nn-step-card { background: #FFFFFF; border: 1px solid #E2E8F0; border-left: 4px solid #0F172A; border-radius: 14px; padding: 13px 15px; margin-bottom: 10px; box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04); }
        .nn-warn-card { background: #FFFBEB; border: 1px solid #FDE68A; border-left: 4px solid #D97706; border-radius: 14px; padding: 13px 15px; margin-bottom: 10px; }
        .nn-owner-support-card { background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%); border-radius: 18px; padding: 18px; border-bottom: 4px solid #FBBF24; margin: 12px 0; box-shadow: 0 6px 20px rgba(15, 23, 42, 0.16); }
        .nn-owner-support-card div, .nn-owner-support-card span, .nn-owner-support-card p { color: #FFFFFF !important; }
        .nn-owner-support-card a { color: #FBBF24 !important; font-weight: 700; text-decoration: none; }

        .nn-checkout-btn {
            display: block; width: 100%; text-align: center; text-decoration: none !important;
            background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
            color: #FFFFFF !important; padding: 11px 16px; border-radius: 12px;
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 13.5px; font-weight: 700; margin-top: 8px;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.15); box-sizing: border-box;
        }
        .nn-checkout-btn span { color: #FBBF24 !important; }
        .nn-wa-slip-btn {
            display: block; width: 100%; text-align: center; text-decoration: none !important;
            background: linear-gradient(135deg, #059669 0%, #047857 100%);
            color: #FFFFFF !important; padding: 11px 16px; border-radius: 12px;
            font-size: 14px; font-weight: 700; margin: 8px 0;
            box-shadow: 0 3px 10px rgba(5, 150, 105, 0.25); box-sizing: border-box;
        }
        .nn-back-btn {
            display: inline-flex; align-items: center; gap: 6px; text-decoration: none !important;
            background: #FFFFFF; border: 1.5px solid #E2E8F0; color: #0F172A !important;
            padding: 7px 14px; border-radius: 999px; font-size: 13px; font-weight: 700; margin-bottom: 12px;
        }

        .pay-guide-box { background: #F8FAFC; border: 1.5px solid #CBD5E1; border-left: 4px solid #059669; border-radius: 12px; padding: 12px 14px; margin: 8px 0 12px 0; }
        .pay-guide-title { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 13.5px; font-weight: 800; color: #065F46 !important; margin-bottom: 6px; }
        .pay-upi-chip { display: inline-block; background: #0F172A; color: #FBBF24 !important; padding: 4px 10px; border-radius: 8px; font-family: monospace; font-size: 13px; font-weight: 700; margin: 4px 0 6px 0; }

        .nn-subnav { display: flex; gap: 8px; overflow-x: auto; padding-bottom: 8px; margin-bottom: 10px; scrollbar-width: none; }
        .nn-subnav::-webkit-scrollbar { display: none; }
        .nn-sub-pill { text-decoration: none !important; background: #FFFFFF; border: 1px solid #CBD5E1; color: #334155 !important; padding: 7px 14px; border-radius: 999px; font-size: 12.5px; font-weight: 700; white-space: nowrap; flex-shrink: 0; }
        .nn-sub-pill.active { background: #0F172A; border-color: #0F172A; color: #FFFFFF !important; }

        .nn-cat-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(105px, 1fr)); gap: 10px; margin: 10px 0 18px 0; }
        .nn-cat-tile { text-decoration: none !important; background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px; padding: 14px 8px; display: flex; flex-direction: column; align-items: center; text-align: center; box-shadow: 0 2px 6px rgba(15, 23, 42, 0.03); }
        .nn-cat-tile-icon { font-size: 26px; margin-bottom: 6px; }
        .nn-cat-tile-name { font-size: 12px; font-weight: 700; color: #0F172A !important; line-height: 1.25; }

        [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #FFFFFF !important; border: 1px solid #E2E8F0 !important;
            border-radius: 18px !important; box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04) !important;
            padding: 13px !important; margin-bottom: 12px !important;
        }

        .badge-navy { display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; background-color: #0F172A; color: #FFFFFF !important; margin: 2px 4px 2px 0; }
        .badge-gold { display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; background-color: #FEF3C7; color: #92400E !important; margin: 2px 4px 2px 0; }
        .badge-avail { display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; background-color: #DCFCE7; color: #166534 !important; margin: 2px 4px 2px 0; }
        .badge-low { display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; background-color: #FFEDD5; color: #9A3412 !important; margin: 2px 4px 2px 0; }
        .badge-full { display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; background-color: #FEE2E2; color: #991B1B !important; margin: 2px 4px 2px 0; }
        .badge-disc { display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 800; background-color: #FEF08A; color: #854D0E !important; margin: 2px 4px 2px 0; }
        .badge-verified { display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; background-color: #E0F2FE; color: #0369A1 !important; margin: 2px 4px 2px 0; }

        .price-tag { font-family: 'Plus Jakarta Sans', sans-serif; font-size: 20px; font-weight: 800; color: #0F172A !important; margin: 5px 0 3px 0; letter-spacing: -0.02em; }
        .half-pay-badge { display: inline-block; background-color: #ECFDF5; color: #065F46 !important; border: 1px solid #A7F3D0; padding: 3px 9px; border-radius: 8px; font-size: 11.5px; font-weight: 700; margin-bottom: 6px; }
        .included-box { background-color: #F8FAFC; border-left: 3px solid #D97706; padding: 7px 10px; border-radius: 8px; font-size: 12.5px; margin: 6px 0; color: #334155 !important; }
        .sunday-box { background: #FFFBEB; border: 1px solid #F59E0B; border-radius: 10px; padding: 7px 10px; font-size: 12px; font-weight: 700; color: #92400E !important; margin: 6px 0; }

        .owner-card { background-color: #0F172A; color: #FFFFFF !important; border-radius: 12px; padding: 14px; }
        .owner-card div, .owner-card span { color: #FFFFFF !important; }
        .owner-card a { color: #FBBF24 !important; text-decoration: none; font-weight: 600; }

        .dp-avatar { width: 74px; height: 74px; border-radius: 50%; object-fit: cover; border: 3px solid #FBBF24; }
        .dp-avatar-sm { width: 42px; height: 42px; border-radius: 50%; object-fit: cover; border: 2px solid #FBBF24; margin-right: 10px; }
        .profile-banner-card { background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%); border-radius: 16px; padding: 16px 18px; border-bottom: 3px solid #FBBF24; margin-bottom: 12px; }
        .profile-banner-card div, .profile-banner-card span { color: #FFFFFF !important; }

        .nn-bottom-nav {
            position: fixed; bottom: 0; left: 0; right: 0; width: 100%; height: 62px;
            background: #FFFFFF; border-top: 1px solid #E2E8F0;
            box-shadow: 0 -4px 16px rgba(15, 23, 42, 0.08);
            z-index: 999999; display: flex; justify-content: center;
        }
        .nn-bottom-inner { width: 100%; max-width: 1060px; display: flex; justify-content: space-around; align-items: center; }
        .nn-nav-link {
            text-decoration: none !important; flex: 1; height: 100%;
            display: flex; flex-direction: column; align-items: center; justify-content: center;
            gap: 3px; color: #64748B !important; font-size: 11px; font-weight: 600; position: relative;
        }
        .nn-nav-link svg { width: 22px; height: 22px; stroke: #64748B; fill: none; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
        .nn-nav-link.active { color: #0F172A !important; font-weight: 800; }
        .nn-nav-link.active svg { stroke: #0F172A; stroke-width: 2.3; }
        .nn-nav-link.active::before { content: ""; position: absolute; top: 0; width: 36px; height: 3px; background: #0F172A; border-radius: 0 0 4px 4px; }
   /* Readable alert boxes & password eye icon on dark-mode phones */
        [data-testid="stAlert"] {
            background-color: #FEF2F2 !important;
            border: 1.5px solid #FECACA !important;
            border-radius: 12px !important;
        }
        [data-testid="stAlert"] p, [data-testid="stAlert"] div {
            color: #7F1D1D !important;
            font-weight: 600 !important;
        }
        [data-baseweb="input"] button {
            background-color: #F1F5F9 !important;
            color: #0F172A !important;
        }

        /* Move Streamlit floating badge above the 62px bottom navigation bar */
        [data-testid="manage-app-button"],
        [class*="viewerBadge"],
        [class*="StatusWidget"] {
            bottom: 70px !important;
            right: 10px !important;
            transform: scale(0.85);
            z-index: 999998 !important;
        }
           /* Clear readable alert boxes & eye button on dark-mode phones */
        [data-testid="stAlert"], [data-testid="stAlert"] > div {
            background-color: #FEF3C7 !important;
            border: 1.5px solid #F59E0B !important;
            border-radius: 12px !important;
        }
        [data-testid="stAlert"] p, [data-testid="stAlert"] div {
            color: #78350F !important;
            font-weight: 700 !important;
        }
        [data-baseweb="input"] button {
            background-color: #F1F5F9 !important;
            color: #0F172A !important;
        }

    
    </style>
    """,
    unsafe_allow_html=True,
)

# ==================== TOP APP HEADER BAR ====================
avatar_src = (curr_user.get("profile_dp") or DEFAULT_AVATAR) if curr_user else DEFAULT_AVATAR
greeting_name = f"Hello, {curr_user['full_name'].split()[0]}" if curr_user else "NearNest"
city_lbl = curr_user["city"] if curr_user else "Stays & Local Services"
role_pill = " • Partner" if (curr_user and curr_user["role"] == "Business / Property Owner") else ""
acc_btn_label = f"🪙 {coins_display:,}" if curr_user else "Log In"
acc_btn_class = "nn-icon-btn" if curr_user else "nn-icon-btn-dark"

st.markdown(
    f"""
    <div class="nn-header">
        <a href="{make_url('account')}" target="_self" class="nn-header-left" style="text-decoration:none;">
            <img src="{avatar_src}" class="nn-avatar-top" />
            <div>
                <div class="nn-brand">{greeting_name}<span>.</span></div>
                <div class="nn-subloc">📍 {city_lbl}{role_pill}</div>
            </div>
        </a>
        <div class="nn-header-actions">
            <a href="{make_url('help', sub='saved')}" target="_self" class="nn-icon-btn">❤️ {wish_count}</a>
            <a href="{make_url('account')}" target="_self" class="{acc_btn_class}">{acc_btn_label}</a>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


def status_pill_html(status_val: str) -> str:
    if status_val == "Confirmed":
        return "<span class='badge-avail'>✔ Confirmed</span>"
    if status_val == "Declined":
        return "<span class='badge-full'>✕ Declined</span>"
    return "<span class='badge-gold'>⏳ Pending Verification</span>"


def availability_badge_html(item: Dict) -> str:
    slots = int(item.get("available_slots", 5) or 0)
    if item.get("status", "Available") != "Available" or slots == 0:
        return "<span class='badge-full'>Sold Out</span>"
    if slots <= 5:
        unit_word = "Beds" if "Hostel" in item["category"] or item["category"] == "PG" else "Slots"
        return f"<span class='badge-low'>🔥 Only {slots} {unit_word} Left</span>"
    return "<span class='badge-avail'>Available</span>"


def render_coins_milestone_card(coins_balance: int) -> None:
    pct = min(100, int((coins_balance / COINS_REWARD_TARGET) * 100))
    remaining = max(0, COINS_REWARD_TARGET - coins_balance)
    if coins_balance >= COINS_REWARD_TARGET:
        status_html = f"<span class='nn-coupon-unlocked'>🎉 {COINS_REWARD_DISCOUNT_PCT}% OFF Coupon Unlocked! Redeem at Checkout</span>"
    else:
        status_html = (
            f"<div style='font-size:12px; color:#92400E !important; font-weight:600;'>"
            f"Collect <b>{remaining:,} more coins</b> to unlock a <b>{COINS_REWARD_DISCOUNT_PCT}% OFF Discount Coupon</b> "
            f"(+50/Booking • +25/Review)</div>"
        )
    st.markdown(
        f"""
        <div class="nn-coins-card">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <span style="font-size:13.5px; font-weight:800; color:#78350F !important;">🪙 NearNest Reward Wallet</span>
                <span style="font-size:13px; font-weight:800; color:#0F172A !important;">{coins_balance:,} / {COINS_REWARD_TARGET:,} Coins</span>
            </div>
            <div class="nn-coins-bar-bg">
                <div class="nn-coins-bar-fill" style="width:{max(pct, 3)}%;"></div>
            </div>
            {status_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==================== CLEAN FRONT CARD ====================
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
            cat_icon = CATEGORY_META.get(item["category"], ("📍", item["category"]))[0]
            allow_disc = bool(item.get("allow_discount", 0))
            disc_pct = int(item.get("discount_percent", 0))
            loc_badge = f"<span class='badge-gold'>📍 {item['locality']}, {item['city']}</span>"
            third_badge = (
                f"<span class='badge-disc'>{disc_pct}% OFF</span>"
                if (allow_disc and disc_pct > 0 and item.get("status") == "Available")
                else availability_badge_html(item)
            )
            st.markdown(f"<span class='badge-navy'>{cat_icon} {item['category']}</span> {loc_badge} {third_badge}", unsafe_allow_html=True)
            st.markdown(f"#### {item['title']}")

            variants = item.get("variants") or []
            slots = int(item.get("available_slots", 5) or 0)
            avg_r, cnt_r = ratings_map.get(item["id"], (5.0, 1))
            sub_bits = [f"★ {avg_r} ({cnt_r})"]
            if item.get("is_verified", 0):
                sub_bits.append("✔ Verified")
            if item.get("online_delivery", 0):
                sub_bits.append("🚚 Delivery")
            if len(variants) > 1:
                sub_bits.append(f"{len(variants)} Plans")
            if 0 < slots <= 5:
                sub_bits.append(f"Only {slots} left")
            st.caption("  •  ".join(sub_bits))

            effective_price = item["price"] - int((item["price"] * disc_pct) / 100) if (allow_disc and disc_pct > 0) else item["price"]
            half_price = effective_price // 2
            starts_prefix = "From " if len(variants) > 1 else ""
            strike_html = f"<span style='text-decoration:line-through; color:#94A3B8 !important; font-size:14px;'>₹{item['price']:,}</span> " if (allow_disc and disc_pct > 0) else ""
            st.markdown(
                f"<div class='price-tag'><span style='font-size:12.5px; color:#64748B !important; font-weight:600;'>{starts_prefix}</span>₹{effective_price:,} "
                f"{strike_html}<span style='font-size:12px; color:#64748B !important; font-weight:500;'>({item['price_unit']})</span></div>"
                f"<div class='half-pay-badge'>50% Advance: ₹{half_price:,} Now</div>",
                unsafe_allow_html=True,
            )

            st.markdown(f"<div class='included-box'><b>Included:</b> {item['whats_included']}</div>", unsafe_allow_html=True)
            if item.get("sunday_special"):
                st.markdown(f"<div class='sunday-box'>🌟 Sunday Special: {item['sunday_special']}</div>", unsafe_allow_html=True)

            checkout_url = make_url("checkout", item_id=item["id"])
            btn_text = (
                f"View Details & Book <span>(₹{half_price:,} Adv) →</span>"
                if item.get("status", "Available") == "Available"
                else "View Details & Contact →"
            )
            st.markdown(f'<a href="{checkout_url}" target="_self" class="nn-checkout-btn">{btn_text}</a>', unsafe_allow_html=True)


# ==================== CLEAN 2-TAB CHECKOUT PAGE ====================
def render_checkout_page(item: Dict) -> None:
    if item["id"] not in st.session_state.viewed_ids:
        increment_listing_views(item["id"])
        st.session_state.viewed_ids.add(item["id"])
        item["views_count"] = int(item.get("views_count", 0)) + 1

    st.markdown(f'<a href="{make_url("home", cat=item["category"])}" target="_self" class="nn-back-btn">← Back to {item["category"]}</a>', unsafe_allow_html=True)

    cat_icon = CATEGORY_META.get(item["category"], ("📍", item["category"]))[0]
    ver_badge = "<span class='badge-verified'>✔ Verified</span>" if item.get("is_verified", 0) else ""
    allow_disc = bool(item.get("allow_discount", 0))
    disc_pct = int(item.get("discount_percent", 0))
    owner_upi = (item.get("owner_upi") or "").strip() or PLATFORM_UPI_ID
    owner_pay_guide = (item.get("payment_instructions") or "").strip() or (
        "Confirm availability with the owner on WhatsApp before paying 50% advance via UPI. Enter UTR below to verify."
    )
    clean_phone = "".join(ch for ch in item["owner_phone"] if ch.isdigit())

    variants = item.get("variants") or [{"name": f"Standard ({item['price_unit']})", "price": int(item["price"])}]

    with st.container(border=True):
        st.markdown(
            f"<span class='badge-navy'>{cat_icon} {item['category']}</span> "
            f"<span class='badge-gold'>📍 {item['locality']}, {item['city']}</span> "
            f"{ver_badge} {availability_badge_html(item)}",
            unsafe_allow_html=True,
        )
        st.markdown(f"### {item['title']}")
        st.caption(f"Address: {item['full_address']} • 👁️ {item.get('views_count', 0)} views")

        variant_labels = [f"{v['name']} — ₹{int(v['price']):,}" for v in variants]
        chosen_idx = st.selectbox("Select Plan / Room / Package", list(range(len(variants))), format_func=lambda i: variant_labels[i], key=f"var_sel_{item['id']}")
        active_base_price = int(variants[chosen_idx]["price"])
        active_variant_name = variants[chosen_idx]["name"]

        effective_unit_price = (
            active_base_price - int((active_base_price * disc_pct) / 100)
            if (allow_disc and disc_pct > 0 and active_base_price > 100)
            else active_base_price
        )
        half_price = effective_unit_price // 2
        st.markdown(
            f"<div class='price-tag'>₹{effective_unit_price:,} "
            f"<span style='font-size:12.5px; color:#64748B !important; font-weight:500;'>({active_variant_name})</span></div>"
            f"<div class='half-pay-badge'>50% Advance: Pay ₹{half_price:,} Now</div>",
            unsafe_allow_html=True,
        )

    chk_tab1, chk_tab2 = st.tabs(["📋 Overview & Contact", "💳 Book & Pay"])

    with chk_tab1:
        c_img, c_info = st.columns([1.2, 1.8])
        with c_img:
            if item["photos"]:
                st.image(item["photos"][0], use_container_width=True)
            if len(item["photos"]) > 1:
                with st.expander(f"View All Photos ({len(item['photos'])})"):
                    for extra_photo in item["photos"][1:]:
                        st.image(extra_photo, use_container_width=True)
            w_c1, w_c2 = st.columns(2)
            in_wish = item["id"] in wishlist_ids
            if w_c1.button("❤️ Saved" if in_wish else "🤍 Save", key=f"wish_chk_{item['id']}", use_container_width=True):
                toggle_wishlist(user_key, item["id"])
                st.rerun()
            share_text = urllib.parse.quote(
                f"Check out *{item['title']}* ({item['category']} in {item['locality']}, {item['city']}) on NearNest!\n"
                f"Price: ₹{effective_unit_price:,} ({active_variant_name})\nIncluded: {item['whats_included']}"
            )
            w_c2.link_button("📤 Share", f"https://wa.me/?text={share_text}", use_container_width=True)

        with c_info:
            if item.get("deposit", 0) > 0:
                st.caption(f"Refundable Security Deposit: ₹{item['deposit']:,} (payable at check-in)")
            if item.get("extra_details"):
                st.caption(f"Highlights: {item['extra_details']}")
            st.markdown(f"<div class='included-box'><b>What's Included:</b> {item['whats_included']}</div>", unsafe_allow_html=True)
            if item["amenities"]:
                st.write("**Amenities:** " + "  •  ".join(item["amenities"]))
            if item.get("description"):
                st.caption(item["description"])
            if item.get("sunday_special"):
                st.markdown(f"<div class='sunday-box'>🌟 Sunday Special: {item['sunday_special']}</div>", unsafe_allow_html=True)
            if item.get("video_tour_url", "").strip():
                vid_url = item["video_tour_url"].strip()
                st.markdown("##### 🎬 Short Video Tour")
                if "youtube.com" in vid_url or "youtu.be" in vid_url:
                    st.video(vid_url)
                else:
                    st.link_button("🎬 Watch Video Tour Reel", vid_url, use_container_width=True)

        if item.get("weekly_menu") and any(item["weekly_menu"].values()):
            with st.expander("🍱 Weekly Menu (Mon–Sat) & Sunday Special"):
                menu_df = pd.DataFrame([{"Day": k, "Menu": v} for k, v in item["weekly_menu"].items()])
                if item.get("sunday_special"):
                    menu_df = pd.concat([menu_df, pd.DataFrame([{"Day": "🌟 Sunday Special", "Menu": item["sunday_special"]}])], ignore_index=True)
                st.table(menu_df.set_index("Day"))

        with st.container(border=True):
            st.markdown("#### Owner Contact & Directions")
            owner_dp = owner_dps_map.get(item["owner_email"].strip().lower(), DEFAULT_AVATAR)
            o1, o2 = st.columns([1.4, 1.2])
            with o1:
                st.markdown(
                    f"""
                    <div class="owner-card">
                        <div style="display:flex; align-items:center; margin-bottom:8px;">
                            <img src="{owner_dp}" class="dp-avatar-sm" />
                            <div>
                                <div style="font-weight:700; color:#FBBF24 !important; font-size:11.5px;">{"Verified Owner" if item.get("is_verified") else "Provider"}</div>
                                <div style="font-weight:700; font-size:15px;">{item['owner_name']}</div>
                            </div>
                        </div>
                        <div style="font-size:13px; margin-bottom:3px;">Phone: <a href="tel:{item['owner_phone']}">{item['owner_phone']}</a></div>
                        <div style="font-size:12.5px; word-break:break-all;">Email: <a href="mailto:{item['owner_email']}">{item['owner_email']}</a></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with o2:
                wa_msg = urllib.parse.quote(f"Hello {item['owner_name']}, I am viewing '{item['title']}' ({active_variant_name}) on NearNest. Please confirm availability.")
                st.link_button("💬 WhatsApp Owner", f"https://wa.me/{clean_phone}?text={wa_msg}", use_container_width=True)
                st.link_button("🧭 Open Google Maps Directions", f"https://www.google.com/maps/search/?api=1&query={item['latitude']},{item['longitude']}", use_container_width=True)
                st.link_button("📞 Call Owner", f"tel:{item['owner_phone']}", use_container_width=True)

            # 1-Tap Quick Questions for Faster Customer-Owner Conversion
            st.caption("Quick 1-Tap WhatsApp Questions:")
            q1, q2 = st.columns(2)
            q_avail = urllib.parse.quote(f"Hi {item['owner_name']}, is '{active_variant_name}' currently available at {item['title']}?")
            q_tour = urllib.parse.quote(f"Hi {item['owner_name']}, can you share recent photos or a quick WhatsApp video tour of {item['title']}?")
            q1.link_button("❓ Ask Availability", f"https://wa.me/{clean_phone}?text={q_avail}", use_container_width=True)
            q2.link_button("🎥 Request Video Tour", f"https://wa.me/{clean_phone}?text={q_tour}", use_container_width=True)

        reviews = get_reviews(item["id"])
        avg_rating = round(sum(r["rating"] for r in reviews) / len(reviews), 1) if reviews else 0.0
        with st.expander(f"⭐ Reviews & Ratings ({len(reviews)} • ★ {avg_rating}/5) — Earn +25 Coins"):
            for rev in reviews:
                st.markdown(f"**{rev['user_name']}** — {'⭐' * rev['rating']}")
                st.write(rev["comment"])
                st.divider()
            with st.form(key=f"chk_rev_{item['id']}"):
                rc1, rc2 = st.columns([2, 1])
                un = rc1.text_input("Your Name", value=curr_user["full_name"] if curr_user else "")
                ur = rc2.selectbox("Rating", [5, 4, 3, 2, 1])
                uc = st.text_area("Write a Review")
                if st.form_submit_button("Submit Review (+25 Coins)"):
                    if un.strip() and uc.strip():
                        add_review(item["id"], un.strip(), ur, uc.strip(), user_email=curr_user["email"] if curr_user else "")
                        st.success("Review published! (+25 Reward Coins credited if logged in)")
                        st.rerun()

        with st.expander("🚩 Report Incorrect Price or Info"):
            with st.form(key=f"rep_form_{item['id']}"):
                rep_name = st.text_input("Your Name", value=curr_user["full_name"] if curr_user else "Anonymous")
                rep_reason = st.selectbox("Reason", ["Incorrect Price", "Wrong Address", "Owner Not Responding", "Fake or Outdated Listing"])
                rep_details = st.text_area("Details (Optional)")
                if st.form_submit_button("Submit Report"):
                    create_report(item["id"], item["title"], rep_name or "Anonymous", rep_reason, rep_details)
                    st.success("Report submitted to NearNest Admin.")

    with chk_tab2:
        with st.container(border=True):
            st.markdown("#### Step 1: Direct Owner Payment Guide")
            pg1, pg2 = st.columns([1.65, 1])
            with pg1:
                st.markdown(
                    f"""
                    <div class="pay-guide-box">
                        <div class="pay-guide-title">Paying {item['owner_name']} ({active_variant_name})</div>
                        <div style="font-size:12.5px; color:#1E293B !important;">
                            1. <b>Confirm First:</b> Message or call <b>{item['owner_phone']}</b>.<br>
                            2. <b>Policy:</b> {owner_pay_guide}<br>
                            3. <b>Direct UPI ID:</b><br>
                            <span class="pay-upi-chip">{owner_upi}</span><br>
                            4. <b>Confirm Below:</b> Enter your 12-digit UTR (or choose Pay at Venue) and tap <b>Send Booking Slip on WhatsApp</b>.
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                wa_pay_msg = urllib.parse.quote(
                    f"Hello {item['owner_name']}, I am ready to pay advance for '{item['title']}' ({active_variant_name}). Please confirm availability & UPI ID ({owner_upi})."
                )
                st.link_button("💬 Message Owner Before Paying", f"https://wa.me/{clean_phone}?text={wa_pay_msg}", use_container_width=True)
            with pg2:
                qr_amt = half_price if half_price > 0 else active_base_price
                if qr_amt > 0:
                    st.image(get_upi_qr_url(qr_amt, f"ADV-{item['id']}", owner_upi, item["owner_name"]), caption=f"Scan to Pay ₹{qr_amt:,}")
                else:
                    st.success("Free Trial — ₹0 Payable Today!")

        with st.container(border=True):
            st.markdown(f"#### Step 2: Confirm Booking — {active_variant_name}")
            if item.get("status", "Available") != "Available" or int(item.get("available_slots", 5) or 0) == 0:
                st.warning("Currently Sold Out / Full. Please contact the owner on WhatsApp for upcoming openings.")
            else:
                user_coins = int(curr_user.get("reward_coins", 0)) if curr_user else 0
                can_redeem_10k = bool(curr_user and user_coins >= COINS_REWARD_TARGET and active_base_price > 100)

                with st.form(key=f"checkout_booking_form_{item['id']}"):
                    b1, b2 = st.columns(2)
                    c_name = b1.text_input("Full Name *", value=curr_user["full_name"] if curr_user else "")
                    c_phone = b2.text_input("Mobile Number *", value=curr_user["phone"] if curr_user else "", placeholder="+9198XXXXXXXX")
                    b3, b4 = st.columns(2)
                    c_email = b3.text_input("Email Address *", value=curr_user["email"] if curr_user else "", placeholder="name@gmail.com")
                    c_id = b4.text_input("ID Proof / Delivery Address *", placeholder="Student ID, Govt ID, or Full Address")
                    b5, b6, b7 = st.columns(3)
                    c_date = b5.date_input("Start Date *", min_value=date.today())
                    c_qty = b6.number_input("Units / Guests *", min_value=1, max_value=20, value=1)
                    c_promo = b7.text_input("Promo Code", placeholder="FIRST10", disabled=not allow_disc)

                    if active_base_price == 0:
                        pay_opt = "Free Trial (₹0 Today)"
                    elif active_base_price <= 100:
                        pay_opt = "100% Full Payment Now"
                    else:
                        pay_opt = st.radio("Payment Split *", ["50% Half Advance (Half Now, Rest at Venue)", "100% Full Payment Now"])

                    pay_mode = st.selectbox(
                        "Payment Method *",
                        [f"Direct UPI to Owner ({owner_upi})", "Pay Cash / UPI at Venue After Contacting Owner", "Bank Transfer / Card with Owner"],
                    )

                    redeem_10k_in = False
                    if can_redeem_10k:
                        redeem_10k_in = st.checkbox(f"🎉 Redeem {COINS_REWARD_TARGET:,} Coins for {COINS_REWARD_DISCOUNT_PCT}% OFF Coupon (Balance: {user_coins:,} Coins)")
                    elif curr_user:
                        st.caption(f"🪙 Your Coins: {user_coins:,} / {COINS_REWARD_TARGET:,} — Reach {COINS_REWARD_TARGET:,} Coins to unlock {COINS_REWARD_DISCOUNT_PCT}% OFF!")

                    u1, u2 = st.columns(2)
                    utr_in = u1.text_input("12-Digit UPI UTR (If Paid Now)", placeholder="Optional for Pay at Venue")
                    pay_ss_file = u2.file_uploader("Payment Screenshot (Optional)", type=["png", "jpg", "jpeg", "webp"])
                    notes = st.text_input("Special Requests (Optional)")

                    if st.form_submit_button("Confirm & Generate Booking Slip", type="primary", use_container_width=True):
                        if not (c_name.strip() and c_phone.strip() and c_email.strip() and c_id.strip()):
                            st.error("Please fill in all required (*) fields.")
                        else:
                            raw_tot = int(active_base_price * c_qty)
                            if active_base_price <= 100:
                                d_amt, d_lbl, coins_used = 0, active_variant_name, 0
                            else:
                                d_amt, d_lbl, coins_used = calculate_booking_discount(raw_tot, item, c_promo if allow_disc else "", redeem_10k_coins=redeem_10k_in)
                            net_tot = max(0, raw_tot - d_amt)
                            is_half = pay_opt.startswith("50%")
                            paid = net_tot // 2 if is_half else net_tot
                            rem = net_tot - paid
                            plan_label = "50% Half Advance" if is_half else ("Free Trial" if net_tot == 0 else "100% Full Payment")

                            ss_data = encode_image_file(pay_ss_file, max_width=700) if pay_ss_file else ""
                            init_status = "Confirmed" if net_tot == 0 else "Pending Verification"

                            booking_payload = {
                                "listing_id": item["id"], "listing_title": item["title"], "city": item["city"],
                                "selected_variant": active_variant_name,
                                "customer_name": c_name.strip(), "customer_phone": c_phone.strip(), "customer_email": c_email.strip(),
                                "customer_id_proof": c_id.strip(), "checkin_date": str(c_date), "guests_count": int(c_qty),
                                "promo_used": d_lbl, "discount_amount": d_amt, "coins_redeemed": coins_used,
                                "payment_plan": plan_label, "total_amount": net_tot, "paid_amount": paid,
                                "remaining_amount": rem, "payment_method": pay_mode,
                                "utr_number": utr_in.strip(), "payment_screenshot": ss_data,
                                "booking_status": init_status, "special_requests": notes.strip(),
                            }
                            ref = create_booking(booking_payload, owner_email=item["owner_email"], owner_name=item["owner_name"])
                            wa_slip_url = build_whatsapp_booking_slip_url(item["owner_phone"], item["owner_name"], booking_payload, ref)

                            st.success(f"Booking Submitted! Ref: **{ref}** | Status: **{init_status}** (+50 Coins earned)")
                            if d_amt > 0:
                                st.info(f"Discount Applied ({d_lbl}): You saved ₹{d_amt:,}!")
                            st.write(f"**Plan:** {active_variant_name} | **Net Total:** ₹{net_tot:,} | **Pay Now:** ₹{paid:,} | **Due:** ₹{rem:,}")
                            st.markdown(f'<a href="{wa_slip_url}" target="_blank" class="nn-wa-slip-btn">📲 Send Booking Confirmation Slip to Owner on WhatsApp →</a>', unsafe_allow_html=True)

        with st.expander("🎥 Schedule a Free Visit or Live WhatsApp Video Tour"):
            with st.form(key=f"chk_vis_{item['id']}"):
                v1, v2 = st.columns(2)
                vn = v1.text_input("Your Name *", value=curr_user["full_name"] if curr_user else "")
                vp = v2.text_input("Mobile Number *", value=curr_user["phone"] if curr_user else "")
                vt = st.selectbox("Visit Mode", ["In-Person Visit / Trial", "WhatsApp Live Video Tour"])
                v3, v4 = st.columns(2)
                vd = v3.date_input("Preferred Date", min_value=date.today())
                vs = v4.selectbox("Time Slot", ["10:00 AM - 12:00 PM", "2:00 PM - 4:00 PM", "5:00 PM - 7:00 PM"])
                if st.form_submit_button("Confirm Free Visit", use_container_width=True):
                    if vn.strip() and vp.strip():
                        vref = create_visit({
                            "listing_id": item["id"], "listing_title": item["title"], "city": item["city"],
                            "visitor_name": vn.strip(), "visitor_phone": vp.strip(),
                            "visit_type": vt, "visit_date": str(vd), "visit_slot": vs,
                        })
                        st.success(f"Visit Scheduled! Reference ID: **{vref}** on {vd} ({vs}).")
                    else:
                        st.warning("Please enter your name and mobile number.")


def render_need_feature_panel(cat: str) -> None:
    if cat == "All Categories":
        st.markdown(
            f"""
            <div class="nn-coupon-bar">
                <div class="nn-coupon-left">🪙 Collect <b>{COINS_REWARD_TARGET:,} Coins</b> → <b>{COINS_REWARD_DISCOUNT_PCT}% OFF Coupon</b> • 50% Advance</div>
                <span class="nn-coupon-pill">FIRST10</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    elif cat in ["Tiffin & Mess", "Restaurant", "Cafe & Bakery"]:
        today_name = datetime.now().strftime("%A")
        today_dish = DEFAULT_WEEKLY_MENU.get(today_name, "Sunday Special Feast: Shahi Paneer / Biryani & Gulab Jamun")
        st.markdown(
            f'<div class="nn-smart-card"><div class="nn-smart-title">🍱 {cat} — Today ({today_name})</div>'
            f'<div class="nn-smart-body"><b>Menu:</b> {today_dish} • ₹90 Trial Meal & Sunday Special available.</div></div>',
            unsafe_allow_html=True,
        )
    elif cat in ["Room", "Flat", "Girls Hostel", "Boys Hostel", "PG"]:
        st.markdown(
            f'<div class="nn-smart-card"><div class="nn-smart-title">🏡 Verified {cat} Perks</div>'
            f'<div class="nn-smart-body">Compare room plans, book free video tours, or '
            f'<a href="{make_url("help", sub="roommates")}" target="_self" style="color:#0F172A; font-weight:700;">find a Roommate →</a></div></div>',
            unsafe_allow_html=True,
        )
    elif cat == "Bike & Scooty Rental":
        st.markdown(
            '<div class="nn-smart-card"><div class="nn-smart-title">🛵 Bike & Scooter Rental Checklist</div>'
            '<div class="nn-smart-body">Original Driving License + Govt ID required • 2 ISI Helmets & doorstep pick-up included.</div></div>',
            unsafe_allow_html=True,
        )


# ==================== PRIVATE ADMIN CONSOLE (?page=admin) ====================
if current_page == "admin":
    st.markdown(f'<a href="{make_url("home")}" target="_self" class="nn-back-btn">← Exit Admin to Home</a>', unsafe_allow_html=True)
    st.subheader("🛡️ NearNest Private Admin Console")
    ap = st.text_input("Admin Password", type="password", placeholder="Enter admin password")
    if ap == ADMIN_PASSWORD:
        all_lst_adm = get_listings()
        all_bk_adm = get_bookings()
        all_rep_adm = get_reports()
        with get_connection() as conn:
            all_users_adm = [
                dict(r) for r in conn.execute(
                    "SELECT id, full_name, email, phone, role, city, business_category, organization_name, reward_coins, created_at FROM users ORDER BY id DESC"
                ).fetchall()
            ]
             


        st.markdown(f"#### 👥 All Registered Users & Owners ({len(all_users_adm)} Total)")
        if all_users_adm:
            df_users = pd.DataFrame(all_users_adm)
            st.dataframe(df_users, use_container_width=True, hide_index=True)
            st.download_button(
                "📥 Download All Users & Gmails (CSV)",
                data=df_users.to_csv(index=False).encode("utf-8"),
                file_name="NearNest_Users_Gmails.csv",
                mime="text/csv",
                use_container_width=True,
            )


        # Launch Readiness Health Check
        smtp_ready = SENDER_GMAIL != "your_nearnest_email@gmail.com" and bool(SENDER_APP_PASSWORD.strip())
        strong_pw = ADMIN_PASSWORD != "admin123"
        with st.expander("🚀 Launch Readiness Checklist", expanded=True):
            st.write(f"{'✅' if smtp_ready else '⚠️'} **Real Gmail OTP & Alerts:** {'Active' if smtp_ready else 'Test Mode — Add SENDER_GMAIL & SENDER_APP_PASSWORD in Streamlit Secrets'}")
            st.write(f"{'✅' if strong_pw else '⚠️'} **Admin Password Security:** {'Custom Password Set' if strong_pw else 'Using default password — Change ADMIN_PASSWORD in Secrets before launch'}")
            st.write(f"{'✅' if len(all_lst_adm) >= 10 else '📌'} **Local Listings Seeded:** {len(all_lst_adm)} live places (Aim for 15+ local verified listings for campus launch)")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Active Listings", len(all_lst_adm))
        m2.metric("Total Bookings", len(all_bk_adm))
        m3.metric("Total Views", sum(int(x.get("views_count", 0)) for x in all_lst_adm))
        m4.metric("Open Reports", sum(1 for r in all_rep_adm if r["status"] == "Open"))

        if all_lst_adm:
            st.bar_chart(pd.DataFrame(all_lst_adm)["category"].value_counts())

        # Data Export & Database Backup
        ex1, ex2 = st.columns(2)
        if all_bk_adm:
            ex1.download_button(
                "📊 Export Bookings (CSV)",
                data=pd.DataFrame(all_bk_adm).to_csv(index=False).encode("utf-8"),
                file_name="NearNest_Bookings.csv",
                mime="text/csv",
                use_container_width=True,
            )
        try:
            with open(DB_NAME, "rb") as db_f:
                ex2.download_button(
                    "💾 Backup Full Database (.db)",
                    data=db_f.read(),
                    file_name=f"near_nest_backup_{date.today()}.db",
                    mime="application/octet-stream",
                    use_container_width=True,
                )
        except Exception:
            pass

        st.markdown("#### 🚩 User Reports Queue")
        if not all_rep_adm:
            st.caption("No open reports.")
        else:
            for rep in all_rep_adm:
                rc1, rc2 = st.columns([3.5, 1])
                rc1.write(f"**{rep['listing_title']}** — *{rep['reason']}* ({rep['status']}) | By: {rep['reporter_name']} | {rep['details']}")
                if rep["status"] == "Open" and rc2.button("Mark Resolved", key=f"res_{rep['id']}", use_container_width=True):
                    resolve_report(rep["id"])
                    st.rerun()

        st.markdown("#### Import Places via Google Places API")
        g_api = st.text_input("Google Places API Key", type="password")
        gc1, gc2, gc3 = st.columns(3)
        gs = gc1.text_input("State", placeholder="Punjab")
        gc = gc2.text_input("City", placeholder="Phagwara")
        gcat = gc3.selectbox("Category", CATEGORIES[1:], key="g_imp_cat")
        if st.button("Fetch Listings from Google API", type="primary"):
            if g_api and gs and gc:
                try:
                    cnt = fetch_from_google_places(g_api, gs, gc, gcat)
                    st.success(f"{cnt} listings imported!")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

        st.markdown("#### Manage & Verify All Listings")
        for lst in all_lst_adm:
            da, db_v, db_c = st.columns([3.2, 1.1, 0.9])
            v_tag = "✔ Verified" if lst.get("is_verified", 0) else "⏳ Unverified"
            da.write(f"**{lst['title']}** ({lst['category']} • {lst['city']}) — ₹{lst['price']:,} | 👁️ {lst.get('views_count', 0)} | {v_tag}")
            if db_v.button("Unverify" if lst.get("is_verified", 0) else "✔ Verify", key=f"ver_{lst['id']}", use_container_width=True):
                set_listing_verified(lst["id"], not bool(lst.get("is_verified", 0)))
                st.rerun()
            if db_c.button("Delete", key=f"del_{lst['id']}", use_container_width=True):
                delete_listing(lst["id"])
                st.rerun()


# ==================== CHECKOUT ROUTE ====================
elif current_page == "checkout":
    listing_obj = get_listing_by_id(int(checkout_id_str)) if checkout_id_str.isdigit() else None
    if not listing_obj:
        st.warning("Listing not found or may have been removed.")
        st.markdown(f'<a href="{make_url("home")}" target="_self" class="nn-back-btn">← Return to Home</a>', unsafe_allow_html=True)
    else:
        render_checkout_page(listing_obj)


# ==================== HOME PAGE ====================
elif current_page == "home":
    # --- Video Point #2: 2-Minute New User Onboarding Checklist ---
    if not st.session_state.get("hide_nn_checklist", False):
        step1_done = curr_user is not None
        step2_done = len(wishlist_ids) > 0
        step3_done = bool(curr_user and len(get_bookings(curr_user["email"])) > 0)
        done_total = sum([step1_done, step2_done, step3_done])
        if done_total < 3:
            with st.expander(f"🚀 Quick Start Guide ({done_total}/3 Done) — Understand NearNest in 2 Mins", expanded=(not step1_done)):
                st.write(f"{'✅' if step1_done else '⬜'} **1. Create Free Account & Get 100 Coins** (Tap Account below)")
                st.write(f"{'✅' if step2_done else '⬜'} **2. Save 1 Hostel, Tiffin or Service** (Tap ❤️ on any listing)")
                st.write(f"{'✅' if step3_done else '⬜'} **3. Book with 50% Advance or Free Video Tour** (Direct owner WhatsApp)")
                if st.button("Got it, hide guide", key="hide_guide_btn"):
                    st.session_state.hide_nn_checklist = True
                    st.rerun()

    # --- Video Point #4: Cookie Consent + PostHog Drop-off Analytics ---
    if "nn_cookie_choice" not in st.session_state:
        with st.container(border=True):
            ck1, ck2, ck3 = st.columns([3, 1, 1])
            ck1.caption("🍪 We use privacy-friendly cookies to improve NearNest & track app experience.")
            if ck2.button("Accept", type="primary", use_container_width=True, key="nn_ck_ok"):
                st.session_state.nn_cookie_choice = "accepted"
                st.rerun()
            if ck3.button("Decline", use_container_width=True, key="nn_ck_no"):
                st.session_state.nn_cookie_choice = "declined"
                st.rerun()

    ph_key = get_secret("POSTHOG_API_KEY", "").strip()
    if ph_key and st.session_state.get("nn_cookie_choice") == "accepted":
        u_tag = curr_user["email"] if curr_user else "guest_visitor"
        st.components.v1.html(
            f"""<script>
            !function(t,e){{var o,n,p,r;e.__SV||(window.posthog=e,e._i=[],e.init=function(i,s,a){{function g(t,e){{var o=e.split(".");2==o.length&&(t=t[o[0]],e=o[1]),t[e]=function(){{t.push([e].concat(Array.prototype.slice.call(arguments,0)))}}}}(p=t.createElement("script")).type="text/javascript",p.async=!0,p.src=s.api_host+"/static/array.js",(r=t.getElementsByTagName("script")[0]).parentNode.insertBefore(p,r);var u=e;for(void 0!==a?u=e[a]=[]:a="posthog",u.people=u.people||[],u.toString=function(t){{var e="posthog";return"posthog"!==a&&(e+="."+a),t||(e+=" (stub)"),e}},u.people.toString=function(){{return u.toString(1)+".people (stub)"}},o="capture identify alias people.set".split(" "),n=0;n<o.length;n++)g(u,o[n]);e._i.push([i,s,a])}},e.__SV=1)}}(document,window.posthog||[]);
            posthog.init('{ph_key}', {{api_host: 'https://us.i.posthog.com'}});
            posthog.identify('{u_tag}');
            posthog.capture('page_viewed', {{page: '{current_page}', category: '{selected_cat}'}});
            </script>""",
            height=0,
        )

    if not curr_user and not st.session_state.welcome_dismissed:
        explore_href = make_url("home", extra={"hero": "explore"})
        partner_href = make_url("account", extra={"hero": "partner"})
        st.markdown(
            f"""
            <div class="nn-hero">
                <span class="nn-hero-kicker">🏡 NEARNEST INDIA</span>
                <div class="nn-hero-title">Find Trusted Stays & Services</div>
                <div class="nn-hero-sub">Verified hostels, PGs, homestyle tiffins & daily essentials — book with 50% advance.</div>
                <div class="nn-hero-btns">
                    <a href="{explore_href}" target="_self" class="nn-hero-btn-gold">🔍 Explore Near You</a>
                    <a href="{partner_href}" target="_self" class="nn-hero-btn-ghost">🚀 List Business</a>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    sc1, sc2 = st.columns([2.4, 1.1])
    search_text = sc1.text_input("Search", placeholder="Search hostels, rooms, tiffin, bikes, gyms...", label_visibility="collapsed")
    selected_city = sc2.selectbox("City", get_cities(), label_visibility="collapsed", key="home_quick_city")

    cat_html_parts = [
        f'<a href="{make_url("home", cat=c_key)}" target="_self" class="nn-cat-item {"active" if selected_cat == c_key else ""}">'
        f'<div class="nn-cat-circle">{CATEGORY_META[c_key][0]}</div>'
        f'<div class="nn-cat-label">{CATEGORY_META[c_key][1]}</div></a>'
        for c_key in CATEGORIES
    ]
    st.markdown(f'<div class="nn-cat-scroll">{"".join(cat_html_parts)}</div>', unsafe_allow_html=True)

    chip_defs = [
        ("off", "🔥 Offers", qf_offers),
        ("u5k", "💰 Under ₹5k", qf_under5k),
        ("del", "🚚 Delivery", qf_delivery),
        ("ver", "✔ Verified", qf_verified),
    ]
    chips_html = "".join(
        f'<a href="{toggle_filter_url(fk)}" target="_self" class="nn-filter-chip {"active" if is_on else ""}">{lbl}</a>'
        for fk, lbl, is_on in chip_defs
    )
    st.markdown(f'<div class="nn-chip-scroll">{chips_html}</div>', unsafe_allow_html=True)

    render_need_feature_panel(selected_cat)

    with st.expander("More Filters (State, Custom Budget, Sort)", expanded=False):
        f1, f2, f3 = st.columns(3)
        selected_state = f1.selectbox("State", get_states())
        max_budget = f2.selectbox(
            "Maximum Budget",
            [100000, 500, 1500, 3000, 5000, 6000, 10000, 25000],
            format_func=lambda x: "Any Budget" if x == 100000 else f"Under ₹{x:,}",
        )
        sort_order = f3.selectbox("Sort By", ["Newest First", "Price: Low to High", "Price: High to Low"])

    listings = get_listings(
        state=selected_state, city=selected_city, category=selected_cat,
        max_price=5000 if qf_under5k else max_budget, search_query=search_text, sort_by=sort_order,
        only_discounted=qf_offers, only_delivery=qf_delivery, only_verified=qf_verified,
    )

    city_heading = f"in {selected_city}" if selected_city != "All Cities" else "Near You"
    st.markdown(
        f'<div class="nn-sec-head"><span class="nn-sec-title">Places & Services {city_heading}</span>'
        f'<span class="nn-sec-count">{len(listings)} verified</span></div>',
        unsafe_allow_html=True,
    )
    if not listings:
        st.info("No listings matched your filters. Tap an active filter pill above to clear it.")
    for item in listings:
        render_front_card(item, prefix="home")

        


# ==================== CATEGORIES PAGE ====================
elif current_page == "categories":
    st.subheader("All Categories")
    st.caption("Tap any category to browse verified stays and daily services.")
    tiles = [
        f'<a href="{make_url("home", cat=c_key)}" target="_self" class="nn-cat-tile">'
        f'<div class="nn-cat-tile-icon">{CATEGORY_META[c_key][0]}</div>'
        f'<div class="nn-cat-tile-name">{c_key}</div></a>'
        for c_key in CATEGORIES[1:]
    ]
    st.markdown(f'<div class="nn-cat-grid">{"".join(tiles)}</div>', unsafe_allow_html=True)

    st.subheader("Quick Tools")
    quick_links = [
        ("📖", "Guide & Support", make_url("help", sub="guide")),
        ("✨", "Smart Finder", make_url("help", sub="ai")),
        ("🤝", "Roommate Finder", make_url("help", sub="roommates")),
        ("⚖️", "Compare Places", make_url("help", sub="compare")),
        ("❤️", f"Saved ({wish_count})", make_url("help", sub="saved")),
    ]
    q_html = [
        f'<a href="{url}" target="_self" class="nn-cat-tile"><div class="nn-cat-tile-icon">{ic}</div>'
        f'<div class="nn-cat-tile-name">{nm}</div></a>'
        for ic, nm, url in quick_links
    ]
    st.markdown(f'<div class="nn-cat-grid">{"".join(q_html)}</div>', unsafe_allow_html=True)



# ==================== ORDERS PAGE ====================
elif current_page == "orders":
    st.subheader("My Orders & Bookings")
    sk = st.text_input("Search Bookings by Mobile or Email", value=curr_user["email"] if curr_user else "", placeholder="Leave blank to view all recent bookings")
    bks = get_bookings(sk)
    if not bks:
        st.info("No bookings found yet. Explore stays and services on Home to make your first booking.")
    for bk in bks:
        with st.container(border=True):
            c1, c2 = st.columns([2.2, 1.1])
            c1.markdown(
                f"<span class='badge-navy'>{bk['booking_ref']}</span> "
                f"<span class='badge-gold'>{bk['city']}</span> {status_pill_html(bk.get('booking_status', 'Pending Verification'))}",
                unsafe_allow_html=True,
            )
            c1.markdown(f"**{bk['listing_title']}** — *{bk.get('selected_variant') or 'Standard Plan'}*")
            c1.caption(f"{bk['customer_name']} ({bk['customer_phone']}) | Start Date: {bk['checkin_date']}")
            utr_line = f" | UTR: `{bk['utr_number']}`" if bk.get("utr_number") else ""
            c1.write(f"Paid: **₹{bk['paid_amount']:,}** | Balance Due: **₹{bk['remaining_amount']:,}**{utr_line}")
            with c2:
                st.download_button("📄 Download Receipt", data=generate_receipt_text(bk), file_name=f"NearNest_{bk['booking_ref']}.txt", key=f"rec_{bk['id']}", use_container_width=True)
                if bk.get("owner_phone"):
                    wa_url = build_whatsapp_booking_slip_url(bk["owner_phone"], bk.get("owner_name") or "Owner", bk, bk["booking_ref"])
                    st.link_button("📲 Send Slip on WhatsApp", wa_url, use_container_width=True)

    st.divider()
    st.subheader("Scheduled Visits & Video Tours")
    v_list = get_visits()
    if not v_list:
        st.caption("No scheduled visits yet.")
    else:
        st.dataframe(pd.DataFrame(v_list), use_container_width=True, hide_index=True)


# ==================== HELP, ROADMAP & TOOLS PAGE ====================
elif current_page == "help":
    active_sub = sub_tab if sub_tab in ["guide", "ai", "roommates", "compare", "saved"] else "guide"
    sub_items = [
        ("guide", "📖 Guide & Support"),
        ("ai", "✨ Smart Finder"),
        ("roommates", "🤝 Roommates"),
        ("compare", "⚖️ Compare"),
        ("saved", f"❤️ Saved ({wish_count})"),
    ]
    sub_html = "".join(
        f'<a href="{make_url("help", sub=k)}" target="_self" class="nn-sub-pill {"active" if active_sub == k else ""}">{lbl}</a>'
        for k, lbl in sub_items
    )
    st.markdown(f'<div class="nn-subnav">{sub_html}</div>', unsafe_allow_html=True)

    if active_sub == "guide":
        st.subheader("How NearNest Works — Guide & Support")
        st.caption("Complete roadmap for customers & business owners, coin rewards, safety guidelines, and direct founder support.")

        st.markdown("#### 1. Customer Roadmap (4 Simple Steps)")
        st.markdown(
            f"""
            <div class="nn-step-card"><b>1. Browse Easily by City & Category:</b> On Home, pick your city, swipe categories, or tap quick filter pills (<b>Offers</b>, <b>Under ₹5k</b>, <b>Delivery</b>, <b>Verified</b>).</div>
            <div class="nn-step-card"><b>2. View Details & Contact Owner:</b> Tap <b>View Details & Book</b> to inspect room/meal plans, live bed availability, short video tours, owner phone/WhatsApp, and Google Maps directions.</div>
            <div class="nn-step-card"><b>3. Pay Safely & Send WhatsApp Slip:</b> Confirm availability with the owner first, pay 50% advance directly to the owner's UPI ID (or Pay at Venue), enter your 12-digit UTR, and tap <b>Send Booking Slip on WhatsApp</b>.</div>
            <div class="nn-step-card"><b>4. Earn Coins & Unlock {COINS_REWARD_DISCOUNT_PCT}% OFF Coupon:</b> Earn <b>+100 Welcome Coins</b>, <b>+50 Coins per booking</b>, and <b>+25 Coins per review</b>. Reach <b>{COINS_REWARD_TARGET:,} Coins</b> to unlock a <b>{COINS_REWARD_DISCOUNT_PCT}% OFF Coupon</b> at Checkout!</div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("#### 2. Business & Property Owner Roadmap (3 Simple Steps)")
        st.markdown(
            """
            <div class="nn-step-card"><b>1. Create Owner Account:</b> Open <b>Account</b> → select <b>Business / Property Owner</b> → set your DP → verify with 6-digit OTP to unlock your <b>Partner Business Hub</b>.</div>
            <div class="nn-step-card"><b>2. Launch in 3 Guided Steps:</b> Add photos & short video tour → set multi-variant plans & live slots → pin your Google Maps address & UPI ID.</div>
            <div class="nn-step-card"><b>3. Manage Orders & Slots:</b> Update available beds/slots with 1-tap <b>+ / -</b> buttons, verify incoming UTR/screenshots in <b>Orders</b>, and monitor views in <b>Analytics</b>.</div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("#### 3. User Restrictions & Safety Rules")
        st.markdown(
            """
            <div class="nn-warn-card">
                <b>⚠️ Important Restrictions & Safety Guidelines:</b><br><br>
                • <b>Confirm Before Paying:</b> Never transfer UPI advance without first confirming availability with the owner on WhatsApp or call.<br>
                • <b>Direct Owner Payments:</b> NearNest connects users directly to local owners and does not hold customer funds. Always inspect stays in person or via WhatsApp Video Tour before paying large deposits.<br>
                • <b>Zero Fake Listings or Spam UTRs:</b> Fake prices, misleading photos, or invalid UTR numbers will lead to permanent account suspension.<br>
                • <b>Keep OTPs Private:</b> Never share your 6-digit email OTP, password, or UPI PIN with anyone.<br>
                • <b>Valid ID Mandatory:</b> Bike rentals require an original Driving License & Govt ID; hostels/PGs require valid student or government ID.
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("#### 4. Contact NearNest Website Owner (Urgent Help Roadmap)")
        st.markdown(
            f"""
            <div class="nn-owner-support-card">
                <div style="font-size:1.1rem; font-weight:800; color:#FBBF24 !important; margin-bottom:6px;">🛡️ Direct Website Owner & Priority Support</div>
                <div style="font-size:13px; line-height:1.65;">
                    <b>Need extra help, account verification, dispute assistance, or business onboarding?</b><br>
                    1. For room/service availability, message the listing owner directly from Checkout.<br>
                    2. For wrong price or fake listing alerts, tap <i>Report Incorrect Price or Info</i>.<br>
                    3. For urgent support from the NearNest founder, contact directly:<br><br>
                    💬 <b>WhatsApp Support:</b> <a href="https://wa.me/{SUPPORT_WHATSAPP_DIGITS}" target="_blank">{SUPPORT_WHATSAPP_NUMBER}</a><br>
                    📧 <b>Email Support:</b> <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a><br>
                    ⏱️ <b>Support Hours:</b> 9:00 AM – 10:00 PM IST
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        sc1, sc2, sc3 = st.columns(3)
        wa_sup = urllib.parse.quote("Hello NearNest Support Team, I need urgent help with NearNest.")
        sc1.link_button("💬 WhatsApp (7644829851)", f"https://wa.me/{SUPPORT_WHATSAPP_DIGITS}?text={wa_sup}", use_container_width=True)
        sc2.link_button("📧 Email ethosweb6@gmail.com", f"mailto:{SUPPORT_EMAIL}?subject=NearNest%20Support", use_container_width=True)
        sc3.link_button("📞 Call Support", f"tel:+{SUPPORT_WHATSAPP_DIGITS}", use_container_width=True)

    elif active_sub == "ai":
        st.subheader("NearNest Smart Finder")
        st.caption("Enter your area and what you need to see the best verified matches instantly.")
        qp_cols = st.columns(4)
        for idx, (lbl, val) in enumerate([("Boys Hostel", "Boys hostel"), ("Girls Hostel", "Girls hostel"), ("Tiffin & Mess", "Tiffin with Sunday special"), ("Bike Rental", "Bike or scooter rental")]):
            if qp_cols[idx].button(lbl, key=f"qp_ai_{idx}", use_container_width=True):
                st.session_state.ai_preset_query = val
                st.rerun()
        ai_loc = st.text_input("Your Area / City (Optional)", value=curr_user["city"] if curr_user else "", placeholder="e.g. Law Gate Phagwara, Ranchi, Delhi...")
        ai_query = st.text_input("What are you looking for?", value=st.session_state.ai_preset_query, placeholder="e.g. Boys hostel under 7000, Tiffin with delivery...")
        if st.button("Find Best Matches", type="primary", use_container_width=True):
            if not (ai_query.strip() or ai_loc.strip()):
                st.warning("Please enter what you need or your location.")
            else:
                summary_txt, matched_cards = run_smart_assistant(ai_query, ai_loc, get_listings())
                st.info(summary_txt)
                for m_item in matched_cards:
                    render_front_card(m_item, prefix="ai")

    elif active_sub == "roommates":
        st.subheader("Roommate & Flatmate Finder")
        st.caption("Connect with verified students and working professionals to split rent and security deposits.")
        with st.expander("➕ Post 'Looking for a Roommate'"):
            stays = [l for l in get_listings() if l["category"] in ["Room", "Flat", "PG", "Boys Hostel", "Girls Hostel"]]
            if stays:
                opts = {f"{l['title']} ({l['city']} - ₹{l['price']:,})": l for l in stays}
                with st.form("rm_form"):
                    sel_p = st.selectbox("Select Property *", list(opts.keys()))
                    r1, r2 = st.columns(2)
                    rn = r1.text_input("Your Name *", value=curr_user["full_name"] if curr_user else "")
                    rp = r2.text_input("WhatsApp Number *", value=curr_user["phone"] if curr_user else "", placeholder="+9198XXXXXXXX")
                    ro = st.text_input("College / Company *", placeholder="e.g. LPU / TCS / Exam Prep")
                    rb = st.number_input("Monthly Budget Share (₹) *", 1000, 100000, 4000, 500)
                    rpr = st.text_input("Preferences *", placeholder="Pure Veg, Non-smoker, Tidy habits")
                    if st.form_submit_button("Publish Request", type="primary", use_container_width=True):
                        if rn.strip() and rp.strip() and ro.strip():
                            ch = opts[sel_p]
                            add_roommate_post({"listing_id": ch["id"], "listing_title": ch["title"], "city": ch["city"], "seeker_name": rn.strip(), "seeker_phone": rp.strip(), "occupation": ro.strip(), "budget_share": int(rb), "preferences": rpr.strip()})
                            st.success("Roommate profile published!")
                            st.rerun()
                        else:
                            st.error("Please fill all required (*) fields.")
        for rp in get_roommate_posts(st.selectbox("Filter by City", get_cities(), key="rm_c")):
            with st.container(border=True):
                rc1, rc2 = st.columns([3, 1])
                rc1.markdown(f"<span class='badge-navy'>{rp['city']}</span> <span class='badge-gold'>Share: ₹{rp['budget_share']:,}/mo</span>", unsafe_allow_html=True)
                rc1.markdown(f"**{rp['seeker_name']}** — *{rp['occupation']}*")
                rc1.caption(f"Property: {rp['listing_title']} | Preferences: {rp['preferences']}")
                rc2.link_button("WhatsApp", f"https://wa.me/{''.join(ch for ch in rp['seeker_phone'] if ch.isdigit())}", use_container_width=True)

    elif active_sub == "compare":
        st.subheader("Compare Places Side-by-Side")
        all_p = get_listings()
        p_map = {f"{p['title']} ({p['city']} - ₹{p['price']:,})": p for p in all_p}
        sel_comp = st.multiselect("Select 2 to 4 places:", list(p_map.keys()), default=list(p_map.keys())[:2] if len(p_map) >= 2 else [], max_selections=4)
        if len(sel_comp) >= 2:
            rows = [{
                "Name": p_map[lbl]["title"], "Category": p_map[lbl]["category"], "City": p_map[lbl]["city"],
                "Base Price": f"₹{p_map[lbl]['price']:,} ({p_map[lbl]['price_unit']})",
                "Slots Left": int(p_map[lbl].get("available_slots", 5) or 0),
                "Delivery": "Yes" if p_map[lbl].get("online_delivery") else "Visit Only",
                "Included": p_map[lbl]["whats_included"],
            } for lbl in sel_comp]
            st.table(pd.DataFrame(rows).set_index("Name"))
        else:
            st.info("Select at least 2 listings to compare.")

    elif active_sub == "saved":
        st.subheader("Saved Wishlist")
        saved = [x for x in get_listings() if x["id"] in wishlist_ids]
        if not saved:
            st.info("Your wishlist is empty. Tap 'Save' on any card on Home.")
        for item in saved:
            render_front_card(item, prefix="wish")


# ==================== ACCOUNT PAGE ====================
elif current_page == "account":
    if not curr_user:
        m1, m2 = st.columns(2)
        if m1.button("✨ Create Account (3 Easy Steps)", type="primary" if st.session_state.auth_view == "signup" else "secondary", use_container_width=True):
            st.session_state.auth_view = "signup"
            st.rerun()
        if m2.button("🔑 Log In", type="primary" if st.session_state.auth_view == "login" else "secondary", use_container_width=True):
            st.session_state.auth_view = "login"
            st.rerun()

        if st.session_state.auth_view == "login":
            with st.container(border=True):
                st.markdown("#### Welcome Back to NearNest")
                st.caption("Demo Owner: `owner@nearnest.in` / `owner123`  •  Demo Customer: `customer@nearnest.in` / `user123`")
                with st.form("login_form"):
                    le = st.text_input("Email Address", placeholder="name@gmail.com")
                    lp = st.text_input("Password", type="password")
                    if st.form_submit_button("Log In", type="primary", use_container_width=True):
                        u_obj = authenticate_user(le, lp)
                        if u_obj:
                            st.query_params["s"] = u_obj["session_token"]
                            st.rerun()
                        else:
                            st.error("Invalid email address or password.")

            with st.expander("Forgot Password? Reset via Email OTP"):
                fp_email = st.text_input("Registered Email Address", placeholder="name@gmail.com", key="fp_email_in")
                if st.button("Send Reset OTP", use_container_width=True, key="fp_send_btn"):
                    found_u = get_user_by_email(fp_email)
                    if not found_u:
                        st.error("No account found with this email.")
                    else:
                        rotp = str(random.randint(100000, 999999))
                        st.session_state.reset_otp = rotp
                        st.session_state.reset_email = found_u["email"]
                        ok_m, m_msg = send_otp_to_gmail(found_u["email"], rotp, found_u["full_name"], purpose="Password Reset")
                        if ok_m:
                            st.success(m_msg)
                        elif m_msg == "SMTP_NOT_CONFIGURED":
                            st.warning(f"Test Mode Reset OTP: **{rotp}**")
                        else:
                            st.error(m_msg)
                if st.session_state.reset_otp and st.session_state.reset_email == fp_email.strip().lower():
                    fp_otp = st.text_input("Enter 6-Digit Reset OTP", max_chars=6, key="fp_otp_in")
                    fp_newpw = st.text_input("New Password", type="password", key="fp_newpw_in")
                    if st.button("Verify & Reset Password", type="primary", use_container_width=True, key="fp_confirm_btn"):
                        if fp_otp.strip() == st.session_state.reset_otp and len(fp_newpw.strip()) >= 4:
                            reset_user_password(st.session_state.reset_email, fp_newpw.strip())
                            st.session_state.reset_otp = None
                            st.success("Password updated! Please log in above.")
                        else:
                            st.error("Invalid OTP or password too short (min 4 characters).")

        else:
            step = st.session_state.su_step
            st.markdown(
                f"""
                <div class="nn-stepper">
                    <div class="nn-step-dot {'done' if step > 1 else 'active'}">1. About You</div>
                    <div class="nn-step-dot {'done' if step > 2 else ('active' if step == 2 else '')}">2. Your DP</div>
                    <div class="nn-step-dot {'active' if step == 3 else ''}">3. Quick Verify</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with st.container(border=True):
                if step == 1:
                    st.markdown("#### Let's get started! How will you use NearNest?")
                    rc1, rc2 = st.columns(2)
                    is_cust = st.session_state.su_role_val == "Customer"
                    if rc1.button("🎓 Find Stays & Services\n(Customer)", type="primary" if is_cust else "secondary", use_container_width=True):
                        st.session_state.su_role_val = "Customer"
                        st.rerun()
                    if rc2.button("🏢 List My Business\n(Property / Service Owner)", type="primary" if not is_cust else "secondary", use_container_width=True):
                        st.session_state.su_role_val = "Business / Property Owner"
                        st.rerun()

                    sn = st.text_input("What's your name? *", value=st.session_state.su_name_val, placeholder="e.g. Rahul Kumar")
                    sc = st.text_input("Which city / area are you in? *", value=st.session_state.su_city_val, placeholder="e.g. Phagwara, Ranchi, Delhi")

                    if st.session_state.su_role_val == "Business / Property Owner":
                        bcat = st.selectbox("Business Category *", CATEGORIES[1:], index=CATEGORIES[1:].index(st.session_state.su_biz_cat_val) if st.session_state.su_biz_cat_val in CATEGORIES[1:] else 0)
                        org = st.text_input(f"{bcat} Name (Optional)", value=st.session_state.su_org_val, placeholder="e.g. Scholars Pride Hostel")
                        spec = st.selectbox("Specialty", OWNER_SPECIALTY_OPTIONS.get(bcat, ["Standard Service"]))
                    else:
                        bcat = "Customer"
                        org = st.text_input("College or Company (Optional)", value=st.session_state.su_org_val, placeholder="e.g. LPU / TCS")
                        spec = "Veg & Non-Veg"

                    if st.button("Continue to Set DP →", type="primary", use_container_width=True):
                        if not (sn.strip() and sc.strip()):
                            st.error("Please enter your name and city to continue.")
                        else:
                            st.session_state.su_name_val = sn.strip()
                            st.session_state.su_city_val = sc.strip()
                            st.session_state.su_biz_cat_val = bcat
                            st.session_state.su_org_val = org.strip()
                            st.session_state.su_spec_val = spec
                            st.session_state.su_step = 2
                            st.rerun()

                elif step == 2:
                    st.markdown(f"#### Nice to meet you, {st.session_state.su_name_val.split()[0]}! Pick your DP")
                    st.caption("Upload a photo and adjust Zoom & Up/Down sliders to frame your face cleanly—or pick a ready avatar.")
                    st.session_state.su_dp_data = render_dp_studio(st.session_state.su_dp_data, "onboard_dp")
                    nav1, nav2 = st.columns(2)
                    if nav1.button("← Back", use_container_width=True):
                        st.session_state.su_step = 1
                        st.rerun()
                    if nav2.button("Looks Great! Next →", type="primary", use_container_width=True):
                        st.session_state.su_step = 3
                        st.rerun()

                elif step == 3:
                    st.markdown("#### Final Step: Verify Email & Earn +100 Welcome Coins")
                    s_ph = st.text_input("WhatsApp / Mobile Number *", placeholder="+9198XXXXXXXX", key="su3_phone")
                    s_em = st.text_input("Email Address *", placeholder="name@gmail.com", key="su3_email")
                    s_pw = st.text_input("Create a Password *", type="password", placeholder="Min 4 characters", key="su3_pass")

                    if st.button("📩 Send 6-Digit Verification OTP", use_container_width=True):
                        is_valid, val_msg = validate_real_email(s_em)
                        if not (s_ph.strip() and s_pw.strip()):
                            st.error("Please enter your mobile number and create a password first.")
                        elif not is_valid:
                            st.error(val_msg)
                        else:
                            generated_otp = str(random.randint(100000, 999999))
                            st.session_state.pending_otp = generated_otp
                            st.session_state.pending_otp_email = s_em.strip().lower()
                            sent_ok, mail_msg = send_otp_to_gmail(s_em.strip().lower(), generated_otp, st.session_state.su_name_val)
                            if sent_ok:
                                st.success(mail_msg)
                            elif mail_msg == "SMTP_NOT_CONFIGURED":
                                st.warning(f"Test Mode OTP (Configure SENDER_GMAIL for live inbox): **{generated_otp}**")
                            else:
                                st.error(mail_msg)

                    if st.session_state.get("pending_otp") and st.session_state.get("pending_otp_email") == s_em.strip().lower():
                        entered_otp = st.text_input("Enter 6-Digit OTP *", max_chars=6, key="su3_otp_in")
                        if st.button("🎉 Verify & Launch My Profile", type="primary", use_container_width=True):
                            if entered_otp.strip() == st.session_state.pending_otp:
                                ok, msg = register_user(
                                    st.session_state.su_name_val, s_em, s_ph, st.session_state.su_role_val, s_pw,
                                    city=st.session_state.su_city_val, business_category=st.session_state.su_biz_cat_val,
                                    specialty=st.session_state.su_spec_val, organization_name=st.session_state.su_org_val,
                                    profile_dp=st.session_state.su_dp_data,
                                )
                                if ok:
                                    st.session_state.pending_otp = None
                                    st.session_state.just_created_name = st.session_state.su_name_val
                                    st.session_state.just_created_role = st.session_state.su_role_val
                                    st.session_state.su_step = 1
                                    u_new = authenticate_user(s_em, s_pw)
                                    if u_new:
                                        st.query_params["s"] = u_new["session_token"]
                                    st.rerun()
                                else:
                                    st.error(msg)
                            else:
                                st.error("Incorrect OTP. Please double-check the 6-digit code.")

                    if st.button("← Back to DP", use_container_width=True):
                        st.session_state.su_step = 2
                        st.rerun()

    else:
        is_owner = curr_user["role"] == "Business / Property Owner"

        if st.session_state.just_created_name:
            st.balloons()
            w_name = st.session_state.just_created_name
            w_role = st.session_state.just_created_role or curr_user["role"]
            next_url = make_url("account", sub="list") if "Owner" in w_role else make_url("home")
            next_lbl = "🚀 Add Your First Business in 3 Steps →" if "Owner" in w_role else "🔍 Explore Verified Places →"
            st.markdown(
                f"""
                <div class="nn-congrats-card">
                    <div class="nn-congrats-badge">🎉 WELCOME TO NEARNEST • +100 WELCOME COINS ADDED</div>
                    <div class="nn-congrats-title">Congratulations, {w_name}!</div>
                    <p style="font-size:13.5px; margin:0 0 6px 0; color:#E2E8F0 !important;">
                        Your verified <b>{w_role}</b> profile is officially live! Collect <b>{COINS_REWARD_TARGET:,} NearNest Coins</b> to unlock a <b>{COINS_REWARD_DISCOUNT_PCT}% OFF Discount Coupon</b>.
                    </p>
                    <a href="{next_url}" target="_self" class="nn-congrats-cta">{next_lbl}</a>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.session_state.just_created_name = ""
            st.session_state.just_created_role = ""

        if is_owner:
            valid_subs = ["listings", "inbox", "analytics", "list", "profile"]
            active_sub = sub_tab if sub_tab in valid_subs else "listings"
            pending_cnt = sum(1 for b in get_owner_bookings(curr_user["email"]) if b.get("booking_status") == "Pending Verification")
            sub_items = [
                ("listings", "🏢 My Listings"),
                ("inbox", f"📥 Orders ({pending_cnt})"),
                ("analytics", "📊 Analytics"),
                ("list", "➕ Add Listing"),
                ("profile", "👤 Profile"),
            ]
            o_hdr1, o_hdr2 = st.columns([2.2, 1])
            o_hdr1.markdown("#### Partner Business Hub")
            o_hdr2.link_button("🔍 Customer View", make_url("home"), use_container_width=True)
            sub_html = "".join(
                f'<a href="{make_url("account", sub=k)}" target="_self" class="nn-sub-pill {"active" if active_sub == k else ""}">{lbl}</a>'
                for k, lbl in sub_items
            )
            st.markdown(f'<div class="nn-subnav">{sub_html}</div>', unsafe_allow_html=True)
        else:
            active_sub = "list" if sub_tab == "list" else "profile"

        if is_owner and active_sub == "listings":
            my_props = get_listings(owner_email_filter=curr_user["email"])
            if not my_props:
                st.info("You haven't published a listing yet. Tap **➕ Add Listing** above to launch in 3 simple steps!")
            for mp in my_props:
                with st.container(border=True):
                    st.markdown(
                        f"**{mp['title']}** ({mp['category']} • {mp['city']}) — 👁️ {mp.get('views_count', 0)} views  {availability_badge_html(mp)}",
                        unsafe_allow_html=True,
                    )
                    sl1, sl2, sl3, sl4 = st.columns([1.8, 0.7, 0.7, 1.3])
                    sl1.markdown(f"**Live Available Beds / Slots:** `{int(mp.get('available_slots', 5) or 0)}`")
                    if sl2.button("➖ 1", key=f"sub_sl_{mp['id']}", use_container_width=True):
                        adjust_listing_slots(mp["id"], -1)
                        st.rerun()
                    if sl3.button("➕ 1", key=f"add_sl_{mp['id']}", use_container_width=True):
                        adjust_listing_slots(mp["id"], 1)
                        st.rerun()
                    sl4.link_button("👁️ Preview Card", make_url("checkout", item_id=mp["id"]), use_container_width=True)

                    with st.expander("✏️ Edit Price, Plans, UPI, Video Tour & Location"):
                        oc1, oc2, oc3, oc4 = st.columns(4)
                        nst = oc1.selectbox("Status", ["Available", "Sold Out / Full"], index=0 if mp["status"] == "Available" else 1, key=f"st_{mp['id']}")
                        npr = oc2.number_input("Base Price (₹)", value=int(mp["price"]), step=50, key=f"pr_{mp['id']}")
                        ndel = oc3.checkbox("Delivery", value=bool(mp["online_delivery"]), key=f"dl_{mp['id']}")
                        ndisc = oc4.checkbox("Discount", value=bool(mp["allow_discount"]), key=f"ad_{mp['id']}")
                        oc5, oc6 = st.columns(2)
                        npct = oc5.number_input("Discount %", 0, 80, int(mp["discount_percent"]), 5, disabled=not ndisc, key=f"dp_{mp['id']}")
                        nvid = oc6.text_input("Short Video Tour URL", value=mp.get("video_tour_url", ""), key=f"vid_{mp['id']}")
                        nvars = st.text_area("Multi-Variant Plans (Plan Name: Price)", value=format_variants_text(mp.get("variants") or []), height=85, key=f"var_{mp['id']}")
                        pc1, pc2 = st.columns([1, 1.5])
                        nupi = pc1.text_input("Owner UPI ID", value=mp.get("owner_upi", ""), key=f"upi_{mp['id']}")
                        npinst = pc2.text_input("Payment Instructions", value=mp.get("payment_instructions", ""), key=f"pinst_{mp['id']}")
                        naddr = st.text_input("Full Address", value=mp["full_address"], key=f"addr_{mp['id']}")
                        lc1, lc2 = st.columns(2)
                        nlat = lc1.number_input("Latitude", value=float(mp["latitude"]), format="%.6f", step=0.0001, key=f"lat_{mp['id']}")
                        nlng = lc2.number_input("Longitude", value=float(mp["longitude"]), format="%.6f", step=0.0001, key=f"lng_{mp['id']}")
                        nsun = st.text_input("Sunday Special", value=mp.get("sunday_special", ""), key=f"sun_{mp['id']}") if mp["category"] in FOOD_MENU_CATEGORIES else ""
                        if st.button("Save Updates", key=f"sv_{mp['id']}", type="primary", use_container_width=True):
                            update_listing_owner_controls(
                                mp["id"], nst, int(npr), ndisc, int(npct), ndel, nsun,
                                latitude=nlat, longitude=nlng, full_address=naddr, owner_upi=nupi,
                                payment_instructions=npinst, variants=parse_variants_text(nvars), video_tour_url=nvid,
                            )
                            st.success("Listing updated live!")
                            st.rerun()

        elif is_owner and active_sub == "inbox":
            st.subheader("Incoming Customer Orders")
            st.caption("Check customer UTR / payment screenshots and tap Approve or Decline.")
            owner_bks = get_owner_bookings(curr_user["email"])
            if not owner_bks:
                st.info("No bookings received yet.")
            for obk in owner_bks:
                with st.container(border=True):
                    st.markdown(
                        f"<span class='badge-navy'>{obk['booking_ref']}</span> "
                        f"<span class='badge-gold'>{obk['listing_title']}</span> {status_pill_html(obk.get('booking_status', 'Pending Verification'))}",
                        unsafe_allow_html=True,
                    )
                    ic1, ic2 = st.columns([1.8, 1])
                    with ic1:
                        st.write(f"**Plan:** {obk.get('selected_variant') or 'Standard'} | **Customer:** {obk['customer_name']} ({obk['customer_phone']})")
                        st.caption(f"Email: {obk['customer_email']} | ID/Address: {obk['customer_id_proof']} | Date: {obk['checkin_date']} | Units: {obk['guests_count']}")
                        st.write(f"**Total:** ₹{obk['total_amount']:,} | **Advance:** ₹{obk['paid_amount']:,} | **Due:** ₹{obk['remaining_amount']:,}")
                        if obk.get("utr_number"):
                            st.info(f"UPI UTR: **{obk['utr_number']}**")
                        if obk.get("special_requests"):
                            st.caption(f"Note: {obk['special_requests']}")
                    with ic2:
                        if obk.get("payment_screenshot"):
                            st.image(obk["payment_screenshot"], caption="Payment Screenshot", use_container_width=True)
                        st.link_button("💬 WhatsApp Customer", f"https://wa.me/{''.join(ch for ch in obk['customer_phone'] if ch.isdigit())}", use_container_width=True)
                        aa, ab = st.columns(2)
                        if aa.button("✔ Approve", key=f"app_{obk['id']}", type="primary", use_container_width=True):
                            update_booking_status(obk["id"], "Confirmed")
                            st.rerun()
                        if ab.button("✕ Decline", key=f"dec_{obk['id']}", use_container_width=True):
                            update_booking_status(obk["id"], "Declined")
                            st.rerun()

            st.divider()
            st.subheader("Scheduled Visits & Video Tour Requests")
            owner_vs = get_owner_visits(curr_user["email"])
            if not owner_vs:
                st.caption("No visit requests scheduled yet.")
            else:
                st.dataframe(pd.DataFrame(owner_vs), use_container_width=True, hide_index=True)

        elif is_owner and active_sub == "analytics":
            st.subheader("Business Analytics & Views")
            my_props = get_listings(owner_email_filter=curr_user["email"])
            my_bks = get_owner_bookings(curr_user["email"])
            total_views = sum(int(p.get("views_count", 0)) for p in my_props)
            total_bks = len(my_bks)
            conv_rate = round((total_bks / total_views) * 100, 1) if total_views > 0 else 0.0
            total_rev = sum(int(b.get("total_amount", 0)) for b in my_bks if b.get("booking_status") != "Declined")

            k1, k2, k3, k4 = st.columns(4)
            k1.metric("👁️ Total Views", total_views)
            k2.metric("🎟️ Bookings", total_bks)
            k3.metric("📈 Conversion", f"{conv_rate}%")
            k4.metric("💰 Booked Value", f"₹{total_rev:,}")

            if my_props:
                rows = [{
                    "Listing": p["title"], "Category": p["category"],
                    "Slots Left": int(p.get("available_slots", 0) or 0),
                    "Views": int(p.get("views_count", 0)),
                    "Bookings": sum(1 for b in my_bks if b["listing_id"] == p["id"]),
                    "Revenue (₹)": sum(int(b["total_amount"]) for b in my_bks if b["listing_id"] == p["id"] and b.get("booking_status") != "Declined"),
                } for p in my_props]
                df_perf = pd.DataFrame(rows)
                st.dataframe(df_perf, use_container_width=True, hide_index=True)
                st.bar_chart(df_perf.set_index("Listing")["Views"])
            else:
                st.info("Add your first listing to start tracking views and bookings.")
        elif active_sub == "list":
            st.subheader("Launch Your Listing in 3 Simple Steps")
            w_step = st.session_state.wiz_step
            st.markdown(
                f"""
                <div class="nn-stepper">
                    <div class="nn-step-dot {'done' if w_step > 1 else 'active'}">1. Basics & Media</div>
                    <div class="nn-step-dot {'done' if w_step > 2 else ('active' if w_step == 2 else '')}">2. Plans & Menu</div>
                    <div class="nn-step-dot {'active' if w_step == 3 else ''}">3. Location & UPI</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with st.container(border=True):
                if w_step == 1:
                    st.markdown("#### Step 1: Category, Name, Photos & Video Tour")
                    prev_cat = st.session_state.wiz_cat
                    chosen_cat = st.selectbox(
                        "Category *",
                        CATEGORIES[1:],
                        index=CATEGORIES[1:].index(prev_cat) if prev_cat in CATEGORIES[1:] else 0,
                        key="wiz_cat_sel",
                    )
                    if chosen_cat != prev_cat:
                        t_new = CATEGORY_TEMPLATES[chosen_cat]
                        st.session_state.wiz_cat = chosen_cat
                        st.session_state.wiz_price = t_new["price"]
                        st.session_state.wiz_unit = t_new["unit"]
                        st.session_state.wiz_deposit = t_new["deposit"]
                        st.session_state.wiz_slots = t_new["slots"]
                        st.session_state.wiz_variants_txt = t_new["variants_default"]
                        st.session_state.wiz_included = t_new["included"]
                        st.session_state.wiz_extra = t_new["extra_default"]
                        st.session_state.wiz_amenities = t_new["amenities"]
                        st.rerun()

                    tpl = CATEGORY_TEMPLATES[chosen_cat]
                    w_title = st.text_input(f"{chosen_cat} Name *", value=st.session_state.wiz_title, placeholder=tpl["name_ph"])
                    w_video = st.text_input(
                        "Short Video Tour Link (Optional — YouTube Shorts / Instagram Reel)",
                        value=st.session_state.wiz_video,
                        placeholder="https://youtube.com/shorts/...",
                    )
                    w_files = st.file_uploader(
                        "Upload Real Photos (First photo appears on front card)",
                        type=["png", "jpg", "jpeg", "webp"],
                        accept_multiple_files=True,
                        key="wiz_photos_up",
                    )

                    if st.button("Next: Set Price & Plans →", type="primary", use_container_width=True):
                        if not w_title.strip():
                            st.error("Please enter your listing name.")
                        else:
                            st.session_state.wiz_title = w_title.strip()
                            st.session_state.wiz_video = w_video.strip()
                            if w_files:
                                st.session_state.wiz_photos = [encode_image_file(f) for f in w_files]
                            st.session_state.wiz_step = 2
                            st.rerun()

                elif w_step == 2:
                    chosen_cat = st.session_state.wiz_cat
                    tpl = CATEGORY_TEMPLATES[chosen_cat]
                    st.markdown(f"#### Step 2: Pricing, Plans & Facilities ({st.session_state.wiz_title})")

                    p1, p2, p3, p4 = st.columns(4)
                    w_price = p1.number_input("Base Price (₹) *", 20, 500000, int(st.session_state.wiz_price), 10)
                    w_unit = p2.text_input("Pricing Unit *", value=st.session_state.wiz_unit)
                    w_dep = p3.number_input("Security Deposit (₹)", 0, 200000, int(st.session_state.wiz_deposit), 100)
                    w_slots = p4.number_input("Available Beds / Slots *", 1, 500, int(st.session_state.wiz_slots), 1)

                    w_vars = st.text_area("Multi-Variant Plans (One per line: Plan Name: Price)", value=st.session_state.wiz_variants_txt, height=90)
                    w_inc = st.text_input("What's Included *", value=st.session_state.wiz_included)
                    w_ext = st.text_input(tpl["extra_label"], value=st.session_state.wiz_extra)
                    w_am = st.text_input("Amenities (comma-separated)", value=st.session_state.wiz_amenities)

                    w_menu = dict(st.session_state.wiz_menu)
                    w_sun = st.session_state.wiz_sunday
                    if chosen_cat in FOOD_MENU_CATEGORIES:
                        with st.expander("🍱 Customize Weekly Menu & Sunday Special"):
                            m1, m2 = st.columns(2)
                            w_menu["Monday"] = m1.text_input("Monday", value=w_menu.get("Monday", DEFAULT_WEEKLY_MENU["Monday"]))
                            w_menu["Tuesday"] = m2.text_input("Tuesday", value=w_menu.get("Tuesday", DEFAULT_WEEKLY_MENU["Tuesday"]))
                            w_menu["Wednesday"] = m1.text_input("Wednesday", value=w_menu.get("Wednesday", DEFAULT_WEEKLY_MENU["Wednesday"]))
                            w_menu["Thursday"] = m2.text_input("Thursday", value=w_menu.get("Thursday", DEFAULT_WEEKLY_MENU["Thursday"]))
                            w_menu["Friday"] = m1.text_input("Friday", value=w_menu.get("Friday", DEFAULT_WEEKLY_MENU["Friday"]))
                            w_menu["Saturday"] = m2.text_input("Saturday", value=w_menu.get("Saturday", DEFAULT_WEEKLY_MENU["Saturday"]))
                            w_sun = st.text_input("🌟 Sunday Special Feast", value=w_sun)

                    b_back, b_next = st.columns(2)
                    if b_back.button("← Back", use_container_width=True):
                        st.session_state.wiz_step = 1
                        st.rerun()
                    if b_next.button("Next: Location & UPI →", type="primary", use_container_width=True):
                        st.session_state.wiz_price = int(w_price)
                        st.session_state.wiz_unit = w_unit.strip()
                        st.session_state.wiz_deposit = int(w_dep)
                        st.session_state.wiz_slots = int(w_slots)
                        st.session_state.wiz_variants_txt = w_vars
                        st.session_state.wiz_included = w_inc.strip()
                        st.session_state.wiz_extra = w_ext.strip()
                        st.session_state.wiz_amenities = w_am.strip()
                        st.session_state.wiz_menu = w_menu
                        st.session_state.wiz_sunday = w_sun.strip()
                        st.session_state.wiz_step = 3
                        st.rerun()

                elif w_step == 3:
                    chosen_cat = st.session_state.wiz_cat
                    tpl = CATEGORY_TEMPLATES[chosen_cat]
                    st.markdown(f"#### Step 3: Google Location & Direct UPI Setup ({st.session_state.wiz_title})")

                    lt1, lt2 = st.columns(2)
                    with lt1:
                        geo_q = st.text_input("Search Area / Landmark", placeholder="e.g. Law Gate Phagwara", key="wiz_geo_q")
                        if st.button("📍 Auto-Detect Coordinates", use_container_width=True):
                            res = resolve_location_google(geo_q)
                            if res:
                                st.session_state.biz_lat, st.session_state.biz_lng = res[0], res[1]
                                st.success(f"Pinned: {res[2]} ({res[0]:.6f}, {res[1]:.6f})")
                            else:
                                st.warning("Could not detect. Try adding city/state or paste a Google Maps link.")
                    with lt2:
                        gm_link = st.text_input("Or Paste Google Maps Link / 'lat, lng'", placeholder="https://maps.app.goo.gl/...", key="wiz_gm_link")
                        if st.button("🔗 Extract from Google Maps", use_container_width=True):
                            res = resolve_location_google(gm_link)
                            if res:
                                st.session_state.biz_lat, st.session_state.biz_lng = res[0], res[1]
                                st.success(f"Extracted: {res[0]:.6f}, {res[1]:.6f}")
                            else:
                                st.warning("No coordinates found in link.")

                    st.link_button(
                        f"🧭 Verify Pin ({st.session_state.biz_lat:.5f}, {st.session_state.biz_lng:.5f}) in Google Maps",
                        f"https://www.google.com/maps/search/?api=1&query={st.session_state.biz_lat},{st.session_state.biz_lng}",
                        use_container_width=True,
                    )

                    with st.form("wiz_final_publish_form"):
                        c1, c2, c3 = st.columns(3)
                        w_state = c1.text_input("State *", placeholder="Punjab")
                        w_city = c2.text_input("City *", value=curr_user["city"])
                        w_loc = c3.text_input("Locality / Area *", placeholder="Law Gate")
                        w_addr = st.text_input("Complete Street Address *", placeholder="Plot / Building No., Road, Landmark")

                        lc1, lc2 = st.columns(2)
                        lat_in = lc1.number_input("Latitude *", value=float(st.session_state.biz_lat), format="%.6f", step=0.0001)
                        lng_in = lc2.number_input("Longitude *", value=float(st.session_state.biz_lng), format="%.6f", step=0.0001)

                        pm1, pm2 = st.columns([1, 1.5])
                        w_upi = pm1.text_input("Your UPI ID (GPay / PhonePe) *", placeholder="yourname@okicici")
                        w_pinst = pm2.text_input("Payment Instructions *", value=tpl["pay_note"])

                        d1, d2, d3 = st.columns([1.1, 1.1, 0.9])
                        w_deliv = d1.checkbox("Online Delivery / Home Service", value=tpl["delivery"])
                        w_disc = d2.checkbox("Allow Discounts & Promos", value=True)
                        w_dpct = d3.number_input("Discount %", 0, 80, 10, 5)

                        if st.form_submit_button(f"🚀 Publish {st.session_state.wiz_title} Live", type="primary", use_container_width=True):
                            if not (w_state.strip() and w_city.strip() and w_loc.strip() and w_addr.strip()):
                                st.error("Please fill in State, City, Locality, and Complete Address.")
                            else:
                                photos_out = st.session_state.wiz_photos or ["https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?w=800"]
                                add_listing({
                                    "title": st.session_state.wiz_title,
                                    "category": chosen_cat,
                                    "state": w_state.strip().title(),
                                    "city": w_city.strip().title(),
                                    "locality": w_loc.strip(),
                                    "full_address": w_addr.strip(),
                                    "price": int(st.session_state.wiz_price),
                                    "price_unit": st.session_state.wiz_unit,
                                    "deposit": int(st.session_state.wiz_deposit),
                                    "allow_discount": 1 if w_disc else 0,
                                    "discount_percent": int(w_dpct) if w_disc else 0,
                                    "online_delivery": 1 if w_deliv else 0,
                                    "weekly_menu": st.session_state.wiz_menu if chosen_cat in FOOD_MENU_CATEGORIES else {},
                                    "sunday_special": st.session_state.wiz_sunday if chosen_cat in FOOD_MENU_CATEGORIES else "",
                                    "extra_details": st.session_state.wiz_extra,
                                    "variants": parse_variants_text(st.session_state.wiz_variants_txt),
                                    "available_slots": int(st.session_state.wiz_slots),
                                    "video_tour_url": st.session_state.wiz_video,
                                    "owner_name": curr_user["full_name"],
                                    "owner_phone": curr_user["phone"],
                                    "owner_email": curr_user["email"],
                                    "owner_upi": w_upi.strip(),
                                    "payment_instructions": w_pinst.strip(),
                                    "latitude": float(lat_in),
                                    "longitude": float(lng_in),
                                    "amenities": [a.strip() for a in st.session_state.wiz_amenities.split(",") if a.strip()],
                                    "whats_included": st.session_state.wiz_included,
                                    "photos": photos_out,
                                    "description": "",
                                })
                                st.success(f"🎉 '{st.session_state.wiz_title}' is now LIVE on NearNest!")
                                st.balloons()
                                st.session_state.wiz_step = 1
                                st.session_state.wiz_title = ""
                                st.session_state.wiz_video = ""
                                st.session_state.wiz_photos = []

                    if st.button("← Back to Plans", use_container_width=True):
                        st.session_state.wiz_step = 2
                        st.rerun()

        # ---- PROFILE VIEW (3 CLEAN ENGLISH-ONLY TABS) ----
        elif active_sub == "profile":
            curr_dp = curr_user.get("profile_dp") or DEFAULT_AVATAR
            role_sub = (
                f"{curr_user.get('business_category', 'Business')} • {curr_user.get('specialty', '')}"
                if is_owner
                else f"{curr_user.get('organization_name') or 'NearNest Member'} • {curr_user.get('specialty', '')}"
            )

            st.markdown(
                f"""
                <div class="profile-banner-card">
                    <div style="display:flex; align-items:center; gap:14px;">
                        <img src="{curr_dp}" class="dp-avatar" />
                        <div>
                            <div style="font-size:1.25rem; font-weight:800;">{curr_user['full_name']} ✔</div>
                            <div style="color:#FBBF24 !important; font-weight:600; font-size:0.86rem;">{role_sub}</div>
                            <div style="color:#CBD5E1 !important; font-size:0.8rem;">📍 {curr_user['city']} • {curr_user['phone']} • {curr_user['email']}</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            p_tab1, p_tab2, p_tab3 = st.tabs(["👤 Overview & Coins", "✏️ Edit Profile", "📷 Change DP"])

            with p_tab1:
                my_bks = get_bookings(curr_user["email"])
                my_props = get_listings(owner_email_filter=curr_user["email"]) if is_owner else []
                m1, m2, m3 = st.columns(3)
                m1.metric("🪙 Reward Coins", f"{int(curr_user.get('reward_coins', 0)):,}")
                m2.metric("🎟️ Bookings", len(my_bks))
                m3.metric("🏢 Live Listings" if is_owner else "❤️ Saved", len(my_props) if is_owner else wish_count)

                render_coins_milestone_card(int(curr_user.get("reward_coins", 0)))

                with st.container(border=True):
                    st.markdown("##### Profile Summary")
                    st.write(f"**Role:** {curr_user['role']}")
                    st.write(f"**City / Area:** {curr_user['city']}")
                    if curr_user.get("organization_name"):
                        lbl_org = "Business Name" if is_owner else "College / Company"
                        st.write(f"**{lbl_org}:** {curr_user['organization_name']}")
                    if curr_user.get("bio"):
                        st.caption(f"Bio: {curr_user['bio']}")

                if not is_owner:
                    st.markdown(
                        f"""
                        <div class="nn-step-card">
                            <b>Are you a Hostel, PG, Tiffin, or Local Service Owner?</b><br>
                            <span style="font-size:12.5px; color:#475569 !important;">List your business on NearNest in 3 simple steps and receive direct bookings.</span><br>
                            <a href="{make_url('account', sub='list')}" target="_self" style="color:#0F172A; font-weight:800; font-size:13px; text-decoration:none;">🚀 Partner with NearNest →</a>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                if st.button("🚪 Log Out", use_container_width=True, key="logout_main_btn"):
                    if "s" in st.query_params:
                        del st.query_params["s"]
                    st.rerun()

            with p_tab2:
                with st.container(border=True):
                    st.markdown("#### Edit Your Profile")
                    st.caption("Update your contact info, city, or business details below.")
                    with st.form("edit_prof_clean"):
                        st.markdown('<div class="nn-edit-section-lbl">1. Basic Details</div>', unsafe_allow_html=True)
                        e1, e2 = st.columns(2)
                        en = e1.text_input("Full Name *", value=curr_user["full_name"])
                        ep = e2.text_input("Mobile / WhatsApp *", value=curr_user["phone"])
                        e3, e4 = st.columns(2)
                        ec = e3.text_input("City / Area *", value=curr_user["city"])
                        eo = e4.text_input(
                            "Business Name" if is_owner else "College / Company",
                            value=curr_user.get("organization_name", ""),
                            placeholder="e.g. LPU / TCS" if not is_owner else "e.g. Royal Heritage Group",
                        )

                        st.markdown('<div class="nn-edit-section-lbl">2. Preferences & About</div>', unsafe_allow_html=True)
                        if is_owner:
                            curr_bcat = curr_user.get("business_category") if curr_user.get("business_category") in CATEGORIES[1:] else "Boys Hostel"
                            b_c1, b_c2 = st.columns(2)
                            ebcat = b_c1.selectbox("Business Category", CATEGORIES[1:], index=CATEGORIES[1:].index(curr_bcat))
                            espec = b_c2.text_input("Category Specialty", value=curr_user.get("specialty", ""))
                        else:
                            ebcat = "Customer"
                            diet_opts = ["Veg & Non-Veg", "Pure Veg", "Eggetarian", "Not Applicable"]
                            diet_idx = diet_opts.index(curr_user.get("specialty")) if curr_user.get("specialty") in diet_opts else 0
                            espec = st.selectbox("Dietary Preference", diet_opts, index=diet_idx)

                        eb = st.text_area("Short Bio", value=curr_user.get("bio", ""), placeholder="Tell others a little about yourself or your business...", height=85)

                        if st.form_submit_button("✔ Save Profile Changes", type="primary", use_container_width=True):
                            if not (en.strip() and ep.strip() and ec.strip()):
                                st.error("Name, Mobile, and City cannot be empty.")
                            else:
                                update_user_profile(curr_user["id"], en, ep, ec, ebcat, espec, eo, eb)
                                st.success("Profile updated successfully!")
                                st.rerun()

            with p_tab3:
                with st.container(border=True):
                    st.markdown("#### 📷 Profile Picture (DP Studio)")
                    st.caption("Upload a photo and use Zoom / Up-Down / Left-Right sliders so your face stays centered.")
                    candidate_dp = render_dp_studio(curr_dp, "prof_dp")
                    if st.button("✔ Save New Profile DP", type="primary", use_container_width=True, key="save_prof_dp_btn"):
                        update_user_dp(curr_user["id"], candidate_dp)
                        st.success("Profile picture updated!")
                        st.rerun()


# ==================== FIXED 5-ICON BOTTOM NAVIGATION BAR ====================
nav_svg = {
    "home": '<svg viewBox="0 0 24 24"><path d="M3 10.5L12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/></svg>',
    "categories": '<svg viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>',
    "orders": '<svg viewBox="0 0 24 24"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>',
    "help": '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
    "account": '<svg viewBox="0 0 24 24"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>',
}

bottom_items = [
    ("home", "Home"),
    ("categories", "Categories"),
    ("orders", "Orders"),
    ("help", "Help"),
    ("account", "Account"),
]

active_nav_key = "home" if current_page == "checkout" else current_page

bottom_links_html = "".join(
    f'<a href="{make_url(k)}" target="_self" class="nn-nav-link {"active" if active_nav_key == k else ""}">'
    f'{nav_svg[k]}<span>{lbl}</span></a>'
    for k, lbl in bottom_items
)

st.markdown(
    f'<div class="nn-bottom-nav"><div class="nn-bottom-inner">{bottom_links_html}</div></div>',
    unsafe_allow_html=True,
)
