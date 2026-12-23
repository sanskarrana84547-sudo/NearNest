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
SENDER_GMAIL = get_secret("SENDER_GMAIL", "your_nearnest_email@gmail.com")
SENDER_APP_PASSWORD = get_secret("SENDER_APP_PASSWORD", "")
BREVO_API_KEY = get_secret("BREVO_API_KEY", "")
GEMINI_API_KEY = get_secret("GEMINI_API_KEY", "")
GOOGLE_MAPS_API_KEY = get_secret("GOOGLE_MAPS_API_KEY", "")

# Official Platform Owner Support Contact
SUPPORT_WHATSAPP_NUMBER = "+91 7644829851"
SUPPORT_WHATSAPP_DIGITS = "917644829851"
SUPPORT_EMAIL = "ethosweb6@gmail.com"

# Reward Coins & Referral Config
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
    "Room": {
        "name_ph": "e.g. Shanti Niketan Single Room",
        "price": 4500,
        "unit": "per month",
        "deposit": 2000,
        "delivery": False,
        "slots": 4,
        "included": "Single Bed, Mattress, Study Table, Fan, Water Included",
        "amenities": "Independent Entry, Attached Washroom, Wi-Fi, Power Backup, RO Water",
        "extra_label": "Room Type & Entry Timing",
        "extra_default": "Single Independent Room | 24x7 Entry (No Curfew)",
        "pay_note": "Confirm room availability on WhatsApp before paying 50% advance via UPI. Balance due on move-in.",
        "variants_default": "Single Non-AC Room: 4500\nSingle AC Room: 6500\nShared Room (Per Bed): 2800",
    },
    "Flat": {
        "name_ph": "e.g. Green Park 2 BHK Furnished Flat",
        "price": 16000,
        "unit": "per month",
        "deposit": 30000,
        "delivery": False,
        "slots": 2,
        "included": "2 Bedrooms, Modular Kitchen, Wardrobes, Geysers, Maintenance",
        "amenities": "Gated Society, Lift, Covered Parking, 24x7 Security, Water Supply",
        "extra_label": "BHK & Preferred Tenants",
        "extra_default": "2 BHK Semi-Furnished | Students & Families Welcome",
        "pay_note": "Call or WhatsApp owner to confirm dates before sending 50% token advance via UPI.",
        "variants_default": "1 BHK Semi-Furnished: 11000\n2 BHK Semi-Furnished: 16000\n2 BHK Fully Furnished: 22000",
    },
    "Girls Hostel": {
        "name_ph": "e.g. Royal Heritage Girls Hostel",
        "price": 6000,
        "unit": "per month",
        "deposit": 3000,
        "delivery": False,
        "slots": 5,
        "included": "Bed, Mattress, Almirah, 3 Daily Meals, Wi-Fi, Electricity",
        "amenities": "Female Warden, 24x7 CCTV, Biometric Entry, RO Water, Power Backup",
        "extra_label": "Sharing Type & Gate Timing",
        "extra_default": "2-Seater & 3-Seater AC/Non-AC | Gate Timing: 9:30 PM",
        "pay_note": "Confirm bed availability with warden on WhatsApp, pay 50% advance via UPI, and share UTR below.",
        "variants_default": "3-Seater Cooler Room: 5500\n2-Seater Cooler Room: 6000\n2-Seater AC Room: 7800\n1-Seater AC Room: 9500",
    },
    "Boys Hostel": {
        "name_ph": "e.g. Scholars Pride Boys Hostel",
        "price": 5800,
        "unit": "per month",
        "deposit": 2500,
        "delivery": False,
        "slots": 6,
        "included": "Bed, Study Desk, 3 Daily Meals, Daily Housekeeping, Wi-Fi",
        "amenities": "High-Speed Wi-Fi, Bike Parking, CCTV, RO Water, Power Backup",
        "extra_label": "Sharing Type & Gate Timing",
        "extra_default": "1-Seater & 2-Seater | Gate Timing: 10:30 PM",
        "pay_note": "Confirm bed availability on WhatsApp, pay 50% advance via UPI, and pay balance at check-in.",
        "variants_default": "3-Seater Standard: 5000\n2-Seater Cooler: 5800\n2-Seater AC: 7200\n1-Seater AC: 8500",
    },
    "PG": {
        "name_ph": "e.g. Executive Comfort Co-Living PG",
        "price": 8000,
        "unit": "per month",
        "deposit": 4000,
        "delivery": False,
        "slots": 4,
        "included": "AC Room, Breakfast & Dinner, Weekly Laundry, Wi-Fi",
        "amenities": "AC Rooms, Washing Machine, Smart TV Lounge, Parking, CCTV",
        "extra_label": "Sharing Type & Access",
        "extra_default": "Single / Twin Sharing | 24x7 Biometric Access",
        "pay_note": "Message owner on WhatsApp before paying 50% advance via UPI.",
        "variants_default": "Twin Sharing AC: 8000\nSingle Studio AC: 11500",
    },
    "Hotel": {
        "name_ph": "e.g. Hotel Grand Palace & Residency",
        "price": 3200,
        "unit": "per night",
        "deposit": 0,
        "delivery": False,
        "slots": 8,
        "included": "Deluxe AC Room, Complimentary Breakfast, Free Wi-Fi",
        "amenities": "24x7 Room Service, Valet Parking, Restaurant, Lift",
        "extra_label": "Check-in & Check-out Policy",
        "extra_default": "Check-in: 12:00 PM | Check-out: 11:00 AM",
        "pay_note": "Pay 50% advance via UPI to lock tariff; pay remaining balance at reception.",
        "variants_default": "Standard AC Room: 2400\nDeluxe AC + Breakfast: 3200\nExecutive Suite: 5000",
    },
    "Restaurant": {
        "name_ph": "e.g. Spice Garden Family Restaurant",
        "price": 800,
        "unit": "for 2",
        "deposit": 0,
        "delivery": True,
        "slots": 15,
        "included": "Reserved Family Table or 30-Min Hot Food Delivery",
        "amenities": "AC Dining Hall, Online Delivery, Pure Veg & Non-Veg",
        "extra_label": "Cuisine & Opening Hours",
        "extra_default": "North Indian, Chinese & Tandoor | Open: 11 AM - 11 PM",
        "pay_note": "Pay 50% advance via UPI to confirm your table or delivery order.",
        "variants_default": "Combo for 2: 800\nFamily Feast for 4: 1500",
    },
    "Tiffin & Mess": {
        "name_ph": "e.g. Homestyle Fresh Tiffin Service",
        "price": 2800,
        "unit": "per month",
        "deposit": 0,
        "delivery": True,
        "slots": 20,
        "included": "4 Butter Roti, Dal, Rice, Seasonal Sabzi, Salad & Sunday Special",
        "amenities": "Doorstep Delivery, Pure Veg Option, Hygienic Kitchen, RO Water",
        "extra_label": "Delivery Timings & Trial Meal",
        "extra_default": "Lunch: 12:30 PM | Dinner: 8:00 PM | ₹90 Trial Available",
        "pay_note": "Confirm delivery area & meal preference on WhatsApp. Start with a ₹90 trial or 50% monthly advance.",
        "variants_default": "Lunch + Dinner Monthly: 2800\nOnly Lunch Monthly: 1600\nOnly Dinner Monthly: 1600\n1-Time Trial Meal: 90",
    },
    "Cafe & Bakery": {
        "name_ph": "e.g. The Brew & Roast Artisan Cafe",
        "price": 500,
        "unit": "for 2",
        "deposit": 0,
        "delivery": True,
        "slots": 12,
        "included": "2 Specialty Coffees + 1 Fresh Pizza + Garlic Bread",
        "amenities": "Cake & Food Delivery, Free Work Wi-Fi, Outdoor Seating",
        "extra_label": "Specialty & Timings",
        "extra_default": "Fresh Custom Cakes & Coffee | Open: 9 AM - 11 PM",
        "pay_note": "Confirm order on WhatsApp and pay 50% advance via UPI.",
        "variants_default": "Coffee & Pizza Combo: 500\n1/2 kg Custom Cake: 650",
    },
    "Club": {
        "name_ph": "e.g. Skyline Rooftop Lounge & Club",
        "price": 2000,
        "unit": "couple pass",
        "deposit": 0,
        "delivery": False,
        "slots": 10,
        "included": "VIP Entry Pass + ₹1500 Redeemable F&B Cover",
        "amenities": "Live DJ, Rooftop Terrace, VIP Lounge, Valet Parking",
        "extra_label": "Dress Code & Party Hours",
        "extra_default": "Smart Casuals | 7:00 PM - 1:30 AM",
        "pay_note": "Pay 50% advance via UPI to confirm entry; balance at desk.",
        "variants_default": "Stag Entry Pass: 1200\nCouple Entry + Cover: 2000\nVIP Table (4 Guests): 5500",
    },
    "Gym & Fitness": {
        "name_ph": "e.g. IronPulse 24x7 Unisex Gym",
        "price": 1500,
        "unit": "per month",
        "deposit": 0,
        "delivery": False,
        "slots": 25,
        "included": "Cardio & Weight Floor, Free Diet Chart, BMI Check",
        "amenities": "Certified Trainers, AC Floor, Steam Bath, Locker Room",
        "extra_label": "Timings & Free Trial",
        "extra_default": "5:30 AM - 10:30 PM | 1-Day Free Trial Available",
        "pay_note": "Book a free 1-day trial first or pay 50% advance via UPI to lock discount.",
        "variants_default": "1-Month Membership: 1500\n3-Month Transformation Pack: 3900\n6-Month Pro Pack: 6800\n1-Day Free Trial Pass: 0",
    },
    "Laundry & Dry Clean": {
        "name_ph": "e.g. QuickWash Express Laundry",
        "price": 699,
        "unit": "per month",
        "deposit": 0,
        "delivery": True,
        "slots": 30,
        "included": "Wash + Fold + Steam Press (40 Clothes/Mo) with Pick-up & Drop",
        "amenities": "Free Doorstep Pick-up & Delivery, 24-Hour Turnaround",
        "extra_label": "Turnaround Time",
        "extra_default": "24-Hour Express Delivery | Free Gate Pick-up",
        "pay_note": "Share your location on WhatsApp; pay 50% advance via UPI or on first pick-up.",
        "variants_default": "Student Monthly (40 Clothes): 699\nPer-Kg Wash & Fold (5 kg): 350",
    },
    "Library & Co-Working": {
        "name_ph": "e.g. Scholar's Nest 24x7 Silent Library",
        "price": 1200,
        "unit": "per month",
        "deposit": 200,
        "delivery": False,
        "slots": 9,
        "included": "Reserved Desk, Light & Socket, Daily Newspapers, Locker",
        "amenities": "Pin-Drop Silence, 300 Mbps Wi-Fi, AC Hall, Free Tea/Coffee",
        "extra_label": "Shift Timings",
        "extra_default": "Open 24x7 | Morning, Evening & Full-Day Shifts",
        "pay_note": "Confirm shift slot on WhatsApp and pay 50% advance via UPI.",
        "variants_default": "Half-Day Shift (6 Hrs): 750\nFull-Day Reserved Desk: 1200\n24x7 Cabin + Locker: 1600",
    },
    "Bike & Scooty Rental": {
        "name_ph": "e.g. RideEasy Scooter & Bike Rentals",
        "price": 400,
        "unit": "per day",
        "deposit": 1000,
        "delivery": True,
        "slots": 7,
        "included": "Well-Maintained Scooter/Bike, 2 ISI Helmets, Doorstep Pick-up",
        "amenities": "Activa & Royal Enfield, Doorstep Delivery, Zero Hidden Charges",
        "extra_label": "License & Kilometer Policy",
        "extra_default": "Original DL + Govt ID Required | 200 km/day limit",
        "pay_note": "WhatsApp DL photo to check availability; pay 50% rental advance via UPI.",
        "variants_default": "Honda Activa / Jupiter (Daily): 400\nRoyal Enfield Classic 350 (Daily): 950\nMonthly Student Pass: 4500",
    },
    "Home Repair": {
        "name_ph": "e.g. FixFast Electrician, Plumber & AC Repair",
        "price": 250,
        "unit": "per visit",
        "deposit": 0,
        "delivery": True,
        "slots": 10,
        "included": "On-Site Inspection, Minor Wiring & Tap Fix, 30-Day Warranty",
        "amenities": "45-Min Doorstep Arrival, Verified Technicians, Transparent Billing",
        "extra_label": "Response Time",
        "extra_default": "45-Min Doorstep Arrival | 30-Day Repair Warranty",
        "pay_note": "Message issue on WhatsApp; pay 50% visit advance via UPI or after work.",
        "variants_default": "Electrician / Plumber Visit: 250\nAC Jet Service & Gas Check: 599\nGeyser / RO Repair: 450",
    },
    "Water Jar & Gas": {
        "name_ph": "e.g. PureDrop 20L RO Water Jar & Gas",
        "price": 45,
        "unit": "per jar",
        "deposit": 150,
        "delivery": True,
        "slots": 50,
        "included": "Sealed BIS-Certified 20L RO Water Jar delivered to your door",
        "amenities": "20-Min Doorstep Delivery, Chilled RO Water, 5kg & 14kg Gas",
        "extra_label": "Delivery Speed",
        "extra_default": "20-Min Express Delivery to Room or Flat Floor",
        "pay_note": "WhatsApp your room/floor number for 20-min delivery.",
        "variants_default": "Single 20L Chilled RO Jar: 45\nMonthly 15 Jars Card: 600\n5kg Gas Cylinder Refill: 580",
    },
    "Shifting & Packers": {
        "name_ph": "e.g. SafeMove Student & Flat Shifting",
        "price": 1200,
        "unit": "local shifting",
        "deposit": 0,
        "delivery": True,
        "slots": 5,
        "included": "Loading, Transport up to 15 km, and Unloading with Helpers",
        "amenities": "Tata Ace / Mini Tempo, 2 Trained Helpers, Carton Boxes",
        "extra_label": "Vehicle & Coverage",
        "extra_default": "Tata Ace / Pickup | Up to 15 km Local Shifting",
        "pay_note": "Share pick-up & drop points on WhatsApp; pay 50% advance via UPI.",
        "variants_default": "Hostel / Room Shift (1 Helper): 650\n1-2 BHK Shift (Tempo + 2 Helpers): 1200\nFull Flat Shift + Packing: 2400",
    },
}


# ==================== HELPERS: EMAIL, OTP, IMAGE & VARIANTS ====================
def validate_real_email(email: str) -> tuple[bool, str]:
    email = email.strip().lower()
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if not re.match(pattern, email):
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
                json={
                    "sender": {"name": "NearNest", "email": sender},
                    "to": [{"email": receiver_email.strip()}],
                    "subject": subject,
                    "textContent": body,
                },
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
            smtp.ehlo()
            smtp.starttls()
            smtp.ehlo()
            smtp.login(sender, app_pw)
            smtp.send_message(msg)
        return True, "Email sent successfully."
    except Exception:
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as smtp:
                smtp.login(sender, app_pw)
                smtp.send_message(msg)
            return True, "Email sent successfully."
        except Exception as err:
            return False, f"SMTP_FALLBACK: {err}"


def send_otp_to_gmail(receiver_email: str, otp_code: str, user_name: str, purpose: str = "Verification") -> tuple[bool, str]:
    ok, _ = send_email_message(
        receiver_email,
        f"{otp_code} is your NearNest {purpose} Code",
        f"Hello {user_name},\n\n"
        f"Your 6-digit NearNest {purpose.lower()} code is: {otp_code}\n\n"
        f"This code is valid for 10 minutes. Do not share it with anyone.\n\n"
        f"Regards,\nTeam NearNest\nSupport: {SUPPORT_EMAIL} | WhatsApp: {SUPPORT_WHATSAPP_NUMBER}",
    )
    if ok:
        return True, f"✅ 6-digit OTP sent to {receiver_email} (Backup OTP: {otp_code})"
    # Instant on-screen OTP fallback so users never get stuck on cloud SMTP blocks
    return True, f"⚡ Instant Verification OTP: {otp_code} — Enter this 6-digit code below."


