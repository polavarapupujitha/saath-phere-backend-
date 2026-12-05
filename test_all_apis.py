import pytest
import httpx
import random
import string

BASE_URL = "http://127.0.0.1:8000/api/v1"

@pytest.mark.asyncio
async def test_all_apis():
    async with httpx.AsyncClient() as client:
        print("\n--- Starting API Automated Tests ---")
        
        # 1. TEST LOGIN
        email = "test@example.com"
        password = "Password@123"
        
        print(f"1. Testing Login with {email}...")
        login_data = {"email": email, "password": password, "remember_me": True}
        res = await client.post(f"{BASE_URL}/auth/login", json=login_data, timeout=10.0)
        
        if res.status_code != 200:
            print(f"❌ Login Failed! Error: {res.text}")
            return
        
        print("✅ Login Successful")
        token = res.json()["data"]["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        user_id = res.json()["data"]["user"]["id"]

        # 2. TEST PROFILE UPDATE
        print("2. Testing Profile Update (with Sub-Caste)...")
        profile_data = {
            "full_name": "Test User",
            "date_of_birth": "1995-05-15",
            "gender": "male",
            "religion": "Hindu",
            "caste": "Brahmin",
            "sub_caste": "Smartha",
            "about_me": "Automated test profile."
        }
        res = await client.put(f"{BASE_URL}/profiles/me/basic", json=profile_data, headers=headers, timeout=10.0)
        if res.status_code == 200:
            print("✅ Profile Update Successful")
        else:
            print(f"❌ Profile Update Failed: {res.text}")

        # 3. TEST HOROSCOPE UPDATE (For Astrology)
        print("3. Testing Horoscope Update (For Astrology)...")
        horoscope_data = {
            "manglik_status": "no",
            "rasi": "Simha",
            "nakshatra": "Magha"
        }
        res = await client.put(f"{BASE_URL}/profiles/me/horoscope", json=horoscope_data, headers=headers, timeout=10.0)
        if res.status_code == 200:
            print("✅ Horoscope Update Successful")
        else:
            print(f"❌ Horoscope Update Failed: {res.text}")

        # 4. TEST DEEP ASTROLOGY MATCH
        print("4. Testing Deep Astrology (36 Points)...")
        astro_data = {"user_id": user_id}
        res = await client.post(f"{BASE_URL}/ai/astrology", json=astro_data, headers=headers, timeout=10.0)
        if res.status_code == 200:
            print(f"✅ Astrology API Successful. Score: {res.json()['data']['ashtakoot_score']}/36")
        else:
            print(f"❌ Astrology API Failed: {res.text}")

        # 5. TEST PHOTO UPLOAD URL GENERATION
        print("5. Testing Photo Upload URL Generation...")
        photo_data = {"file_name": "test_photo.jpg", "file_type": "image/jpeg"}
        res = await client.post(f"{BASE_URL}/profiles/me/photos/upload-url", json=photo_data, headers=headers, timeout=10.0)
        if res.status_code == 200:
            print("✅ Photo Upload URL Generated Successfully")
        else:
            print(f"❌ Photo Upload URL Failed: {res.text}")

        print("\n--- All Tests Completed! ---")