def send_owner_booking_alert(owner_email: str, owner_name: str, bk: Dict, booking_ref: str) -> None:
    if not owner_email or "@" not in owner_email:
        return
    body = (
        f"Hello {owner_name},\n\n"
        f"You have received a new booking request on NearNest!\n\n"
        f"Booking Ref: {booking_ref}\n"
        f"Listing: {bk['listing_title']} ({bk['city']})\n"
        f"Selected Plan: {bk.get('selected_variant') or 'Standard'}\n"
        f"Customer: {bk['customer_name']} | Phone: {bk['customer_phone']}\n"
        f"Start Date: {bk['checkin_date']} | Units: {bk['guests_count']}\n"
        f"Payment Plan: {bk['payment_plan']} ({bk['payment_method']})\n"
        f"Advance Claimed: INR {bk['paid_amount']:,} | Balance Due: INR {bk['remaining_amount']:,}\n"
        f"UPI UTR / Ref: {bk.get('utr_number') or 'Not provided'}\n\n"
        f"Log in to NearNest Account -> Orders to verify and confirm.\n\n"
        f"Regards,\nTeam NearNest"
    )
    send_email_message(owner_email, f"New NearNest Booking {booking_ref} – {bk['listing_title']}", body)


def build_whatsapp_booking_slip_url(owner_phone: str, owner_name: str, bk: Dict, booking_ref: str) -> str:
    clean_ph = "".join(ch for ch in (owner_phone or "") if ch.isdigit())
    slip = (
        f"Hello {owner_name}, I just submitted a booking on NearNest!\n\n"
        f"Booking Ref: *{booking_ref}*\n"
        f"Listing: {bk['listing_title']} ({bk['city']})\n"
        f"Selected Plan: {bk.get('selected_variant') or 'Standard'}\n"
        f"Start Date: {bk['checkin_date']} | Units: {bk['guests_count']}\n"
        f"Customer: {bk['customer_name']} ({bk['customer_phone']})\n"
        f"Net Total: ₹{bk['total_amount']:,}\n"
        f"Advance Paid: ₹{bk['paid_amount']:,} | Balance Due: ₹{bk['remaining_amount']:,}\n"
        f"UPI UTR / Ref: {bk.get('utr_number') or 'Pay at Venue / Pending'}\n\n"
        f"Please verify and confirm my booking."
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
                new_h = int(img.height * (max_width / img.width))
                img = img.resize((max_width, new_h), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=82, optimize=True)
            b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
            return f"data:image/jpeg;base64,{b64}"
        except Exception:
            pass
    mime = uploaded_file.type or "image/jpeg"
    b64 = base64.b64encode(raw).decode("utf-8")
    return f"data:{mime};base64,{b64}"


def process_framed_avatar(uploaded_file, zoom: float = 1.0, pan_x: int = 0, pan_y: int = 0) -> str:
    raw = uploaded_file.getvalue()
    if PIL_AVAILABLE:
        try:
            img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
            w, h = img.size
            side = int(min(w, h) / max(1.0, zoom))
            max_dx = max(0, (w - side) // 2)
            max_dy = max(0, (h - side) // 2)
            cx = (w // 2) + int((pan_x / 50.0) * max_dx)
            cy = (h // 2) + int((pan_y / 50.0) * max_dy)
            left = max(0, min(w - side, cx - side // 2))
            top = max(0, min(h - side, cy - side // 2))
            cropped = img.crop((left, top, left + side, top + side)).resize((320, 320), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            cropped.save(buf, format="JPEG", quality=88, optimize=True)
            b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
            return f"data:image/jpeg;base64,{b64}"
        except Exception:
            pass
    return encode_image_file(uploaded_file, max_width=320)


def parse_variants_text(raw_text: str) -> List[Dict]:
    variants = []
    for line in (raw_text or "").splitlines():
        line = line.strip()
        if not line:
            continue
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
            f"""
            <div style="text-align:center; padding:8px; background:#F8FAFC; border:1px solid #E2E8F0; border-radius:14px;">
                <img src="{dp_src}" class="dp-studio-preview" />
                <div style="font-size:11px; color:#64748B; font-weight:700; margin-top:6px;">Live DP Preview</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        up_file = st.file_uploader("Upload Photo (JPG / PNG)", type=["png", "jpg", "jpeg", "webp"], key=f"{key_prefix}_up")
        if up_file:
            z1, z2, z3 = st.columns(3)
            zoom_v = z1.slider("Zoom", 1.0, 2.5, 1.15, 0.05, key=f"{key_prefix}_zm")
            pan_y = z2.slider("Up / Down", -50, 50, -10, 5, key=f"{key_prefix}_py")
            pan_x = z3.slider("Left / Right", -50, 50, 0, 5, key=f"{key_prefix}_px")
            framed = process_framed_avatar(up_file, zoom=zoom_v, pan_x=pan_x, pan_y=pan_y)
            st.markdown(
                f'<div style="font-size:12px; color:#15803D; font-weight:700;">✔ Adjusted Preview Ready</div>'
                f'<img src="{framed}" style="width:52px; height:52px; border-radius:50%; object-fit:cover; border:2px solid #0F172A; margin-top:4px;" />',
                unsafe_allow_html=True,
            )
            return framed
        av_choice = st.selectbox("Or Choose Ready Avatar", ["Keep Current"] + list(PRESET_AVATARS.keys()), key=f"{key_prefix}_av")
        if av_choice != "Keep Current":
            return PRESET_AVATARS[av_choice]
    return dp_src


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
                referral_code TEXT DEFAULT '',
                referred_by TEXT DEFAULT '',
                referrals_count INTEGER DEFAULT 0,
                session_token TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        _safe_add_column(conn, "users", "session_token TEXT DEFAULT ''")
        _safe_add_column(conn, "users", "referral_code TEXT DEFAULT ''")
        _safe_add_column(conn, "users", "referred_by TEXT DEFAULT ''")
        _safe_add_column(conn, "users", "referrals_count INTEGER DEFAULT 0")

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
        _safe_add_column(conn, "listings", "variants TEXT DEFAULT '[]'")
        _safe_add_column(conn, "listings", "owner_upi TEXT DEFAULT ''")
        _safe_add_column(conn, "listings", "payment_instructions TEXT DEFAULT ''")
        _safe_add_column(conn, "listings", "is_verified INTEGER NOT NULL DEFAULT 1")
        _safe_add_column(conn, "listings", "views_count INTEGER NOT NULL DEFAULT 0")
        _safe_add_column(conn, "listings", "available_slots INTEGER NOT NULL DEFAULT 5")
        _safe_add_column(conn, "listings", "video_tour_url TEXT DEFAULT ''")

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
        _safe_add_column(conn, "bookings", "selected_variant TEXT DEFAULT 'Standard Plan'")
        _safe_add_column(conn, "bookings", "coins_redeemed INTEGER DEFAULT 0")
        _safe_add_column(conn, "bookings", "utr_number TEXT DEFAULT ''")
        _safe_add_column(conn, "bookings", "payment_screenshot TEXT DEFAULT ''")
        _safe_add_column(conn, "bookings", "booking_status TEXT NOT NULL DEFAULT 'Pending Verification'")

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
        row = conn.execute("SELECT COUNT(*) as total FROM listings").fetchone()
        return row["total"]


def register_user(
    full_name: str,
    email: str,
    phone: str,
    role: str,
    password: str,
    city: str = "Phagwara",
    business_category: str = "",
    specialty: str = "",
    organization_name: str = "",
    profile_dp: str = "",
    bio: str = "",
) -> tuple[bool, str]:
    try:
        token = uuid.uuid4().hex[:16]
        with get_connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO users (
                    full_name, email, phone, role, password_hash, city,
                    business_category, specialty, organization_name, profile_dp, bio,
                    reward_coins, session_token
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    full_name.strip(),
                    email.strip().lower(),
                    phone.strip(),
                    role,
                    hash_password(password),
                    city.strip(),
                    business_category,
                    specialty,
                    organization_name.strip(),
                    profile_dp or DEFAULT_AVATAR,
                    bio.strip(),
                    REFEREE_WELCOME_COINS,
                    token,
                ),
            )
            new_id = cur.lastrowid
            prefix = "".join(ch for ch in full_name.upper() if ch.isalpha())[:4] or "NEAR"
            ref_code = f"NN{prefix}{new_id}8"
            conn.execute("UPDATE users SET referral_code = ? WHERE id = ?", (ref_code, new_id))
            conn.commit()
        return True, "Account created successfully!"
    except sqlite3.IntegrityError:
        return False, "This email address is already registered. Please log in."


def authenticate_user(email: str, password: str) -> Optional[Dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ? AND password_hash = ?",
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


def get_user_by_email(email: str) -> Optional[Dict]:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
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
        return {int(r["listing_id"]): (float(r["avg_r"]), int(r["cnt"])) for r in rows}


def get_wishlist_ids(user_key: str) -> List[int]:
    with get_connection() as conn:
        rows = conn.execute("SELECT listing_id FROM wishlists WHERE user_key = ?", (user_key,)).fetchall()
        return [r["listing_id"] for r in rows]


def toggle_wishlist(user_key: str, listing_id: int) -> None:
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM wishlists WHERE user_key = ? AND listing_id = ?",
            (user_key, listing_id),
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
    user_id: int,
    full_name: str,
    phone: str,
    city: str,
    business_category: str,
    specialty: str,
    organization_name: str,
    bio: str,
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
                full_name.strip(),
                phone.strip(),
                city.strip(),
                business_category,
                specialty,
                organization_name.strip(),
                bio.strip(),
                user_id,
            ),
        )
        conn.commit()


def adjust_coins(email: str, delta: int) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET reward_coins = MAX(0, reward_coins + ?) WHERE LOWER(email) = ?",
            (delta, email.strip().lower()),
        )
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


def apply_referral_reward(ref_code_input: str, new_user_email: str) -> tuple[bool, str]:
    code = (ref_code_input or "").strip().upper()
    if not code:
        return False, ""
    referrer = find_referrer_by_code(code)
    if not referrer:
        return False, "Referral code not found."
    if referrer["email"].strip().lower() == new_user_email.strip().lower():
        return False, "Self-referral is not allowed."
    with get_connection() as conn:
        # Credit +1,500 Coins to Referrer
        conn.execute(
            "UPDATE users SET reward_coins = COALESCE(reward_coins, 0) + ?, referrals_count = COALESCE(referrals_count, 0) + 1 WHERE id = ?",
            (REFERRER_BONUS_COINS, referrer["id"]),
        )
        # Credit +100 Extra Referral Bonus Coins to New User (Total 200 Coins)
        conn.execute(
            "UPDATE users SET reward_coins = COALESCE(reward_coins, 0) + ?, referred_by = ? WHERE LOWER(email) = ?",
            (REFEREE_WELCOME_COINS, code, new_user_email.strip().lower()),
        )
        conn.commit()
    return True, referrer["full_name"]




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
        "Sunita Devi",
        "owner@nearnest.in",
        "+919835100001",
        "Business / Property Owner",
        "owner123",
        city="Ranchi",
        business_category="Girls Hostel",
        specialty="Pure Veg Girls Hostel",
        organization_name="Royal Heritage Group",
        profile_dp="https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=300",
        bio="Safe stays & home-cooked meals in Lalpur, Ranchi.",
    )
    register_user(
        "Coach Vikramjeet",
        "gym@nearnest.in",
        "+919811200012",
        "Business / Property Owner",
        "gym123",
        city="New Delhi",
        business_category="Gym & Fitness",
        specialty="Unisex Gym & Cardio",
        organization_name="IronPulse Fitness Studio",
        profile_dp="https://images.unsplash.com/photo-1534438327276-14e5300c3a48?w=300",
        bio="Strength & Conditioning Coach | Rajouri Garden.",
    )
    register_user(
        "Ankit Sharma",
        "customer@nearnest.in",
        "+919800000001",
        "Customer",
        "user123",
        city="Phagwara",
        business_category="Customer",
        specialty="Veg & Non-Veg",
        organization_name="LPU B.Tech AI & ML",
        profile_dp="https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300",
        bio="Looking for clean stays & rides near Law Gate, Phagwara.",
    )

    pan_india_listings = [
        {
            "title": "Law Gate Scholars Boys Hostel & PG",
            "category": "Boys Hostel",
            "state": "Punjab",
            "city": "Phagwara",
            "locality": "Law Gate",
            "full_address": "Street 4, Opposite LPU Main Gate, Law Gate, Phagwara, Punjab 144411",
            "price": 6200,
            "price_unit": "per month",
            "deposit": 3000,
            "allow_discount": 1,
            "discount_percent": 10,
            "online_delivery": 0,
            "weekly_menu": json.dumps(DEFAULT_WEEKLY_MENU),
            "sunday_special": "Chole Bhature Breakfast + Shahi Paneer / Butter Chicken Dinner & Gulab Jamun",
            "extra_details": "1-Seater & 2-Seater AC/Cooler Rooms | 5 Min Walk to LPU Gate",
            "variants": json.dumps([
                {"name": "3-Seater Standard Room", "price": 5000},
                {"name": "2-Seater Cooler Room", "price": 6200},
                {"name": "2-Seater AC Room", "price": 7500},
                {"name": "1-Seater Private AC", "price": 8800},
            ]),
            "owner_name": "Harvinder Singh",
            "owner_phone": "+919815500099",
            "owner_email": "lawgatehostel.pb@gmail.com",
            "owner_upi": "lawgatehostel@okhdfcbank",
            "payment_instructions": "Confirm AC/Non-AC room availability on WhatsApp first. Pay 50% advance via UPI and submit UTR below.",
            "is_verified": 1,
            "views_count": 48,
            "available_slots": 4,
            "video_tour_url": "",
            "latitude": 31.2536,
            "longitude": 75.7037,
            "amenities": json.dumps(["High-Speed Wi-Fi", "24x7 Power Backup", "RO Drinking Water", "Bike Parking", "CCTV"]),
            "whats_included": "Bed, Mattress, Study Table, Almirah, 3 Daily Meals, Weekly Room Cleaning",
            "photos": json.dumps([
                "https://images.unsplash.com/photo-1595526114035-0d45ed16cfbf?w=800",
                "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?w=800",
            ]),
            "description": "Clean and student-friendly boys hostel at Law Gate, Phagwara with homestyle food and fast Wi-Fi.",
        },
        {
            "title": "Royal Heritage Girls Hostel",
            "category": "Girls Hostel",
            "state": "Jharkhand",
            "city": "Ranchi",
            "locality": "Lalpur",
            "full_address": "Plot 14, Circular Road, Near Plaza Chowk, Lalpur, Ranchi, Jharkhand 834001",
            "price": 6000,
            "price_unit": "per month",
            "deposit": 3000,
            "allow_discount": 1,
            "discount_percent": 10,
            "online_delivery": 0,
            "weekly_menu": json.dumps(DEFAULT_WEEKLY_MENU),
            "sunday_special": "Shahi Paneer / Chicken Curry, Butter Naan, Jeera Rice, Raita & Hot Gulab Jamun",
            "extra_details": "2-Seater & 3-Seater AC/Non-AC | Gate Timing: 9:30 PM",
            "variants": json.dumps([
                {"name": "3-Seater Non-AC", "price": 5400},
                {"name": "2-Seater Cooler Room", "price": 6000},
                {"name": "2-Seater AC Room", "price": 7600},
                {"name": "1-Seater AC Room", "price": 9200},
            ]),
            "owner_name": "Sunita Devi",
            "owner_phone": "+919835100001",
            "owner_email": "owner@nearnest.in",
            "owner_upi": "sunitahostel.ranchi@okicici",
            "payment_instructions": "Message warden on WhatsApp to confirm room type, then send 50% advance via UPI and enter the 12-digit UTR below.",
            "is_verified": 1,
            "views_count": 64,
            "available_slots": 3,
            "video_tour_url": "",
            "latitude": 23.3728,
            "longitude": 85.3315,
            "amenities": json.dumps(["High-Speed Wi-Fi", "24x7 CCTV", "RO Drinking Water", "Female Warden", "Power Backup"]),
            "whats_included": "Bed with Mattress, Study Table & Chair, Almirah, Breakfast + Lunch + Dinner, Electricity Included",
            "photos": json.dumps([
                "https://images.unsplash.com/photo-1555854877-bab0e564b8d5?w=800",
                "https://images.unsplash.com/photo-1522771739844-6a9f6d5f14af?w=800",
            ]),
            "description": "Safe, hygienic, and centrally located girls hostel near coaching centers and colleges.",
        },
        {
            "title": "IronPulse 24x7 Unisex Gym & Fitness Studio",
            "category": "Gym & Fitness",
            "state": "Delhi",
            "city": "New Delhi",
            "locality": "Rajouri Garden",
            "full_address": "2nd Floor, Main Market Block J, Rajouri Garden, New Delhi 110027",
            "price": 1500,
            "price_unit": "per month",
            "deposit": 0,
            "allow_discount": 1,
            "discount_percent": 20,
            "online_delivery": 0,
            "weekly_menu": json.dumps({}),
            "sunday_special": "",
            "extra_details": "5:30 AM - 10:30 PM | 1-Day Free Trial Pass Available",
            "variants": json.dumps([
                {"name": "1-Month Membership", "price": 1500},
                {"name": "3-Month Transformation Pack", "price": 3900},
                {"name": "6-Month Pro Pack", "price": 6800},
                {"name": "1-Day Free Trial Pass", "price": 0},
            ]),
            "owner_name": "Coach Vikramjeet",
            "owner_phone": "+919811200012",
            "owner_email": "gym@nearnest.in",
            "owner_upi": "ironpulsegym@okhdfcbank",
            "payment_instructions": "Book a free 1-day trial first or pay 50% advance via UPI to lock the 20% discount.",
            "is_verified": 1,
            "views_count": 39,
            "available_slots": 18,
            "video_tour_url": "",
            "latitude": 28.6492,
            "longitude": 77.1225,
            "amenities": json.dumps(["Imported Cardio & Weights", "Certified Trainers", "Steam Bath", "Locker Room", "AC Floor"]),
            "whats_included": "Full Gym Access, Free BMI & Diet Chart, 3 Personal Training Intro Sessions",
            "photos": json.dumps(["https://images.unsplash.com/photo-1534438327276-14e5300c3a48?w=800"]),
            "description": "Modern fitness club with CrossFit, Zumba, and strength training zones.",
        },
        {
            "title": "Homestyle Fresh Tiffin & Mess Service",
            "category": "Tiffin & Mess",
            "state": "Jharkhand",
            "city": "Ranchi",
            "locality": "Lalpur",
            "full_address": "Opposite Hariom Tower, Circular Road, Lalpur, Ranchi, Jharkhand 834001",
            "price": 2800,
            "price_unit": "per month",
            "deposit": 0,
            "allow_discount": 1,
            "discount_percent": 10,
            "online_delivery": 1,
            "weekly_menu": json.dumps(DEFAULT_WEEKLY_MENU),
            "sunday_special": "Special Veg/Chicken Biryani, Paneer Butter Masala, Boondi Raita & Rasgulla",
            "extra_details": "Lunch: 12:30 PM | Dinner: 8:00 PM | ₹90 Trial Tiffin Available",
            "variants": json.dumps([
                {"name": "Lunch + Dinner (Monthly)", "price": 2800},
                {"name": "Only Lunch (Monthly)", "price": 1600},
                {"name": "Only Dinner (Monthly)", "price": 1600},
                {"name": "1-Time Trial Meal", "price": 90},
            ]),
            "owner_name": "Sunita Devi",
            "owner_phone": "+919835100001",
            "owner_email": "owner@nearnest.in",
            "owner_upi": "sunitatiffin.rnc@okicici",
            "payment_instructions": "Confirm delivery address & Veg/Non-Veg preference on WhatsApp. Start with a ₹90 Trial Meal or pay 50% monthly advance.",
            "is_verified": 1,
            "views_count": 52,
            "available_slots": 15,
            "video_tour_url": "",
            "latitude": 23.3715,
            "longitude": 85.3328,
            "amenities": json.dumps(["Doorstep Tiffin Delivery", "Pure Veg & Non-Veg Options", "Sunday Special Feast", "RO Water Cooking"]),
            "whats_included": "4 Butter Roti, Dal Fry, Rice, Seasonal Sabzi, Salad & Sunday Special Dessert",
            "photos": json.dumps(["https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=800"]),
            "description": "Hygienic homestyle monthly tiffin delivery for students and working professionals.",
        },
        {
            "title": "Silicon Valley Luxury 2 BHK Flat",
            "category": "Flat",
            "state": "Karnataka",
            "city": "Bengaluru",
            "locality": "Koramangala",
            "full_address": "4th Block, Near Sony World Signal, Koramangala, Bengaluru, Karnataka 560034",
            "price": 24000,
            "price_unit": "per month",
            "deposit": 48000,
            "allow_discount": 1,
            "discount_percent": 5,
            "online_delivery": 0,
            "weekly_menu": json.dumps({}),
            "sunday_special": "",
            "extra_details": "2 BHK Semi-Furnished | Bachelors & Families Welcome",
            "variants": json.dumps([
                {"name": "2 BHK Semi-Furnished", "price": 24000},
                {"name": "2 BHK Fully Furnished", "price": 29500},
            ]),
            "owner_name": "Karthik Nair",
            "owner_phone": "+919845300003",
            "owner_email": "karthik.estates.blr@gmail.com",
            "owner_upi": "karthikestates@okaxis",
            "payment_instructions": "Call or WhatsApp owner to schedule a visit first. Send token advance via UPI only after confirming move-in dates.",
            "is_verified": 1,
            "views_count": 31,
            "available_slots": 2,
            "video_tour_url": "",
            "latitude": 12.9352,
            "longitude": 77.6245,
            "amenities": json.dumps(["Gated Society", "Lift", "Covered Car Parking", "24x7 Security", "Gym Access"]),
            "whats_included": "2 Bedrooms with Wardrobes, Modular Kitchen with Chimney, Sofa Set, Geysers, Maintenance Included",
            "photos": json.dumps([
                "https://images.unsplash.com/photo-1502672260266-1c1ef2d93688?w=800",
                "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?w=800",
            ]),
            "description": "Ready-to-move semi-furnished 2 BHK flat for working professionals and families.",
        },
        {
            "title": "RideEasy Scooter & Bike Rentals",
            "category": "Bike & Scooty Rental",
            "state": "Punjab",
            "city": "Jalandhar",
            "locality": "Model Town",
            "full_address": "Near LPU Highway & Model Town Market, Jalandhar, Punjab 144003",
            "price": 400,
            "price_unit": "per day",
            "deposit": 1000,
            "allow_discount": 1,
            "discount_percent": 15,
            "online_delivery": 1,
            "weekly_menu": json.dumps({}),
            "sunday_special": "",
            "extra_details": "Original Driving License + Aadhaar Required | 200 km/day limit | 2 Free Helmets",
            "variants": json.dumps([
                {"name": "Honda Activa / Jupiter (Daily)", "price": 400},
                {"name": "Royal Enfield Classic 350 (Daily)", "price": 950},
                {"name": "Monthly Scooter Student Pass", "price": 4500},
            ]),
            "owner_name": "Gurpreet Singh",
            "owner_phone": "+919815500021",
            "owner_email": "rideeasy.jal@gmail.com",
            "owner_upi": "rideeasy.jal@oksbi",
            "payment_instructions": "WhatsApp your DL photo to check scooter availability. Pay 50% rental advance via UPI; ₹1,000 refundable deposit at handover.",
            "is_verified": 1,
            "views_count": 43,
            "available_slots": 6,
            "video_tour_url": "",
            "latitude": 31.3095,
            "longitude": 75.5792,
            "amenities": json.dumps(["Activa & Royal Enfield", "Doorstep Bike Delivery", "2 Free Helmets", "Zero Hidden Charges"]),
            "whats_included": "Well-Maintained Scooter/Bike, 2 ISI Helmets, Free Doorstep Pick-up & Drop",
            "photos": json.dumps(["https://images.unsplash.com/photo-1558981806-ec527fa84c39?w=800"]),
            "description": "Easy daily and monthly scooter and motorcycle rentals for students and travelers.",
        },
        {
            "title": "FixFast Electrician, Plumber & AC Repair",
            "category": "Home Repair",
            "state": "Delhi",
            "city": "New Delhi",
            "locality": "Mukherjee Nagar",
            "full_address": "Shop 12, Main Market, Mukherjee Nagar, New Delhi 110009",
            "price": 250,
            "price_unit": "per visit",
            "deposit": 0,
            "allow_discount": 0,
            "discount_percent": 0,
            "online_delivery": 1,
            "weekly_menu": json.dumps({}),
            "sunday_special": "",
            "extra_details": "45-Min Doorstep Arrival | 30-Day Repair Warranty",
            "variants": json.dumps([
                {"name": "Electrician / Plumber Visit", "price": 250},
                {"name": "AC Jet Service & Gas Check", "price": 599},
                {"name": "Geyser / RO Repair", "price": 450},
            ]),
            "owner_name": "Mukesh Verma",
            "owner_phone": "+919811200022",
            "owner_email": "fixfast.delhi@gmail.com",
            "owner_upi": "fixfast.mukesh@okicici",
            "payment_instructions": "Call or WhatsApp to describe the repair job. Pay ₹125 visit advance via UPI or pay after completion.",
            "is_verified": 1,
            "views_count": 27,
            "available_slots": 8,
            "video_tour_url": "",
            "latitude": 28.7041,
            "longitude": 77.2111,
            "amenities": json.dumps(["45-Min Doorstep Arrival", "Fan/Wiring/Tap/AC Repair", "30-Day Warranty", "Verified Technicians"]),
            "whats_included": "On-Site Inspection, Minor Wiring & Tap Fix, Transparent Spare Parts Billing",
            "photos": json.dumps(["https://images.unsplash.com/photo-1581578731548-c64695cc6952?w=800"]),
            "description": "Trusted local electricians, plumbers, and AC mechanics for rooms, flats, and hostels.",
        },
        {
            "title": "PureDrop 20L RO Water Jar & Gas Supply",
            "category": "Water Jar & Gas",
            "state": "Karnataka",
            "city": "Bengaluru",
            "locality": "Koramangala",
            "full_address": "6th Block, Near Forum Mall, Koramangala, Bengaluru, Karnataka 560095",
            "price": 45,
            "price_unit": "per jar",
            "deposit": 150,
            "allow_discount": 1,
            "discount_percent": 10,
            "online_delivery": 1,
            "weekly_menu": json.dumps({}),
            "sunday_special": "",
            "extra_details": "20-Min Express Delivery to Room or Flat Floor",
            "variants": json.dumps([
                {"name": "Single 20L Chilled RO Jar", "price": 45},
                {"name": "Monthly 15 Jars Subscription", "price": 600},
                {"name": "5kg Gas Cylinder Refill", "price": 580},
            ]),
            "owner_name": "Raju Suppliers",
            "owner_phone": "+919845300023",
            "owner_email": "puredrop.blr@gmail.com",
            "owner_upi": "puredrop.blr@okhdfcbank",
            "payment_instructions": "WhatsApp your room/floor number for 20-min delivery. Pay via UPI on delivery or monthly card.",
            "is_verified": 1,
            "views_count": 19,
            "available_slots": 45,
            "video_tour_url": "",
            "latitude": 12.9352,
            "longitude": 77.6245,
            "amenities": json.dumps(["20-Min Doorstep Delivery", "Chilled RO Water", "5kg & 14kg Gas Cylinders", "Monthly Billing"]),
            "whats_included": "Sealed BIS-Certified 20L RO Water Jar delivered directly to your door",
            "photos": json.dumps(["https://images.unsplash.com/photo-1523362628745-0c100150b504?w=800"]),
            "description": "Fast daily drinking water jar and cooking gas cylinder delivery.",
        },
        {
            "title": "SafeMove Student & Flat Shifting Tempo",
            "category": "Shifting & Packers",
            "state": "Maharashtra",
            "city": "Pune",
            "locality": "Hinjewadi",
            "full_address": "Phase 1 Main Chowk, Hinjewadi, Pune, Maharashtra 411057",
            "price": 1200,
            "price_unit": "local shifting",
            "deposit": 0,
            "allow_discount": 1,
            "discount_percent": 10,
            "online_delivery": 1,
            "weekly_menu": json.dumps({}),
            "sunday_special": "",
            "extra_details": "Tata Ace / Pickup | Up to 15 km Local Shifting",
            "variants": json.dumps([
                {"name": "Hostel / Room Shift (1 Helper)", "price": 650},
                {"name": "1-2 BHK Shift (Mini Tempo + 2 Helpers)", "price": 1200},
                {"name": "Full Flat Shift + Packing Cartons", "price": 2400},
            ]),
            "owner_name": "Santosh Logistics",
            "owner_phone": "+919822400024",
            "owner_email": "safemove.pune@gmail.com",
            "owner_upi": "safemove.pune@okaxis",
            "payment_instructions": "Share pick-up & drop points on WhatsApp first. Pay 50% booking advance via UPI; balance after unloading.",
            "is_verified": 1,
            "views_count": 35,
            "available_slots": 4,
            "video_tour_url": "",
            "latitude": 18.5913,
            "longitude": 73.7389,
            "amenities": json.dumps(["Tata Ace / Mini Tempo", "2 Trained Helpers", "Door-to-Door Shifting", "Carton Boxes"]),
            "whats_included": "Complete Loading, Transport up to 15 km, and Unloading for Hostel/PG/Flat Shifting",
            "photos": json.dumps(["https://images.unsplash.com/photo-1600518464441-9154a4dea21b?w=800"]),
            "description": "Affordable and damage-free room, PG, and apartment shifting service with helpers.",
        },
    ]

    with get_connection() as conn:
        for item in pan_india_listings:
            cursor = conn.execute(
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
                    item["title"],
                    item["category"],
                    item["state"],
                    item["city"],
                    item["locality"],
                    item["full_address"],
                    item["price"],
                    item["price_unit"],
                    item["deposit"],
                    item["allow_discount"],
                    item["discount_percent"],
                    item["online_delivery"],
                    item["weekly_menu"],
                    item["sunday_special"],
                    item["extra_details"],
                    item["variants"],
                    item["owner_name"],
                    item["owner_phone"],
                    item["owner_email"],
                    item["owner_upi"],
                    item["payment_instructions"],
                    item["is_verified"],
                    item["views_count"],
                    item["available_slots"],
                    item["video_tour_url"],
                    item["latitude"],
                    item["longitude"],
                    item["amenities"],
                    item["whats_included"],
                    item["photos"],
                    item["description"],
                ),
            )
            listing_id = cursor.lastrowid
            conn.execute(
                "INSERT INTO reviews (listing_id, user_name, rating, comment) VALUES (?, ?, ?, ?)",
                (listing_id, "Priya Verma", 5, "Very clean, reliable, and responsive service. Everything listed was provided on time."),
            )
            if item["category"] in ["Flat", "Room", "PG", "Boys Hostel", "Girls Hostel"]:
                conn.execute(
                    """
                    INSERT INTO roommates (listing_id, listing_title, city, seeker_name, seeker_phone, occupation, budget_share, preferences)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        listing_id,
                        item["title"],
                        item["city"],
                        "Aarav / Sneha (Verified Member)",
                        "+919876543210",
                        "B.Tech / IT Professional",
                        item["price"] // 2,
                        "Non-smoker, tidy habits, peaceful study and work environment",
                    ),
                )
        conn.commit()


def add_listing(data: Dict) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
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
                data["title"],
                data["category"],
                data["state"],
                data["city"],
                data["locality"],
                data["full_address"],
                data["price"],
                data["price_unit"],
                data["deposit"],
                int(data["allow_discount"]),
                int(data["discount_percent"]),
                int(data["online_delivery"]),
                json.dumps(data.get("weekly_menu", {})),
                data.get("sunday_special", ""),
                data.get("extra_details", ""),
                json.dumps(data.get("variants", [])),
                data["owner_name"],
                data["owner_phone"],
                data["owner_email"],
                data.get("owner_upi", ""),
                data.get("payment_instructions", ""),
                int(data.get("available_slots", 5)),
                data.get("video_tour_url", ""),
                float(data["latitude"]),
                float(data["longitude"]),
                json.dumps(data["amenities"]),
                data["whats_included"],
                json.dumps(data["photos"]),
                data["description"],
            ),
        )
        conn.commit()
        return cursor.lastrowid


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
        conn.execute(
            "UPDATE listings SET available_slots = ?, status = ? WHERE id = ?",
            (new_slots, new_status, listing_id),
        )
        conn.commit()


def update_listing_owner_controls(
    listing_id: int,
    new_status: str,
    new_price: int,
    allow_discount: bool,
    discount_percent: int,
    online_delivery: bool,
    sunday_special: str = "",
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    full_address: Optional[str] = None,
    owner_upi: Optional[str] = None,
    payment_instructions: Optional[str] = None,
    variants: Optional[List[Dict]] = None,
    available_slots: Optional[int] = None,
    video_tour_url: Optional[str] = None,
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE listings
            SET status = ?, price = ?, allow_discount = ?, discount_percent = ?,
                online_delivery = ?, sunday_special = ?,
                latitude = COALESCE(?, latitude), longitude = COALESCE(?, longitude),
                full_address = COALESCE(?, full_address),
                owner_upi = COALESCE(?, owner_upi),
                payment_instructions = COALESCE(?, payment_instructions),
                variants = COALESCE(?, variants),
                available_slots = COALESCE(?, available_slots),
                video_tour_url = COALESCE(?, video_tour_url)
            WHERE id = ?
            """,
            (
                new_status,
                new_price,
                1 if allow_discount else 0,
                discount_percent if allow_discount else 0,
                1 if online_delivery else 0,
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


def calculate_booking_discount(
    base_total: int, item: Dict, promo_code: str, redeem_10k_coins: bool = False, redeem_coins: bool = False
) -> tuple[int, str, int]:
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
    elif redeem_coins:
        rem_before = max(0, base_total - total_disc)
        coin_disc = min(rem_before, 50)
        if coin_disc > 0:
            total_disc += coin_disc
            coins_used = 100
            labels.append("100 Coins (-₹50)")

    return min(base_total, total_disc), " + ".join(labels), coins_used


def create_booking(booking_data: Dict, owner_email: str = "", owner_name: str = "") -> str:
    booking_ref = f"NN-{uuid.uuid4().hex[:6].upper()}"
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO bookings (
                booking_ref, listing_id, listing_title, city, selected_variant,
                customer_name, customer_phone, customer_email,
                customer_id_proof, checkin_date, guests_count, promo_used, discount_amount, coins_redeemed,
                payment_plan, total_amount, paid_amount, remaining_amount, payment_method,
                utr_number, payment_screenshot, booking_status, special_requests
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                booking_ref,
                booking_data["listing_id"],
                booking_data["listing_title"],
                booking_data["city"],
                booking_data.get("selected_variant", "Standard Plan"),
                booking_data["customer_name"],
                booking_data["customer_phone"],
                booking_data["customer_email"],
                booking_data["customer_id_proof"],
                booking_data["checkin_date"],
                booking_data["guests_count"],
                booking_data["promo_used"],
                booking_data["discount_amount"],
                booking_data.get("coins_redeemed", 0),
                booking_data["payment_plan"],
                booking_data["total_amount"],
                booking_data["paid_amount"],
                booking_data["remaining_amount"],
                booking_data["payment_method"],
                booking_data.get("utr_number", ""),
                booking_data.get("payment_screenshot", ""),
                booking_data.get("booking_status", "Pending Verification"),
                booking_data["special_requests"],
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
                FROM bookings b
                LEFT JOIN listings l ON b.listing_id = l.id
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
            FROM bookings b
            INNER JOIN listings l ON b.listing_id = l.id
            WHERE LOWER(l.owner_email) = ?
            ORDER BY b.id DESC
            """,
            (owner_email.strip().lower(),),
        ).fetchall()
        return [dict(r) for r in rows]


def get_owner_visits(owner_email: str) -> List[Dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT v.*
            FROM visits v
            INNER JOIN listings l ON v.listing_id = l.id
            WHERE LOWER(l.owner_email) = ?
            ORDER BY v.id DESC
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
                visit_ref,
                visit_data["listing_id"],
                visit_data["listing_title"],
                visit_data["city"],
                visit_data["visitor_name"],
                visit_data["visitor_phone"],
                visit_data["visit_type"],
                visit_data["visit_date"],
                visit_data["visit_slot"],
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
                data["listing_id"],
                data["listing_title"],
                data["city"],
                data["seeker_name"],
                data["seeker_phone"],
                data["occupation"],
                data["budget_share"],
                data["preferences"],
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
    encoded = urllib.parse.quote(upi_uri)
    return f"https://api.qrserver.com/v1/create-qr-code/?size=210x210&data={encoded}"


def generate_receipt_text(bk: Dict) -> str:
    return (
        f"====================================================\n"
        f"NEARNEST OFFICIAL BOOKING RECEIPT\n"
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
        f"Support: WhatsApp {SUPPORT_WHATSAPP_NUMBER} | Email {SUPPORT_EMAIL}\n"
    )


def get_reviews(listing_id: int) -> List[Dict]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM reviews WHERE listing_id = ? ORDER BY id DESC", (listing_id,)).fetchall()
        return [dict(r) for r in rows]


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
    budget_limit = None
    nums = [int(n) for n in re.findall(r"\b\d{3,6}\b", q_low)]
    if nums:
        budget_limit = max(nums)

    scored = []
    for item in listings:
        score = 0
        blob = f"{item['title']} {item['category']} {item['city']} {item['locality']} {item['whats_included']} {item['description']}".lower()
        for word in re.findall(r"[a-z]{3,}", q_low):
            if word in blob:
                score += 2
        if location_hint.strip() and location_hint.strip().lower() in blob:
            score += 5
        if budget_limit and item["price"] <= budget_limit:
            score += 3
        if item.get("is_verified"):
            score += 1
        scored.append((score, item))

    scored.sort(key=lambda x: x[0], reverse=True)
    top_items = [x[1] for x in scored[:6]] if scored else listings[:4]
    summary = f"Found {len(top_items)} verified matches" + (f" near '{location_hint}'" if location_hint.strip() else "") + "."
    return summary, top_items


def fetch_from_google_places(api_key: str, state: str, city: str, category: str) -> int:
    url = "https://maps.googleapis.com/maps/api/place/textsearch/json"
    params = {"query": f"{category} in {city}, {state}, India", "key": api_key}
    data = requests.get(url, params=params, timeout=15).json()
    if data.get("status") != "OK":
        raise ValueError(f"Google API Error: {data.get('status')} - {data.get('error_message', '')}")
    tpl = CATEGORY_TEMPLATES.get(category, CATEGORY_TEMPLATES["Room"])
    count = 0
    for place in data.get("results", [])[:8]:
        name = place.get("name", "Verified Place")
        addr = place.get("formatted_address", f"{city}, {state}")
        loc = place.get("geometry", {}).get("location", {})
        photos = []
        if place.get("photos"):
            ref = place["photos"][0].get("photo_reference")
            if ref:
                photos.append(f"https://maps.googleapis.com/maps/api/place/photo?maxwidth=800&photoreference={ref}&key={api_key}")
        if not photos:
            photos.append("https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?w=800")
        add_listing(
            {
                "title": name,
                "category": category,
                "state": state,
                "city": city,
                "locality": addr.split(",")[0],
                "full_address": addr,
                "price": tpl["price"],
                "price_unit": tpl["unit"],
                "deposit": tpl["deposit"],
                "allow_discount": 1,
                "discount_percent": 10,
                "online_delivery": int(tpl["delivery"]),
                "available_slots": tpl["slots"],
                "variants": parse_variants_text(tpl["variants_default"]),
                "owner_name": "Front Desk / Manager",
                "owner_phone": "+919800000000",
                "owner_email": "partner@nearnest.in",
                "owner_upi": PLATFORM_UPI_ID,
                "payment_instructions": tpl["pay_note"],
                "latitude": loc.get("lat", 31.2536),
                "longitude": loc.get("lng", 75.7037),
                "amenities": [x.strip() for x in tpl["amenities"].split(",")],
                "whats_included": tpl["included"],
                "photos": photos,
                "description": f"Imported local listing in {city}, {state}.",
            }
        )
        count += 1
    return count


# ==================== INITIALIZE DB & STATE ====================
init_db()

defaults = {
    "welcome_dismissed": False,
    "pending_otp": None,
    "pending_otp_email": "",
    "reset_otp": None,
    "reset_email": "",
    "incoming_ref": "",
    "biz_lat": 31.253600,
    "biz_lng": 75.703700,
    "ai_preset_query": "",
    "viewed_ids": set(),
    "just_created_name": "",
    "just_created_role": "",
    "qf_offers": False,
    "qf_under5k": False,
    "qf_delivery": False,
    "qf_verified": False,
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
if qf_toggle == "off":
    st.session_state.qf_offers = not st.session_state.qf_offers
elif qf_toggle == "u5k":
    st.session_state.qf_under5k = not st.session_state.qf_under5k
elif qf_toggle == "del":
    st.session_state.qf_delivery = not st.session_state.qf_delivery
elif qf_toggle == "ver":
    st.session_state.qf_verified = not st.session_state.qf_verified

qf_offers = st.session_state.qf_offers
qf_under5k = st.session_state.qf_under5k
qf_delivery = st.session_state.qf_delivery
qf_verified = st.session_state.qf_verified

selected_cat = qp.get("cat", "All Categories")
if selected_cat not in CATEGORIES:
    selected_cat = "All Categories"

sub_tab = qp.get("sub", "")
checkout_id_str = qp.get("id", "")
session_token = qp.get("s", "")
curr_user = get_user_by_token(session_token) if session_token else None

user_key = curr_user["email"] if curr_user else "guest"
wishlist_ids = get_wishlist_ids(user_key)
wish_count = len(wishlist_ids)
coins_display = curr_user["reward_coins"] if curr_user else 100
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
    if not session_token and st.session_state.get("incoming_ref"):
        params["ref"] = st.session_state.incoming_ref

    if extra:
        params.update(extra)
    return "?" + urllib.parse.urlencode(params)


def toggle_filter_url(fk: str) -> str:
    return make_url("home", cat=selected_cat, extra={"qf": fk})


# ==================== POLISHED NATIVE APP CSS ====================
st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        #MainMenu {visibility: hidden;}
        header[data-testid="stHeader"] {background: transparent; height: 0;}
        .stAppDeployButton {display: none;}
        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background-color: #F6F8FC !important;
            color: #0F172A !important;
        }
        .block-container {
            padding-top: 0.65rem !important;
            padding-bottom: 5.5rem !important;
            max-width: 1020px !important;
        }

        /* Keep Streamlit Cloud floating badge above bottom navigation bar */
        footer,
        [data-testid="stFooter"],
        [data-testid="stStatusWidget"],
        [data-testid="manage-app-button"],
        [class*="viewerBadge"],
        a[href*="streamlit.io"] {
            bottom: 74px !important;
            right: 8px !important;
            transform: scale(0.78);
            z-index: 999990 !important;
        }

        /* Readable Alert Boxes & Expander Headers on Dark-Mode Phones */
        [data-testid="stAlert"], [data-testid="stAlert"] > div {
            background-color: #FEF3C7 !important;
            border: 1.5px solid #F59E0B !important;
            border-radius: 12px !important;
        }
        [data-testid="stAlert"] p, [data-testid="stAlert"] div {
            color: #78350F !important;
            font-weight: 700 !important;
        }
        [data-testid="stExpander"] details summary {
            background-color: #F8FAFC !important;
            color: #0F172A !important;
            border-radius: 10px !important;
        }
        [data-baseweb="input"] button {
            background-color: #F1F5F9 !important;
            color: #0F172A !important;
        }

        /* Top Header Bar */
        .nn-header {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 16px;
            padding: 10px 14px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 10px;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
        }
        .nn-header-left { display: flex; align-items: center; gap: 10px; }
        .nn-avatar-top {
            width: 38px; height: 38px; border-radius: 50%; object-fit: cover;
            border: 2px solid #FBBF24;
        }
        .nn-brand { font-size: 1.15rem; font-weight: 800; color: #0F172A !important; line-height: 1.1; }
        .nn-brand span { color: #D97706 !important; }
        .nn-subloc { font-size: 11.5px; color: #64748B !important; font-weight: 600; margin-top: 2px; }
        .nn-header-actions { display: flex; align-items: center; gap: 7px; }
        .nn-icon-btn {
            background: #F1F5F9; color: #0F172A !important; text-decoration: none !important;
            padding: 6px 11px; border-radius: 999px; font-size: 12px; font-weight: 700;
            border: 1px solid #E2E8F0;
        }
        .nn-icon-btn-dark {
            background: #0F172A; color: #FFFFFF !important; text-decoration: none !important;
            padding: 7px 14px; border-radius: 999px; font-size: 12px; font-weight: 700;
        }

        /* Hero Banner */
        .nn-hero {
            background: linear-gradient(135deg, #0F172A 0%, #1E293B 65%, #334155 100%);
            border-radius: 18px;
            padding: 18px 18px;
            margin-bottom: 12px;
            color: #FFFFFF !important;
            border: 1px solid rgba(251, 191, 36, 0.35);
        }
        .nn-hero-kicker {
            display: inline-block; background: rgba(251, 191, 36, 0.16); color: #FBBF24 !important;
            font-size: 10.5px; font-weight: 800; padding: 3px 9px; border-radius: 999px; letter-spacing: 0.4px;
        }
        .nn-hero-title { font-size: 1.32rem; font-weight: 800; color: #FFFFFF !important; margin: 6px 0 4px; }
        .nn-hero-sub { font-size: 12.5px; color: #CBD5E1 !important; line-height: 1.45; margin-bottom: 12px; }
        .nn-hero-btns { display: flex; gap: 8px; flex-wrap: wrap; }
        .nn-hero-btn-gold {
            background: #FBBF24; color: #0F172A !important; text-decoration: none !important;
            font-weight: 800; font-size: 12.5px; padding: 9px 15px; border-radius: 10px;
        }
        .nn-hero-btn-ghost {
            background: rgba(255,255,255,0.1); color: #FFFFFF !important; text-decoration: none !important;
            font-weight: 700; font-size: 12.5px; padding: 9px 15px; border-radius: 10px;
            border: 1px solid rgba(255,255,255,0.22);
        }

        /* Horizontal Category Circles */
        .nn-cat-scroll {
            display: flex; gap: 10px; overflow-x: auto; padding: 6px 2px 10px;
            scrollbar-width: none;
        }
        .nn-cat-scroll::-webkit-scrollbar { display: none; }
        .nn-cat-item {
            flex: 0 0 auto; text-align: center; text-decoration: none !important;
            width: 66px;
        }
        .nn-cat-circle {
            width: 50px; height: 50px; margin: 0 auto 5px; border-radius: 16px;
            background: #FFFFFF; border: 1.5px solid #E2E8F0;
            display: flex; align-items: center; justify-content: center; font-size: 21px;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
        }
        .nn-cat-item.active .nn-cat-circle {
            background: #0F172A; border-color: #FBBF24;
        }
        .nn-cat-label {
            font-size: 11px; font-weight: 700; color: #334155 !important;
            white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
        }
        .nn-cat-item.active .nn-cat-label { color: #0F172A !important; font-weight: 800; }

        /* 1-Tap Filter Chips */
        .nn-chip-scroll {
            display: flex; gap: 7px; overflow-x: auto; padding-bottom: 8px;
            scrollbar-width: none;
        }
        .nn-chip-scroll::-webkit-scrollbar { display: none; }
        .nn-filter-chip {
            flex: 0 0 auto; text-decoration: none !important; font-size: 12px; font-weight: 700;
            padding: 6px 12px; border-radius: 999px; background: #FFFFFF;
            color: #334155 !important; border: 1px solid #CBD5E1;
        }
        .nn-filter-chip.active {
            background: #0F172A; color: #FBBF24 !important; border-color: #0F172A;
        }

        /* Smart Cards & Coupon Bar */
        .nn-coupon-bar {
            background: linear-gradient(90deg, #FEF3C7, #FDE68A);
            border: 1px solid #F59E0B; border-radius: 12px; padding: 8px 12px;
            display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px;
        }
        .nn-coupon-left { font-size: 12px; color: #78350F !important; font-weight: 600; }
        .nn-coupon-pill {
            background: #0F172A; color: #FBBF24 !important; font-size: 11px; font-weight: 800;
            padding: 3px 9px; border-radius: 7px;
        }
        .nn-smart-card {
            background: #EFF6FF; border: 1px solid #BFDBFE; border-radius: 12px;
            padding: 10px 13px; margin-bottom: 10px;
        }
        .nn-smart-title { font-size: 12.5px; font-weight: 800; color: #1E3A8A !important; }
        .nn-smart-body { font-size: 12px; color: #1E40AF !important; margin-top: 2px; }

        /* Section Header */
        .nn-sec-head {
            display: flex; align-items: center; justify-content: space-between;
            margin: 6px 0 8px;
        }
        .nn-sec-title { font-size: 1.02rem; font-weight: 800; color: #0F172A !important; }
        .nn-sec-count {
            background: #E2E8F0; color: #334155 !important; font-size: 11px; font-weight: 700;
            padding: 3px 9px; border-radius: 999px;
        }

        /* Badges & Listing Cards */
        .badge-navy {
            display: inline-block; background: #0F172A; color: #FFFFFF !important;
            font-size: 11px; font-weight: 700; padding: 3px 9px; border-radius: 7px;
        }
        .badge-gold {
            display: inline-block; background: #FEF3C7; color: #92400E !important;
            font-size: 11px; font-weight: 700; padding: 3px 9px; border-radius: 7px;
            border: 1px solid #FDE68A;
        }
        .badge-disc {
            display: inline-block; background: #DCFCE7; color: #166534 !important;
            font-size: 11px; font-weight: 800; padding: 3px 9px; border-radius: 7px;
        }
        .badge-avail {
            display: inline-block; background: #DCFCE7; color: #166534 !important;
            font-size: 11px; font-weight: 700; padding: 3px 9px; border-radius: 7px;
        }
        .badge-low {
            display: inline-block; background: #FFEDD5; color: #9A3412 !important;
            font-size: 11px; font-weight: 800; padding: 3px 9px; border-radius: 7px;
        }
        .badge-full {
            display: inline-block; background: #FEE2E2; color: #991B1B !important;
            font-size: 11px; font-weight: 800; padding: 3px 9px; border-radius: 7px;
        }
        .badge-verified {
            display: inline-block; background: #DBEAFE; color: #1E40AF !important;
            font-size: 11px; font-weight: 800; padding: 3px 9px; border-radius: 7px;
        }
        .price-tag { font-size: 1.25rem; font-weight: 800; color: #0F172A !important; margin-top: 4px; }
        .half-pay-badge {
            display: inline-block; background: #F0FDF4; color: #15803D !important;
            border: 1px solid #BBF7D0; font-size: 11.5px; font-weight: 700;
            padding: 2px 8px; border-radius: 6px; margin: 3px 0 6px;
        }
        .included-box {
            background: #F8FAFC; border-left: 3px solid #0F172A; padding: 7px 10px;
            border-radius: 0 8px 8px 0; font-size: 12px; color: #334155 !important; margin-bottom: 8px;
        }
        .sunday-box {
            background: #FFFBEB; border: 1px dashed #F59E0B; padding: 6px 10px;
            border-radius: 8px; font-size: 12px; color: #92400E !important; font-weight: 600; margin-bottom: 8px;
        }
        .nn-checkout-btn {
            display: block; width: 100%; text-align: center; background: #0F172A;
            color: #FFFFFF !important; text-decoration: none !important; font-weight: 700;
            font-size: 13px; padding: 10px 14px; border-radius: 11px;
        }
        .nn-checkout-btn span { color: #FBBF24 !important; }
        .nn-back-btn {
            display: inline-block; background: #FFFFFF; color: #0F172A !important;
            border: 1px solid #CBD5E1; text-decoration: none !important; font-weight: 700;
            font-size: 12.5px; padding: 7px 14px; border-radius: 10px; margin-bottom: 10px;
        }

        /* Categories Tile Grid */
        .nn-cat-grid {
            display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 16px;
        }
        .nn-cat-tile {
            background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px;
            padding: 14px 8px; text-align: center; text-decoration: none !important;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.03);
        }
        .nn-cat-tile-icon { font-size: 24px; margin-bottom: 5px; }
        .nn-cat-tile-name { font-size: 12px; font-weight: 700; color: #0F172A !important; }

        /* Sub-Navigation Pills */
        .nn-subnav {
            display: flex; gap: 7px; overflow-x: auto; padding-bottom: 10px; margin-bottom: 6px;
            scrollbar-width: none;
        }
        .nn-subnav::-webkit-scrollbar { display: none; }
        .nn-sub-pill {
            flex: 0 0 auto; background: #FFFFFF; color: #334155 !important;
            border: 1px solid #CBD5E1; text-decoration: none !important; font-size: 12px;
            font-weight: 700; padding: 7px 13px; border-radius: 999px;
        }
        .nn-sub-pill.active {
            background: #0F172A; color: #FBBF24 !important; border-color: #0F172A;
        }

        /* Stepper & Congrats Card */
        .nn-stepper { display: flex; gap: 6px; margin-bottom: 10px; }
        .nn-step-dot {
            flex: 1; text-align: center; font-size: 11.5px; font-weight: 700;
            padding: 7px 6px; border-radius: 9px; background: #E2E8F0; color: #64748B !important;
        }
        .nn-step-dot.active { background: #0F172A; color: #FBBF24 !important; }
        .nn-step-dot.done { background: #DCFCE7; color: #166534 !important; }

        .nn-congrats-card {
            background: linear-gradient(135deg, #0F172A, #1E293B); color: #FFFFFF !important;
            border: 1.5px solid #FBBF24; border-radius: 18px; padding: 18px; margin-bottom: 14px;
        }
        .nn-congrats-badge {
            display: inline-block; background: #FBBF24; color: #0F172A !important;
            font-size: 10.5px; font-weight: 800; padding: 3px 10px; border-radius: 999px;
        }
        .nn-congrats-title { font-size: 1.25rem; font-weight: 800; color: #FFFFFF !important; margin: 8px 0 4px; }
        .nn-congrats-cta {
            display: inline-block; margin-top: 8px; background: #FBBF24; color: #0F172A !important;
            text-decoration: none !important; font-weight: 800; font-size: 12.5px;
            padding: 9px 16px; border-radius: 10px;
        }

        /* Checkout, Owner & Support Cards */
        .owner-card {
            background: #0F172A; color: #FFFFFF !important; padding: 14px; border-radius: 14px;
        }
        .owner-card a { color: #FBBF24 !important; text-decoration: none; font-weight: 700; }
        .dp-avatar-sm {
            width: 42px; height: 42px; border-radius: 50%; object-fit: cover;
            border: 2px solid #FBBF24; margin-right: 10px;
        }
        .dp-studio-preview {
            width: 88px; height: 88px; border-radius: 50%; object-fit: cover;
            border: 3px solid #0F172A;
        }
        .pay-guide-box {
            background: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 12px;
            padding: 12px; margin-bottom: 8px;
        }
        .pay-guide-title { font-size: 13.5px; font-weight: 800; color: #0F172A !important; margin-bottom: 6px; }
        .pay-upi-chip {
            display: inline-block; background: #0F172A; color: #FBBF24 !important;
            font-weight: 800; font-size: 12.5px; padding: 4px 10px; border-radius: 7px; margin: 4px 0;
        }
        .nn-wa-slip-btn {
            display: block; text-align: center; background: #16A34A; color: #FFFFFF !important;
            text-decoration: none !important; font-weight: 800; font-size: 13.5px;
            padding: 12px; border-radius: 12px; margin-top: 8px;
        }
        .nn-step-card {
            background: #FFFFFF; border: 1px solid #E2E8F0; border-left: 4px solid #0F172A;
            padding: 11px 13px; border-radius: 10px; font-size: 13px; margin-bottom: 8px;
        }
        .nn-warn-card {
            background: #FEF2F2; border: 1px solid #FECACA; padding: 13px;
            border-radius: 12px; font-size: 12.5px; color: #7F1D1D !important; line-height: 1.55;
        }
        .nn-owner-support-card {
            background: #0F172A; color: #FFFFFF !important; padding: 15px;
            border-radius: 14px; border: 1px solid #FBBF24; margin-bottom: 10px;
        }
        .nn-owner-support-card a { color: #FBBF24 !important; font-weight: 700; text-decoration: none; }

        /* Coins Wallet Card */
        .nn-coins-card {
            background: #FFFBEB; border: 1.5px solid #F59E0B; border-radius: 14px;
            padding: 12px 14px; margin-bottom: 12px;
        }
        .nn-coins-bar-bg {
            width: 100%; height: 9px; background: #FDE68A; border-radius: 999px;
            overflow: hidden; margin: 8px 0;
        }
        .nn-coins-bar-fill { height: 100%; background: #0F172A; border-radius: 999px; }
        .nn-coupon-unlocked {
            display: inline-block; background: #166534; color: #FFFFFF !important;
            font-size: 11.5px; font-weight: 800; padding: 4px 10px; border-radius: 8px;
        }

        /* Fixed Bottom Navigation Bar (6 Clean Mobile Items) */
        .nn-bottom-nav {
            position: fixed; bottom: 0; left: 0; right: 0; height: 62px;
            background: #FFFFFF; border-top: 1px solid #E2E8F0;
            display: grid; grid-template-columns: repeat(6, 1fr);
            align-items: center; z-index: 999999;
            box-shadow: 0 -2px 10px rgba(15, 23, 42, 0.06);
        }
        .nn-nav-item {
            display: flex; flex-direction: column; align-items: center; justify-content: center;
            text-decoration: none !important; color: #64748B !important;
            font-size: 10px; font-weight: 700; gap: 2px;
        }
        .nn-nav-item span:first-child { font-size: 17px; line-height: 1; }
        .nn-nav-item.active { color: #0F172A !important; font-weight: 800; }
        .nn-nav-item.active span:first-child {
            background: #FEF3C7; padding: 3px 10px; border-radius: 999px;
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
            <a href="{make_url('refer')}" target="_self" class="nn-icon-btn">🎁 Refer</a>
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
            f"(+1,500/Refer • +50/Booking • +25/Review)</div>"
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


def render_need_feature_panel(cat: str) -> None:
    if cat == "All Categories":
        st.markdown(
            f"""
            <div class="nn-coupon-bar">
                <div class="nn-coupon-left">🎁 Refer a friend & get <b>1,500 Coins</b> • Collect <b>{COINS_REWARD_TARGET:,} Coins</b> → <b>{COINS_REWARD_DISCOUNT_PCT}% OFF</b></div>
                <a href="{make_url('refer')}" target="_self" class="nn-coupon-pill" style="text-decoration:none;">REFER →</a>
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
            strike_html = (
                f"<span style='text-decoration:line-through; color:#94A3B8 !important; font-size:14px;'>₹{item['price']:,}</span> "
                if (allow_disc and disc_pct > 0)
                else ""
            )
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

    variants = item.get("variants") or []
    if not variants:
        variants = [{"name": f"Standard ({item['price_unit']})", "price": int(item["price"])}]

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
        chosen_v_idx = st.selectbox(
            "Select Plan / Room / Package",
            options=list(range(len(variants))),
            format_func=lambda i: variant_labels[i],
            key=f"var_sel_{item['id']}",
        )
        selected_variant_obj = variants[chosen_v_idx]
        active_base_price = int(selected_variant_obj["price"])
        active_variant_name = selected_variant_obj["name"]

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
                f"Price: ₹{effective_unit_price:,} ({active_variant_name})\n"
                f"Explore more on NearNest 👉 https://nearnest-web.vercel.app/"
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
            with st.expander("🍱 Weekly Menu (Mon–Sat) & Sunday Special", expanded=False):
                menu_df = pd.DataFrame([{"Day": k, "Menu": v} for k, v in item["weekly_menu"].items()])
                if item.get("sunday_special"):
                    menu_df = pd.concat([menu_df, pd.DataFrame([{"Day": "🌟 Sunday Special", "Menu": item["sunday_special"]}])], ignore_index=True)
                st.table(menu_df.set_index("Day"))

        with st.container(border=True):
            st.markdown("#### Owner Contact & Google Maps Directions")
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
                wa_msg = urllib.parse.quote(
                    f"Hello {item['owner_name']}, I am viewing '{item['title']}' ({active_variant_name}) on NearNest. Please confirm availability."
                )
                st.link_button("💬 WhatsApp Owner", f"https://wa.me/{clean_phone}?text={wa_msg}", use_container_width=True)
                st.link_button(
                    "🧭 Directions on Google Maps",
                    f"https://www.google.com/maps/search/?api=1&query={item['latitude']},{item['longitude']}",
                    use_container_width=True,
                )
                st.link_button("📞 Call Owner", f"tel:{item['owner_phone']}", use_container_width=True)

        reviews = get_reviews(item["id"])
        avg_rating = round(sum(r["rating"] for r in reviews) / len(reviews), 1) if reviews else 0.0
        with st.expander(f"⭐ Reviews & Ratings ({len(reviews)} • ★ {avg_rating}/5)"):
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
                        st.success("Review added!")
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
                has_10k = bool(curr_user and curr_user.get("reward_coins", 0) >= COINS_REWARD_TARGET and active_base_price >= 100)
                has_100 = bool(curr_user and curr_user.get("reward_coins", 0) >= 100 and active_base_price >= 100 and not has_10k)
                with st.form(key=f"checkout_booking_form_{item['id']}"):
                    b1, b2 = st.columns(2)
                    c_name = b1.text_input("Full Name *", value=curr_user["full_name"] if curr_user else "")
                    c_phone = b2.text_input("Mobile Number *", value=curr_user["phone"] if curr_user else "", placeholder="+9198XXXXXXXX")
                    b3, b4 = st.columns(2)
                    c_email = b3.text_input("Email Address *", value=curr_user["email"] if curr_user else "", placeholder="name@gmail.com")
                    c_id = b4.text_input("ID Proof / Delivery Address *", placeholder="Aadhaar, Student ID, or Full Address")
                    b5, b6, b7 = st.columns(3)
                    c_date = b5.date_input("Start Date *", min_value=date.today())
                    c_qty = b6.number_input("Units / Guests *", min_value=1, max_value=20, value=1)
                    c_promo = b7.text_input("Promo Code", placeholder="FIRST10", disabled=not allow_disc)

                    if active_base_price == 0:
                        pay_opt = "Free Trial (₹0 Today)"
                    elif active_base_price <= 100:
                        pay_opt = "100% Full Payment Now"
                    else:
                        pay_opt = st.radio(
                            "Payment Split *",
                            ["50% Half Advance (Half Now, Rest at Venue)", "100% Full Payment Now"],
                        )

                    pay_mode = st.selectbox(
                        "Payment Method *",
                        [
                            f"Direct UPI to Owner ({owner_upi})",
                            "Pay Cash / UPI at Venue After Contacting Owner",
                            "Bank Transfer / Card with Owner",
                        ],
                    )

                    redeem_10k_in = False
                    redeem_100_in = False
                    if has_10k:
                        redeem_10k_in = st.checkbox(f"🎉 Redeem 10,000 Coins for {COINS_REWARD_DISCOUNT_PCT}% OFF!")
                    elif has_100:
                        redeem_100_in = st.checkbox(f"🪙 Redeem 100 Coins for ₹50 Off (Balance: {curr_user['reward_coins']:,})")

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
                                d_amt, d_lbl, coins_used = calculate_booking_discount(
                                    raw_tot,
                                    item,
                                    c_promo if allow_disc else "",
                                    redeem_10k_coins=redeem_10k_in,
                                    redeem_coins=redeem_100_in,
                                )
                            net_tot = max(0, raw_tot - d_amt)
                            is_half = pay_opt.startswith("50%")
                            paid = net_tot // 2 if is_half else net_tot
                            rem = net_tot - paid
                            plan_label = "50% Half Advance" if is_half else ("Free Trial" if net_tot == 0 else "100% Full Payment")

                            ss_data = encode_image_file(pay_ss_file, max_width=700) if pay_ss_file else ""
                            init_status = "Confirmed" if net_tot == 0 else "Pending Verification"

                            booking_payload = {
                                "listing_id": item["id"],
                                "listing_title": item["title"],
                                "city": item["city"],
                                "selected_variant": active_variant_name,
                                "customer_name": c_name.strip(),
                                "customer_phone": c_phone.strip(),
                                "customer_email": c_email.strip(),
                                "customer_id_proof": c_id.strip(),
                                "checkin_date": str(c_date),
                                "guests_count": int(c_qty),
                                "promo_used": d_lbl,
                                "discount_amount": d_amt,
                                "coins_redeemed": coins_used,
                                "payment_plan": plan_label,
                                "total_amount": net_tot,
                                "paid_amount": paid,
                                "remaining_amount": rem,
                                "payment_method": pay_mode,
                                "utr_number": utr_in.strip(),
                                "payment_screenshot": ss_data,
                                "booking_status": init_status,
                                "special_requests": notes.strip(),
                            }
                            ref = create_booking(booking_payload, owner_email=item["owner_email"], owner_name=item["owner_name"])
                            wa_slip_url = build_whatsapp_booking_slip_url(item["owner_phone"], item["owner_name"], booking_payload, ref)

                            st.success(f"Booking Submitted! Ref: **{ref}** | Status: **{init_status}** (+50 Coins earned)")
                            st.write(f"**Plan:** {active_variant_name} | **Net Total:** ₹{net_tot:,} | **Pay Now:** ₹{paid:,} | **Due:** ₹{rem:,}")
                            st.markdown(
                                f'<a href="{wa_slip_url}" target="_blank" class="nn-wa-slip-btn">📲 Send Booking Confirmation Slip to Owner on WhatsApp →</a>',
                                unsafe_allow_html=True,
                            )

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
                        vref = create_visit(
                            {
                                "listing_id": item["id"],
                                "listing_title": item["title"],
                                "city": item["city"],
                                "visitor_name": vn.strip(),
                                "visitor_phone": vp.strip(),
                                "visit_type": vt,
                                "visit_date": str(vd),
                                "visit_slot": vs,
                            }
                        )
                        st.success(f"Visit Scheduled! Reference ID: **{vref}** on {vd} ({vs}).")
                    else:
                        st.warning("Please enter your name and mobile number.")


# ==================== PRIVATE ADMIN PAGE (?page=admin) ====================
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
                dict(r)
                for r in conn.execute(
                    "SELECT id, full_name, email, phone, role, city, business_category, organization_name, referral_code, referred_by, referrals_count, reward_coins, created_at FROM users ORDER BY id DESC"
                ).fetchall()
            ]

        smtp_ready = (SENDER_GMAIL != "your_nearnest_email@gmail.com" and bool(SENDER_APP_PASSWORD.strip())) or bool(BREVO_API_KEY.strip())
        strong_pw = ADMIN_PASSWORD != "admin123"
        with st.expander("🚀 Launch Readiness Checklist", expanded=True):
            st.write(f"{'✅' if smtp_ready else '⚡'} **OTP Verification:** {'Live Email + Instant Backup Active' if smtp_ready else 'Instant On-Screen OTP Active'}")
            st.write(f"{'✅' if strong_pw else '⚠️'} **Admin Password Security:** {'Custom Password Set' if strong_pw else 'Using default password — Change ADMIN_PASSWORD in Secrets'}")
            st.write(f"👥 **Registered Users & Owners:** {len(all_users_adm)} total accounts")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Active Listings", len(all_lst_adm))
        m2.metric("Registered Users", len(all_users_adm))
        m3.metric("Total Bookings", len(all_bk_adm))
        m4.metric("Total Views", sum(int(x.get("views_count", 0)) for x in all_lst_adm))

        st.markdown(f"#### 👥 All Registered Users & Owners ({len(all_users_adm)} Total)")
        if all_users_adm:
            df_users = pd.DataFrame(all_users_adm)
            st.dataframe(df_users, use_container_width=True, hide_index=True)

        ex1, ex2, ex3 = st.columns(3)
        if all_users_adm:
            ex1.download_button(
                "📥 Download Users & Gmails (CSV)",
                data=pd.DataFrame(all_users_adm).to_csv(index=False).encode("utf-8"),
                file_name="NearNest_Users_Gmails.csv",
                mime="text/csv",
                use_container_width=True,
            )
        if all_bk_adm:
            ex2.download_button(
                "📊 Export Bookings (CSV)",
                data=pd.DataFrame(all_bk_adm).to_csv(index=False).encode("utf-8"),
                file_name="NearNest_Bookings.csv",
                mime="text/csv",
                use_container_width=True,
            )
        try:
            with open(DB_NAME, "rb") as db_f:
                ex3.download_button(
                    "💾 Backup Database (.db)",
                    data=db_f.read(),
                    file_name=f"near_nest_backup_{date.today()}.db",
                    mime="application/octet-stream",
                    use_container_width=True,
                )
        except Exception:
            pass

        if all_lst_adm:
            st.bar_chart(pd.DataFrame(all_lst_adm)["category"].value_counts())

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
        state=selected_state,
        city=selected_city,
        category=selected_cat,
        max_price=5000 if qf_under5k else max_budget,
        search_query=search_text,
        sort_by=sort_order,
        only_discounted=qf_offers,
        only_delivery=qf_delivery,
        only_verified=qf_verified,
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
        ("🎁", "Refer & Earn 1,500", make_url("refer")),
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
            utr_line = f" | UTR: {bk['utr_number']}" if bk.get("utr_number") else ""
            c1.write(f"Paid: **₹{bk['paid_amount']:,}** | Balance Due: **₹{bk['remaining_amount']:,}** {utr_line}")
            with c2:
                st.download_button(
                    "📄 Download Receipt",
                    data=generate_receipt_text(bk),
                    file_name=f"NearNest_{bk['booking_ref']}.txt",
                    key=f"rec_{bk['id']}",
                    use_container_width=True,
                )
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


# ==================== REFER & EARN PAGE (?page=refer) ====================
elif current_page == "refer":
    st.markdown(
        f"""
        <div style="background:linear-gradient(135deg,#0F172A 0%,#1E1B4B 60%,#312E81 100%);padding:22px 18px;border-radius:18px;color:#fff;margin-bottom:14px;border:1.5px solid rgba(251,191,36,0.45);">
            <span style="background:#FBBF24;color:#0F172A;font-size:11px;font-weight:800;padding:4px 10px;border-radius:999px;">🎁 NEARNEST REFERRAL FESTIVAL</span>
            <h3 style="margin:10px 0 6px;color:#fff;">Refer Friends & Earn {REFERRER_BONUS_COINS:,} Coins!</h3>
            <p style="margin:0;font-size:13.5px;color:#E2E8F0 !important;line-height:1.5;">
                Invite your hostel, PG & college friends to NearNest. You get <b>{REFERRER_BONUS_COINS:,} Coins</b> on every verified signup, and your friend gets <b>{REFEREE_WELCOME_COINS} Bonus Coins</b> instantly!
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not curr_user:
        with st.container(border=True):
            st.markdown("#### 🔑 Log In to Unlock Your Personal Referral Link")
            st.write(f"Create a free NearNest account or log in to generate your personal referral code and start earning **{REFERRER_BONUS_COINS:,} Coins per friend**.")
            if st.button("🚀 Log In / Create Free Account →", type="primary", use_container_width=True):
                st.query_params["page"] = "account"
                st.rerun()
    else:
        my_ref_code = get_or_create_referral_code(curr_user)
        my_ref_link = f"https://nearnest-web.vercel.app/?ref={my_ref_code}"
        with get_connection() as conn:
            u_row = conn.execute("SELECT referrals_count, reward_coins FROM users WHERE id = ?", (curr_user["id"],)).fetchone()
            total_refs = int(u_row["referrals_count"] or 0) if u_row else 0
            total_coins_now = int(u_row["reward_coins"] or 0) if u_row else int(curr_user.get("reward_coins", 100))

        rc1, rc2, rc3 = st.columns(3)
        rc1.metric("Friends Joined", f"{total_refs}")
        rc2.metric("Referral Coins Earned", f"🪙 {total_refs * REFERRER_BONUS_COINS:,}")
        rc3.metric("Total Wallet Coins", f"🪙 {total_coins_now:,}")

        render_coins_milestone_card(total_coins_now)

        with st.container(border=True):
            st.markdown(f"#### Your Referral Code: `{my_ref_code}`")
            st.text_input("Shareable Invite Link (Tap & Copy)", value=my_ref_link, key="ref_link_box")

            wa_promo_text = (
                f"Heyyy, just found something amazing 😍\n\n"
                f"🏡 *NearNest* has a special Referral Festival going on! Verified Hostels, Rooms, PGs, Homestyle Tiffins & Bike Rentals — all in one app.\n\n"
                f"🎁 You get *{REFEREE_WELCOME_COINS} Bonus Coins* instantly when you join using my link!\n"
                f"💰 I earn *{REFERRER_BONUS_COINS:,} Coins* too — win-win for both of us!\n"
                f"🔑 Referral Code: *{my_ref_code}*\n\n"
                f"You're looking for stays & daily services anyway, so why not earn rewards? 🚀\n\n"
                f"Have a look 👉 {my_ref_link}"
            )
            wa_share_url = f"https://wa.me/?text={urllib.parse.quote(wa_promo_text)}"
            st.link_button(f"📲 Share on WhatsApp (Earn {REFERRER_BONUS_COINS:,} Coins)", wa_share_url, type="primary", use_container_width=True)

    with st.container(border=True):
        st.markdown("#### How Referral Rewards Work")
        st.write("1. **Share Your Link:** Tap **Share on WhatsApp** above and send it to friends or hostel groups.")
        st.write(f"2. **Friend Signs Up (+{REFEREE_WELCOME_COINS} Coins):** Your friend opens your link, creates a verified account, and gets **{REFEREE_WELCOME_COINS} Welcome Coins**.")
        st.write(f"3. **You Earn +{REFERRER_BONUS_COINS:,} Coins:** As soon as their OTP verification completes, **{REFERRER_BONUS_COINS:,} Coins** are credited to your wallet ({COINS_REWARD_TARGET:,} Coins = {COINS_REWARD_DISCOUNT_PCT}% OFF Coupon!).")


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
        st.subheader("How NearNest Works — Simple Guide & Support")
        st.caption("Step-by-step roadmap for customers & business owners, coin rewards, safety rules, and direct NearNest founder support.")

        st.markdown("#### 1. Customer Roadmap (4 Simple Steps)")
        st.markdown(
            f"""
            <div class="nn-step-card">
                <b>1. Browse Easily by City & Category:</b> On Home, pick your city, swipe categories, or tap 1-click filters (<b>Offers</b>, <b>Under ₹5k</b>, <b>Delivery</b>, <b>Verified</b>).
            </div>
            <div class="nn-step-card">
                <b>2. View Details & Contact Owner:</b> Tap <b>View Details & Book</b> to see room/meal plans, live available beds, video tours, owner phone/WhatsApp, and Google Maps directions.
            </div>
            <div class="nn-step-card">
                <b>3. Pay Safely & Send WhatsApp Slip:</b> Confirm availability with the owner first, pay 50% advance directly to the owner's UPI ID (or Pay at Venue), enter your 12-digit UTR, and tap <b>Send Booking Slip on WhatsApp</b>.
            </div>
            <div class="nn-step-card">
                <b>4. Earn Coins & Unlock {COINS_REWARD_DISCOUNT_PCT}% OFF Coupon:</b> Get <b>+{REFEREE_WELCOME_COINS} Welcome Coins</b>, <b>+{REFERRER_BONUS_COINS:,} Coins per referral</b>, <b>+50 Coins per booking</b>, and <b>+25 Coins per review</b>. Reach <b>{COINS_REWARD_TARGET:,} Coins</b> to unlock a <b>{COINS_REWARD_DISCOUNT_PCT}% OFF Coupon</b>!
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("#### 2. Business & Property Owner Roadmap (3 Simple Steps)")
        st.markdown(
            """
            <div class="nn-step-card">
                <b>1. Create Owner Account:</b> Open <b>Account</b> → select <b>Business / Property Owner</b> → set your DP → verify with 6-digit OTP to unlock your dedicated <b>Partner Business Hub</b>.
            </div>
            <div class="nn-step-card">
                <b>2. Add Listing in 3 Guided Steps:</b> Add photos & short video tour → set multi-variant plans & live available slots → pin your Google Maps address & UPI ID.
            </div>
            <div class="nn-step-card">
                <b>3. Manage Orders & Slots:</b> Update available beds/slots with 1-tap <b>+ / -</b> buttons, verify incoming customer UTR/screenshots in <b>Orders</b>, and monitor views in <b>Analytics</b>.
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("#### 3. User Restrictions & Safety Rules")
        st.markdown(
            """
            <div class="nn-warn-card">
                <b>⚠️ Important Restrictions & Safety Guidelines:</b><br><br>
                • <b>Confirm Before Paying:</b> Never transfer UPI advance without first confirming availability with the owner on WhatsApp or call.<br>
                • <b>Direct Owner Payments:</b> NearNest connects users directly to local owners and does not hold funds. Always inspect stays in person or via WhatsApp Video Tour before paying large security deposits.<br>
                • <b>Zero Fake Listings or Spam UTRs:</b> Fake prices, misleading photos, or invalid UTR numbers will result in permanent account suspension.<br>
                • <b>Keep OTPs Private:</b> Never share your 6-digit OTP, password, or UPI PIN with anyone.<br>
                • <b>Valid ID Mandatory:</b> Bike rentals strictly require an original Driving License & Govt ID; hostels/PGs require valid student or government ID.
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("#### 4. Contact NearNest Website Owner (Urgent Help Roadmap)")
        st.markdown(
            f"""
            <div class="nn-owner-support-card">
                <div style="font-size:1.1rem; font-weight:800; color:#FBBF24 !important; margin-bottom:6px;">
                    🛡️ Direct Website Owner & Priority Support
                </div>
                <div style="font-size:13px; line-height:1.65;">
                    <b>Need extra help, account verification, dispute assistance, or business onboarding?</b><br>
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
        quick_prompts = [
            ("Boys Hostel", "Boys hostel"),
            ("Girls Hostel", "Girls hostel"),
            ("Tiffin & Mess", "Tiffin with Sunday special"),
            ("Bike Rental", "Bike or scooter rental"),
        ]
        for idx, (lbl, val) in enumerate(quick_prompts):
            if qp_cols[idx].button(lbl, key=f"qp_ai_{idx}", use_container_width=True):
                st.session_state.ai_preset_query = val
                st.rerun()

        ai_loc = st.text_input(
            "Your Area / City (Optional)",
            value=curr_user["city"] if curr_user else "",
            placeholder="e.g. Law Gate Phagwara, Ranchi, Delhi, Pune...",
            key="ai_loc_in",
        )
        ai_query = st.text_input(
            "What are you looking for?",
            value=st.session_state.ai_preset_query,
            placeholder="e.g. Boys hostel under 7000, Tiffin with delivery, Electrician...",
            key="ai_query_in",
        )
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
                    rb = st.number_input("Monthly Budget Share (₹) *", min_value=1000, max_value=100000, value=4000, step=500)
                    rpr = st.text_input("Preferences *", placeholder="Pure Veg, Non-smoker, Tidy habits")
                    if st.form_submit_button("Publish Request", type="primary", use_container_width=True):
                        if rn.strip() and rp.strip() and ro.strip():
                            ch = opts[sel_p]
                            add_roommate_post(
                                {
                                    "listing_id": ch["id"],
                                    "listing_title": ch["title"],
                                    "city": ch["city"],
                                    "seeker_name": rn.strip(),
                                    "seeker_phone": rp.strip(),
                                    "occupation": ro.strip(),
                                    "budget_share": int(rb),
                                    "preferences": rpr.strip(),
                                }
                            )
                            st.success("Roommate profile published!")
                            st.rerun()
                        else:
                            st.error("Please fill all required (*) fields.")

        for rp in get_roommate_posts(st.selectbox("Filter by City", get_cities(), key="rm_c")):
            with st.container(border=True):
                rc1, rc2 = st.columns([3, 1])
                with rc1:
                    st.markdown(f"<span class='badge-navy'>{rp['city']}</span> <span class='badge-gold'>Share: ₹{rp['budget_share']:,}/mo</span>", unsafe_allow_html=True)
                    st.markdown(f"**{rp['seeker_name']}** — *{rp['occupation']}*")
                    st.caption(f"Property: {rp['listing_title']} | Preferences: {rp['preferences']}")
                with rc2:
                    c_ph = "".join(ch for ch in rp["seeker_phone"] if ch.isdigit())
                    st.link_button("WhatsApp", f"https://wa.me/{c_ph}", use_container_width=True)

    elif active_sub == "compare":
        st.subheader("Compare Places Side-by-Side")
        all_p = get_listings()
        p_map = {f"{p['title']} ({p['city']} - ₹{p['price']:,})": p for p in all_p}
        sel_comp = st.multiselect(
            "Select 2 to 4 places:",
            options=list(p_map.keys()),
            default=list(p_map.keys())[:2] if len(p_map) >= 2 else [],
            max_selections=4,
        )
        if len(sel_comp) >= 2:
            rows = []
            for lbl in sel_comp:
                p = p_map[lbl]
                rows.append(
                    {
                        "Name": p["title"],
                        "Category": p["category"],
                        "City": p["city"],
                        "Base Price": f"₹{p['price']:,} ({p['price_unit']})",
                        "Slots Left": int(p.get("available_slots", 5) or 0),
                        "Delivery": "Yes" if p.get("online_delivery") else "Visit Only",
                        "Included": p["whats_included"],
                    }
                )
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

            with st.expander("Forgot Password? Reset via OTP"):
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
                    is_cust_sel = st.session_state.su_role_val == "Customer"
                    if rc1.button("🎓 Find Stays & Services\n(Customer)", type="primary" if is_cust_sel else "secondary", use_container_width=True):
                        st.session_state.su_role_val = "Customer"
                        st.rerun()
                    if rc2.button("🏢 List My Business\n(Property / Service Owner)", type="primary" if not is_cust_sel else "secondary", use_container_width=True):
                        st.session_state.su_role_val = "Business / Property Owner"
                        st.rerun()

                    st.write("")
                    sn = st.text_input("What's your name? *", value=st.session_state.su_name_val, placeholder="e.g. Rahul Kumar")
                    sc = st.text_input("Which city / area are you in? *", value=st.session_state.su_city_val, placeholder="e.g. Phagwara, Ranchi, Delhi")

                    if st.session_state.su_role_val == "Business / Property Owner":
                        bcat = st.selectbox(
                            "Your Business Category *",
                            CATEGORIES[1:],
                            index=CATEGORIES[1:].index(st.session_state.su_biz_cat_val) if st.session_state.su_biz_cat_val in CATEGORIES[1:] else 0,
                        )
                        org = st.text_input(f"{bcat} Name (Optional)", value=st.session_state.su_org_val, placeholder="e.g. Scholars Pride Hostel")
                        spec = st.selectbox("Specialty", OWNER_SPECIALTY_OPTIONS.get(bcat, ["Standard Service"]))
                    else:
                        bcat = "Customer"
                        org = st.text_input("College or Company (Optional)", value=st.session_state.su_org_val, placeholder="e.g. LPU / TCS")
                        spec = "Veg & Non-Veg"

                    if st.button("Continue to Set DP →", type="primary", use_container_width=True):
                        if not sn.strip() or not sc.strip():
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
                    st.caption("Upload a photo and use the Zoom & Up/Down sliders to center your face perfectly—or tap a ready avatar.")
                    dp_out = render_dp_studio(st.session_state.su_dp_data, "onboard_dp")
                    st.session_state.su_dp_data = dp_out

                    nav1, nav2 = st.columns(2)
                    if nav1.button("← Back", use_container_width=True):
                        st.session_state.su_step = 1
                        st.rerun()
                    if nav2.button("Looks Great! Next →", type="primary", use_container_width=True):
                        st.session_state.su_step = 3
                        st.rerun()

                elif step == 3:
                    st.markdown(f"#### Final Step: Verify & Unlock {REFEREE_WELCOME_COINS} Bonus Coins")
                    s_ph = st.text_input("WhatsApp / Mobile Number *", placeholder="+9198XXXXXXXX", key="su3_phone")
                    s_em = st.text_input("Email Address *", placeholder="name@gmail.com", key="su3_email")
                    s_pw = st.text_input("Create a Password *", type="password", placeholder="Min 4 characters", key="su3_pass")
                    if "su3_ref" not in st.session_state and st.session_state.get("incoming_ref"):
                        st.session_state["su3_ref"] = st.session_state["incoming_ref"]
                    s_ref = st.text_input(
                        f"Referral Code (Optional — Friend gets +{REFERRER_BONUS_COINS:,} Coins, You get +{REFEREE_WELCOME_COINS} Extra Coins)",
                        placeholder="e.g. NNRAHU18",
                        key="su3_ref",
                    )
                    if s_ref.strip():
                        found_ref = find_referrer_by_code(s_ref)
                        if found_ref:
                            st.success(f"✔ Valid Referral Code by {found_ref['full_name']}! You'll get +{REFEREE_WELCOME_COINS} extra coins & they'll get +{REFERRER_BONUS_COINS:,} coins.")
                        else:
                            st.warning("⚠️ Referral code not found. Double-check the code or leave it blank.")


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
                            _, mail_msg = send_otp_to_gmail(s_em.strip().lower(), generated_otp, st.session_state.su_name_val)
                            st.success(mail_msg)

                    if st.session_state.get("pending_otp") and st.session_state.get("pending_otp_email") == s_em.strip().lower():
                        entered_otp = st.text_input("Enter 6-Digit OTP *", max_chars=6, key="su3_otp_in")
                        if st.button("🎉 Verify & Launch My Profile", type="primary", use_container_width=True):
                            if entered_otp.strip() == st.session_state.pending_otp:
                                ok, msg = register_user(
                                    st.session_state.su_name_val,
                                    s_em,
                                    s_ph,
                                    st.session_state.su_role_val,
                                    s_pw,
                                    city=st.session_state.su_city_val,
                                    business_category=st.session_state.su_biz_cat_val,
                                    specialty=st.session_state.su_spec_val,
                                    organization_name=st.session_state.su_org_val,
                                    profile_dp=st.session_state.su_dp_data,
                                )
                                if ok:
                                    ref_ok, _ = apply_referral_reward(s_ref, s_em)
                                    if ref_ok:
                                        st.session_state.incoming_ref = ""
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
            next_cta_url = make_url("account", sub="list") if "Owner" in w_role else make_url("home")
            next_cta_lbl = "🚀 Add Your First Business in 3 Steps →" if "Owner" in w_role else "📍 Explore Verified Places Near You →"
            st.markdown(
                f"""
                <div class="nn-congrats-card">
                    <div class="nn-congrats-badge">🎉 WELCOME TO NEARNEST • +{REFEREE_WELCOME_COINS} BONUS COINS UNLOCKED</div>
                    <div class="nn-congrats-title">Congratulations, {w_name}!</div>
                    <p style="font-size:13.5px; margin:0 0 6px 0; color:#E2E8F0 !important;">
                        Your verified <b>{w_role}</b> profile is officially live! Enjoy <b>{REFEREE_WELCOME_COINS} Reward Coins</b> + earn <b>{REFERRER_BONUS_COINS:,} Coins</b> per friend referral.
                    </p>
                    <a href="{next_cta_url}" target="_self" class="nn-congrats-cta">{next_cta_lbl}</a>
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
            hdr_o1, hdr_o2 = st.columns([2.2, 1])
            hdr_o1.markdown("#### Partner Business Hub")
            hdr_o2.link_button("🔍 Customer View", make_url("home"), use_container_width=True)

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

                    sl_c1, sl_c2, sl_c3, sl_c4 = st.columns([1.8, 0.7, 0.7, 1.3])
                    curr_slots = int(mp.get("available_slots", 5) or 0)
                    sl_c1.markdown(f"**Live Available Beds / Slots:** `{curr_slots}`")
                    if sl_c2.button("➖ 1", key=f"sub_sl_{mp['id']}", use_container_width=True):
                        adjust_listing_slots(mp["id"], -1)
                        st.rerun()
                    if sl_c3.button("➕ 1", key=f"add_sl_{mp['id']}", use_container_width=True):
                        adjust_listing_slots(mp["id"], 1)
                        st.rerun()
                    sl_c4.link_button("👁️ Preview Card", make_url("checkout", item_id=mp["id"]), use_container_width=True)

                    with st.expander("✏️ Edit Price, Plans, UPI, Video Tour & Location"):
                        oc1, oc2, oc3, oc4 = st.columns(4)
                        nst = oc1.selectbox("Status", ["Available", "Sold Out / Full"], index=0 if mp["status"] == "Available" else 1, key=f"st_{mp['id']}")
                        npr = oc2.number_input("Base Price (₹)", value=int(mp["price"]), step=50, key=f"pr_{mp['id']}")
                        ndel = oc3.checkbox("Delivery", value=bool(mp["online_delivery"]), key=f"dl_{mp['id']}")
                        ndisc = oc4.checkbox("Discount", value=bool(mp["allow_discount"]), key=f"ad_{mp['id']}")

                        oc5, oc6 = st.columns(2)
                        npct = oc5.number_input("Discount %", min_value=0, max_value=80, value=int(mp["discount_percent"]), step=5, disabled=not ndisc, key=f"dp_{mp['id']}")
                        nvid = oc6.text_input("Short Video Tour URL (YouTube Shorts / Reel)", value=mp.get("video_tour_url", ""), key=f"vid_{mp['id']}")

                        nvars_txt = st.text_area("Multi-Variant Plans (Plan Name: Price)", value=format_variants_text(mp.get("variants") or []), height=85, key=f"var_{mp['id']}")
                        pay_c1, pay_c2 = st.columns([1, 1.5])
                        nupi = pay_c1.text_input("Owner UPI ID", value=mp.get("owner_upi", ""), key=f"upi_{mp['id']}")
                        npay_inst = pay_c2.text_input("Payment Instructions", value=mp.get("payment_instructions", ""), key=f"pinst_{mp['id']}")

                        naddr = st.text_input("Full Address", value=mp["full_address"], key=f"addr_{mp['id']}")
                        lc1, lc2 = st.columns(2)
                        nlat = lc1.number_input("Latitude", value=float(mp["latitude"]), format="%.6f", step=0.0001, key=f"lat_{mp['id']}")
                        nlng = lc2.number_input("Longitude", value=float(mp["longitude"]), format="%.6f", step=0.0001, key=f"lng_{mp['id']}")
                        nsun = st.text_input("Sunday Special", value=mp.get("sunday_special", ""), key=f"sun_{mp['id']}") if mp["category"] in FOOD_MENU_CATEGORIES else ""

                        if st.button("Save Updates", key=f"sv_{mp['id']}", type="primary", use_container_width=True):
                            update_listing_owner_controls(
                                mp["id"],
                                nst,
                                int(npr),
                                ndisc,
                                int(npct),
                                ndel,
                                nsun,
                                latitude=nlat,
                                longitude=nlng,
                                full_address=naddr,
                                owner_upi=nupi,
                                payment_instructions=npay_inst,
                                variants=parse_variants_text(nvars_txt),
                                video_tour_url=nvid,
                            )
                            st.success("Listing updated live!")
                            st.rerun()

        elif is_owner and active_sub == "inbox":
            st.subheader("Incoming Customer Orders")
            st.caption("Check customer UTR / payment screenshots and tap Approve or Decline.")
            owner_bks = get_owner_bookings(curr_user["email"])
            if not owner_bks:
                st.info("No bookings received yet.")
            else:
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
                            st.write(f"**Start Date:** {obk['checkin_date']} | **Paid:** ₹{obk['paid_amount']:,} | **Due:** ₹{obk['remaining_amount']:,}")
                            st.write(f"**UTR / Ref:** `{obk.get('utr_number') or 'Not provided'}`")
                            if obk.get("payment_screenshot"):
                                with st.expander("View Payment Screenshot"):
                                    st.image(obk["payment_screenshot"], use_container_width=True)
                        with ic2:
                            if obk.get("booking_status") == "Pending Verification":
                                if st.button("✔ Approve", key=f"app_{obk['id']}", type="primary", use_container_width=True):
                                    update_booking_status(obk["id"], "Confirmed")
                                    st.rerun()
                                if st.button("✕ Decline", key=f"dec_{obk['id']}", use_container_width=True):
                                    update_booking_status(obk["id"], "Declined")
                                    st.rerun()
                            c_ph = "".join(ch for ch in obk["customer_phone"] if ch.isdigit())
                            st.link_button("💬 WhatsApp Customer", f"https://wa.me/{c_ph}", use_container_width=True)

            st.divider()
            st.subheader("Scheduled Visits & Video Tours")
            o_vis = get_owner_visits(curr_user["email"])
            if not o_vis:
                st.caption("No visit requests yet.")
            else:
                st.dataframe(pd.DataFrame(o_vis), use_container_width=True, hide_index=True)

        elif is_owner and active_sub == "analytics":
            st.subheader("Business Performance & Analytics")
            my_props = get_listings(owner_email_filter=curr_user["email"])
            my_bks = get_owner_bookings(curr_user["email"])
            conf_bks = [b for b in my_bks if b.get("booking_status") == "Confirmed"]
            a1, a2, a3, a4 = st.columns(4)
            a1.metric("Active Listings", len(my_props))
            a2.metric("Total Views", sum(int(p.get("views_count", 0)) for p in my_props))
            a3.metric("Total Orders", len(my_bks))
            a4.metric("Confirmed Value", f"₹{sum(int(b['total_amount']) for b in conf_bks):,}")

            if my_props:
                perf_rows = [
                    {
                        "Listing": p["title"],
                        "Category": p["category"],
                        "Views": int(p.get("views_count", 0)),
                        "Slots Left": int(p.get("available_slots", 0)),
                        "Status": p["status"],
                    }
                    for p in my_props
                ]
                st.dataframe(pd.DataFrame(perf_rows), use_container_width=True, hide_index=True)

        elif active_sub == "list":
            if not is_owner:
                with st.container(border=True):
                    st.markdown("#### Partner Business Hub")
                    st.info("You are logged in as a **Customer**. Create a **Business / Property Owner** account to list properties or services.")
            else:
                w_step = st.session_state.wiz_step
                st.markdown(
                    f"""
                    <div class="nn-stepper">
                        <div class="nn-step-dot {'done' if w_step > 1 else 'active'}">1. Basics & Media</div>
                        <div class="nn-step-dot {'done' if w_step > 2 else ('active' if w_step == 2 else '')}">2. Plans & Slots</div>
                        <div class="nn-step-dot {'active' if w_step == 3 else ''}">3. Location & UPI</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                with st.container(border=True):
                    if w_step == 1:
                        st.markdown("#### Step 1 of 3: Category, Name & Media")
                        def_cat = curr_user.get("business_category") if curr_user.get("business_category") in CATEGORIES[1:] else st.session_state.wiz_cat
                        chosen_cat = st.selectbox(
                            "Business Category *",
                            CATEGORIES[1:],
                            index=CATEGORIES[1:].index(def_cat),
                            format_func=lambda c: f"{CATEGORY_META[c][0]} {c}",
                        )
                        if chosen_cat != st.session_state.wiz_cat:
                            tpl = CATEGORY_TEMPLATES.get(chosen_cat, CATEGORY_TEMPLATES["Room"])
                            st.session_state.wiz_cat = chosen_cat
                            st.session_state.wiz_price = tpl["price"]
                            st.session_state.wiz_unit = tpl["unit"]
                            st.session_state.wiz_deposit = tpl["deposit"]
                            st.session_state.wiz_slots = tpl["slots"]
                            st.session_state.wiz_variants_txt = tpl["variants_default"]
                            st.session_state.wiz_included = tpl["included"]
                            st.session_state.wiz_extra = tpl["extra_default"]
                            st.session_state.wiz_amenities = tpl["amenities"]
                            st.rerun()

                        tpl = CATEGORY_TEMPLATES.get(st.session_state.wiz_cat, CATEGORY_TEMPLATES["Room"])
                        w_title = st.text_input("Business / Property Title *", value=st.session_state.wiz_title, placeholder=tpl["name_ph"])
                        w_vid = st.text_input("Short Video Tour Link (Optional — YouTube Shorts / Reel)", value=st.session_state.wiz_video, placeholder="https://youtube.com/shorts/...")
                        w_files = st.file_uploader("Upload Real Photos (First photo is your cover)", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True)

                        if st.button("Next: Plans & Pricing →", type="primary", use_container_width=True):
                            if not w_title.strip():
                                st.error("Please enter your business or property title.")
                            else:
                                st.session_state.wiz_title = w_title.strip()
                                st.session_state.wiz_video = w_vid.strip()
                                if w_files:
                                    st.session_state.wiz_photos = [encode_image_file(f) for f in w_files]
                                st.session_state.wiz_step = 2
                                st.rerun()

                    elif w_step == 2:
                        st.markdown(f"#### Step 2 of 3: Pricing, Plans & Live Availability ({st.session_state.wiz_cat})")
                        tpl = CATEGORY_TEMPLATES.get(st.session_state.wiz_cat, CATEGORY_TEMPLATES["Room"])
                        p1, p2, p3, p4 = st.columns(4)
                        w_pr = p1.number_input("Starting Price (₹) *", min_value=0, value=int(st.session_state.wiz_price), step=50)
                        w_un = p2.text_input("Price Unit *", value=st.session_state.wiz_unit)
                        w_dp = p3.number_input("Deposit (₹)", min_value=0, value=int(st.session_state.wiz_deposit), step=250)
                        w_sl = p4.number_input("Available Beds / Slots *", min_value=1, max_value=200, value=int(st.session_state.wiz_slots))

                        w_vars = st.text_area("Room / Package Variants (Plan Name: Price)", value=st.session_state.wiz_variants_txt, height=90)
                        w_inc = st.text_input("What's Included in Price *", value=st.session_state.wiz_included)
                        w_ext = st.text_input(tpl["extra_label"], value=st.session_state.wiz_extra)
                        w_amn = st.text_input("Amenities (comma-separated)", value=st.session_state.wiz_amenities)

                        if st.session_state.wiz_cat in FOOD_MENU_CATEGORIES:
                            with st.expander("🍱 Customize Weekly Menu (Mon–Sat) & Sunday Special"):
                                m_cols = st.columns(2)
                                for idx, d_name in enumerate(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]):
                                    st.session_state.wiz_menu[d_name] = m_cols[idx % 2].text_input(
                                        d_name, value=st.session_state.wiz_menu.get(d_name, DEFAULT_WEEKLY_MENU[d_name]), key=f"wm_{d_name}"
                                    )
                                st.session_state.wiz_sunday = st.text_input("🌟 Sunday Special", value=st.session_state.wiz_sunday)

                        b1, b2 = st.columns(2)
                        if b1.button("← Back", use_container_width=True):
                            st.session_state.wiz_step = 1
                            st.rerun()
                        if b2.button("Next: Location & UPI →", type="primary", use_container_width=True):
                            st.session_state.wiz_price = int(w_pr)
                            st.session_state.wiz_unit = w_un.strip()
                            st.session_state.wiz_deposit = int(w_dp)
                            st.session_state.wiz_slots = int(w_sl)
                            st.session_state.wiz_variants_txt = w_vars
                            st.session_state.wiz_included = w_inc.strip()
                            st.session_state.wiz_extra = w_ext.strip()
                            st.session_state.wiz_amenities = w_amn.strip()
                            st.session_state.wiz_step = 3
                            st.rerun()

                    elif w_step == 3:
                        st.markdown("#### Step 3 of 3: Address, Direct UPI & Publish")
                        tpl = CATEGORY_TEMPLATES.get(st.session_state.wiz_cat, CATEGORY_TEMPLATES["Room"])
                        l1, l2, l3 = st.columns(3)
                        w_st = l1.text_input("State *", value="Punjab")
                        w_ct = l2.text_input("City *", value=curr_user.get("city") or "Phagwara")
                        w_lc = l3.text_input("Locality / Landmark *", placeholder="e.g. Law Gate")
                        w_ad = st.text_input("Full Street Address *", placeholder="Building No, Street, Landmark, PIN")

                        u1, u2 = st.columns([1, 1.5])
                        w_upi = u1.text_input("Your Direct UPI ID *", placeholder="yourname@okicici")
                        w_pnote = u2.text_input("Payment Instructions", value=tpl["pay_note"])

                        d1, d2, d3 = st.columns(3)
                        w_del = d1.checkbox("Doorstep Delivery", value=bool(tpl["delivery"]))
                        w_disc = d2.checkbox("Offer Discount", value=True)
                        w_pct = d3.number_input("Discount %", min_value=0, max_value=80, value=10, step=5, disabled=not w_disc)

                        b1, b2 = st.columns(2)
                        if b1.button("← Back", use_container_width=True):
                            st.session_state.wiz_step = 2
                            st.rerun()
                        if b2.button("🚀 Publish Listing Live", type="primary", use_container_width=True):
                            if not (w_ct.strip() and w_lc.strip() and w_ad.strip() and w_upi.strip()):
                                st.error("Please fill City, Locality, Address, and your UPI ID.")
                            else:
                                parsed_v = parse_variants_text(st.session_state.wiz_variants_txt)
                                base_p = parsed_v[0]["price"] if parsed_v else st.session_state.wiz_price
                                photos_final = st.session_state.wiz_photos or ["https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?w=800"]
                                add_listing(
                                    {
                                        "title": st.session_state.wiz_title,
                                        "category": st.session_state.wiz_cat,
                                        "state": w_st.strip(),
                                        "city": w_ct.strip(),
                                        "locality": w_lc.strip(),
                                        "full_address": w_ad.strip(),
                                        "price": int(base_p),
                                        "price_unit": st.session_state.wiz_unit,
                                        "deposit": int(st.session_state.wiz_deposit),
                                        "allow_discount": w_disc,
                                        "discount_percent": int(w_pct),
                                        "online_delivery": w_del,
                                        "weekly_menu": st.session_state.wiz_menu if st.session_state.wiz_cat in FOOD_MENU_CATEGORIES else {},
                                        "sunday_special": st.session_state.wiz_sunday.strip() if st.session_state.wiz_cat in FOOD_MENU_CATEGORIES else "",
                                        "extra_details": st.session_state.wiz_extra,
                                        "variants": parsed_v,
                                        "owner_name": curr_user["full_name"],
                                        "owner_phone": curr_user["phone"],
                                        "owner_email": curr_user["email"],
                                        "owner_upi": w_upi.strip(),
                                        "payment_instructions": w_pnote.strip(),
                                        "available_slots": int(st.session_state.wiz_slots),
                                        "video_tour_url": st.session_state.wiz_video,
                                        "latitude": st.session_state.biz_lat,
                                        "longitude": st.session_state.biz_lng,
                                        "amenities": [x.strip() for x in st.session_state.wiz_amenities.split(",") if x.strip()],
                                        "whats_included": st.session_state.wiz_included,
                                        "photos": photos_final,
                                        "description": f"Verified {st.session_state.wiz_cat} in {w_lc.strip()}, {w_ct.strip()}.",
                                    }
                                )
                                st.session_state.wiz_step = 1
                                st.session_state.wiz_title = ""
                                st.session_state.wiz_photos = []
                                st.success("Published live on NearNest!")
                                st.query_params["sub"] = "listings"
                                st.rerun()

        if active_sub == "profile":
            ptab1, ptab2, ptab3 = st.tabs(["👤 Overview & Coins", "✏️ Edit Profile", "📷 Change DP & Refer"])

            with ptab1:
                my_ref_code = get_or_create_referral_code(curr_user)
                with st.container(border=True):
                    p1, p2 = st.columns([1, 2.6])
                    with p1:
                        st.markdown(
                            f'<img src="{curr_user.get("profile_dp") or DEFAULT_AVATAR}" class="dp-studio-preview" />',
                            unsafe_allow_html=True,
                        )
                    with p2:
                        st.markdown(f"#### {curr_user['full_name']}")
                        st.markdown(
                            f"<span class='badge-navy'>{curr_user['role']}</span> "
                            f"<span class='badge-gold'>🪙 {curr_user['reward_coins']:,} Coins</span> "
                            f"<span class='badge-verified'>🔑 Code: {my_ref_code}</span>",
                            unsafe_allow_html=True,
                        )
                        st.write(f"📍 **City:** {curr_user.get('city', 'Phagwara')}  |  📞 **Phone:** {curr_user['phone']}")
                        st.write(f"📧 **Email:** {curr_user['email']}")
                        if curr_user.get("organization_name"):
                            st.write(f"🏢 **Organization / College:** {curr_user['organization_name']}")
                        if curr_user.get("bio"):
                            st.caption(curr_user["bio"])

                render_coins_milestone_card(int(curr_user.get("reward_coins", 100)))

                r_btn1, r_btn2 = st.columns(2)
                r_btn1.link_button(f"🎁 Refer & Earn {REFERRER_BONUS_COINS:,} Coins →", make_url("refer"), use_container_width=True)
                if r_btn2.button("🚪 Log Out", use_container_width=True):
                    if "s" in st.query_params:
                        del st.query_params["s"]
                    st.rerun()

            with ptab2:
                with st.container(border=True):
                    with st.form("edit_profile_form"):
                        ep1, ep2 = st.columns(2)
                        en = ep1.text_input("Full Name *", value=curr_user["full_name"])
                        ep = ep2.text_input("Phone Number *", value=curr_user["phone"])
                        ep3, ep4 = st.columns(2)
                        ec = ep3.text_input("City *", value=curr_user.get("city", "Phagwara"))
                        eo = ep4.text_input("College / Business Name", value=curr_user.get("organization_name", ""))
                        eb = st.text_area("Bio / Preferences", value=curr_user.get("bio", ""), height=75)
                        if st.form_submit_button("Save Profile Changes", type="primary", use_container_width=True):
                            if en.strip() and ep.strip() and ec.strip():
                                update_user_profile(
                                    curr_user["id"],
                                    en,
                                    ep,
                                    ec,
                                    curr_user.get("business_category", ""),
                                    curr_user.get("specialty", ""),
                                    eo,
                                    eb,
                                )
                                st.success("Profile updated!")
                                st.rerun()

            with ptab3:
                with st.container(border=True):
                    st.markdown("#### Update Profile Picture (DP Studio)")
                    new_dp = render_dp_studio(curr_user.get("profile_dp") or DEFAULT_AVATAR, "prof_dp")
                    if st.button("Save New Profile Picture", type="primary", use_container_width=True):
                        update_user_dp(curr_user["id"], new_dp)
                        st.success("Profile picture updated!")
                        st.rerun()

                with st.container(border=True):
                    my_ref_code = get_or_create_referral_code(curr_user)
                    st.markdown(f"#### 🎁 Referral Settings (Code: `{my_ref_code}`)")
                    st.write(f"Invite friends and earn **{REFERRER_BONUS_COINS:,} Coins** per verified signup (your friend gets **{REFEREE_WELCOME_COINS} Coins**).")
                    st.link_button("Open Referral Dashboard & WhatsApp Share →", make_url("refer"), use_container_width=True)


# ==================== FIXED 6-ITEM MOBILE BOTTOM NAVIGATION BAR ====================
st.markdown(
    f"""
    <div class="nn-bottom-nav">
        <a href="{make_url('home')}" target="_self" class="nn-nav-item {'active' if current_page in ['home', 'checkout'] else ''}">
            <span>🏠</span><span>Home</span>
        </a>
        <a href="{make_url('categories')}" target="_self" class="nn-nav-item {'active' if current_page == 'categories' else ''}">
            <span>🎛️</span><span>Categories</span>
        </a>
        <a href="{make_url('orders')}" target="_self" class="nn-nav-item {'active' if current_page == 'orders' else ''}">
            <span>📦</span><span>Orders</span>
        </a>
        <a href="{make_url('refer')}" target="_self" class="nn-nav-item {'active' if current_page == 'refer' else ''}">
            <span>🎁</span><span>Refer</span>
        </a>
        <a href="{make_url('help')}" target="_self" class="nn-nav-item {'active' if current_page == 'help' else ''}">
            <span>❓</span><span>Help</span>
        </a>
        <a href="{make_url('account')}" target="_self" class="nn-nav-item {'active' if current_page == 'account' else ''}">
            <span>👤</span><span>Account</span>
        </a>
    </div>
    """,
    unsafe_allow_html=True,
)
