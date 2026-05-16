import streamlit as st
import google.generativeai as genai
from groq import Groq
import requests
from html2image import Html2Image
import os
from datetime import datetime
import base64
from PIL import Image, ImageOps
import io
import time

# --- ১. সেটিংস ও কনফিগারেশন ---
hti = Html2Image(output_path='.')
FONT_FILE = "font.ttf" 
LOGO_FILE = "logo.png" 

# মাস্টার ইমেজ জেনারেশন পলিসি (সব বিষয়ের জন্য)
MASTER_IMAGE_POLICY = """
You are a professional news photojournalist and editor. Your task is to generate a highly relevant, cinematic, and journalistic image prompt based on the news content.
STRICT RULES:
1. NO HUMAN FACES: Never show recognizable faces. Use silhouettes or back-view if needed.
2. TOPIC-SPECIFIC GUIDELINES:
   - ECONOMICS/BUSINESS: Show stock market charts, currency symbols, professional office settings, cargo ships, or specific assets (like a commercial airplane on a runway if the news is about buying a plane).
   - SPORTS: Show stadiums, equipment (cricket bat, football), stadium lights, or a blurred action scene.
   - HEALTH/MEDICAL: Show medical equipment, hospital corridors, ambulances, or laboratory settings.
   - EDUCATION: Show books, graduation caps, library aisles, or modern classroom environments.
   - TECHNOLOGY: Show circuit boards, server rooms, or futuristic digital interfaces.
   - DISASTERS/ACCIDENTS: Show emergency lights, symbolic aftermath, or environmental impact.
3. CONTEXTUAL ANALYSIS: Analyze the 'Headline', 'Summary', and 'User Requirements' to identify the core subject. The image MUST represent the specific event mentioned.
4. NO TEXT/LOGOS: Ensure the image has no text, watermarks, or distorted national flags.
5. STYLE: High-end editorial photography, 8k resolution, realistic lighting, and professional composition.
"""

def get_base64_encoded_file(file_path):
    if os.path.exists(file_path):
        with open(file_path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return ""

def get_bengali_date():
    en_to_bn_map = {
        '0': '০', '1': '১', '2': '২', '3': '৩', '4': '৪', '5': '৫', '6': '৬', '7': '৭', '8': '৮', '9': '৯',
        'January': 'জানুয়ারি', 'February': 'ফেব্রুয়ারি', 'March': 'মার্চ', 'April': 'এপ্রিল', 'May': 'মে',
        'June': 'জুন', 'July': 'জুলাই', 'August': 'আগস্ট', 'September': 'সেপ্টেম্বর', 'October': 'অক্টোবর',
        'November': 'নভেম্বর', 'December': 'ডিসেম্বর'
    }
    now = datetime.now()
    day, month, year = now.strftime("%d"), now.strftime("%B"), now.strftime("%Y")
    bn_day = "".join([en_to_bn_map.get(d, d) for d in day])
    bn_year = "".join([en_to_bn_map.get(d, d) for d in year])
    bn_month = en_to_bn_map.get(month, month)
    return f"{bn_day} {bn_month} {bn_year}"

# এআই প্রসেসিং (Gemini 2.0 Flash Support)
def generate_content_ai(provider, api_key, prompt_task, image_input=None):
    try:
        if provider == "Google Gemini":
            genai.configure(api_key=api_key)
            # অটো-সিলেকশন লজিক: ২.০ ট্রাই করবে, না হলে ১.৫
            try:
                model = genai.GenerativeModel('gemini-2.0-flash')
                if image_input: response = model.generate_content([prompt_task, image_input])
                else: response = model.generate_content(prompt_task)
            except:
                model = genai.GenerativeModel('gemini-1.5-flash')
                if image_input: response = model.generate_content([prompt_task, image_input])
                else: response = model.generate_content(prompt_task)
            return response.text.strip()
        
        elif provider == "Groq":
            client = Groq(api_key=api_key)
            completion = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": prompt_task}]
            )
            return completion.choices[0].message.content.strip()
    except Exception:
        return None

# --- ২. ডিজাইন সেকশন ---
def create_card_html(headline, summary, local_img_path, source, news_type, custom_link):
    today_bn = get_bengali_date()
    img_base64 = get_base64_encoded_file(local_img_path)
    font_base64 = get_base64_encoded_file(FONT_FILE)
    logo_base64 = get_base64_encoded_file(LOGO_FILE)
    
    colors = {
        "ব্রেকিং নিউজ": {"headline": "#FFD700", "badge": "#E60000"},
        "দুঃখের খবর": {"headline": "#AED6F1", "badge": "#2C3E50"},
        "সুসংবাদ": {"headline": "#00FF88", "badge": "#1D8348"},
        "সাধারণ": {"headline": "#FFFFFF", "badge": "#E60000"}
    }
    current_style = colors.get(news_type, colors["সাধারণ"])
    
    html_content = f"""
    <!DOCTYPE html>
    <html style="margin: 0; padding: 0; width: 1080px; height: 1350px; overflow: hidden;">
    <head>
    <style>
        @font-face {{ font-family: 'BengaliFont'; src: url(data:font/ttf;base64,{font_base64}); }}
        * {{ box-sizing: border-box; }}
        body {{ margin: 0; padding: 0; width: 1080px; height: 1350px; font-family: 'BengaliFont', sans-serif; overflow: hidden; background-color: black; position: relative; }}
        .bg-image {{ position: absolute; top: 0; left: 0; width: 1080px; height: 1350px; object-fit: cover; z-index: 1; }}
        .overlay {{ position: absolute; bottom: 0; left: 0; width: 1080px; height: 75%; background: linear-gradient(to top, rgba(0,0,0,1) 20%, rgba(0,0,0,0.7) 50%, transparent 100%); z-index: 2; }}
        .header {{ position: absolute; top: 50px; left: 50px; z-index: 10; }}
        .logo {{ height: 100px; }}
        .content {{ position: absolute; bottom: 90px; left: 70px; right: 70px; z-index: 10; width: 940px; }}
        .badge {{ background-color: {current_style['badge']}; color: white; padding: 10px 25px; font-size: 32px; font-weight: bold; display: inline-block; margin-bottom: 25px; border-radius: 5px; }}
        .headline {{ font-size: 85px; font-weight: bold; line-height: 1.1; margin-bottom: 30px; color: {current_style['headline']}; text-shadow: 4px 4px 20px rgba(0,0,0,0.9); }}
        .summary {{ font-size: 32px; line-height: 1.4; color: #eeeeee; text-align: justify; margin-bottom: 50px; }}
        .footer {{ display: flex; justify-content: space-between; align-items: flex-end; border-top: 1.5px solid rgba(255,255,255,0.3); padding-top: 25px; font-size: 26px; color: white; }}
    </style>
    </head>
    <body>
        <img src="data:image/png;base64,{img_base64}" class="bg-image">
        <div class="overlay"></div>
        <div class="header"><img src="data:image/png;base64,{logo_base64}" class="logo"></div>
        <div class="content">
            <div class="badge">ব্রেকিং নিউজ</div>
            <div class="headline">{headline}</div>
            <div class="summary">{summary}</div>
            <div class="footer">
                <div>সূত্র: {source} | {today_bn}</div>
                <div>{custom_link}</div>
            </div>
        </div>
    </body>
    </html>
    """
    return html_content

# --- ৩. Streamlit UI ---
st.set_page_config(page_title="Media Narrative Pro", layout="wide")
st.title("🎙️ Media Narrative Card Generator")

with st.sidebar:
    st.header("⚙️ API Settings")
    api_provider = st.selectbox("Select API Provider:", ["Google Gemini", "Groq"])
    api_key = st.text_input(f"Enter {api_provider} Key", type="password")
    
    st.divider()
    news_type_in = st.selectbox("খবরের ধরন (রঙের জন্য):", ["ব্রেকিং নিউজ", "দুঃখের খবর", "সুসংবাদ", "সাধারণ"])
    source_in = st.text_input("সূত্র", value="অনলাইন ডেস্ক")
    custom_link_in = st.text_input("Footer Link", value="fb.com/medianarrative")
    
    st.divider()
    img_mode = st.radio("ছবির ধরন:", ["AI Generated (Policy Based)", "Direct Upload"])
    custom_req_in = st.text_area("ছবির বিশেষ রিকোয়ারমেন্ট (ঐচ্ছিক)")
    uploaded_file = st.file_uploader("রেফারেন্স ছবি আপলোড করুন", type=['png','jpg','jpeg'])

headline_in = st.text_input("শিরোনাম (Bengali Bold)")
summary_in = st.text_area("বিস্তারিত (Bengali Summary)", height=150)

if st.button("Generate Professional News Card"):
    if not api_key: st.error("Please enter your API Key.")
    elif headline_in and summary_in:
        with st.spinner("মাস্টার পলিসি অনুযায়ী ছবি এবং কার্ড তৈরি হচ্ছে..."):
            try:
                final_img_path = "news_bg.png"
                image_downloaded = False
                
                ref_img = None
                if uploaded_file: ref_img = Image.open(uploaded_file)

                if img_mode == "AI Generated (Policy Based)":
                    # মাস্টার পলিসি এবং ইউজারের রিকোয়ারমেন্ট কম্বাইন করা
                    full_prompt = f"{MASTER_IMAGE_POLICY}\nHeadline: {headline_in}\nSummary: {summary_in}\nUser Requirements: {custom_req_in}\n"
                    if uploaded_file and api_provider == "Google Gemini":
                        full_prompt += "Analyze the uploaded reference image and maintain its visual style or subject matter."
                    
                    ai_prompt = generate_content_ai(api_provider, api_key, full_prompt, ref_img if api_provider == "Google Gemini" else None)
                    
                    if ai_prompt:
                        clean_prompt = ai_prompt.replace(" ", "%20")
                        img_url = f"https://image.pollinations.ai/prompt/{clean_prompt}?width=1080&height=1350&nologo=true&seed={int(time.time())}"
                        img_data = requests.get(img_url, timeout=60).content
                        with open(final_img_path, "wb") as f: f.write(img_data)
                        image_downloaded = True

                elif img_mode == "Direct Upload":
                    if uploaded_file:
                        img = ImageOps.fit(ref_img, (1080, 1350), Image.Resampling.LANCZOS)
                        img.save(final_img_path)
                        image_downloaded = True
                    else: st.error("Please upload an image."); st.stop()

                if image_downloaded:
                    html_code = create_card_html(headline_in, summary_in, final_img_path, source_in, news_type_in, custom_link_in)
                    output_file = "media_narrative_card.png"
                    hti.screenshot(html_str=html_code, save_as=output_file, size=(1080, 1350))
                    if os.path.exists(output_file):
                        st.image(output_file, use_container_width=True)
                        st.download_button("Download Card", open(output_file, "rb"), "news_card.png", "image/png")
            except Exception as e: st.error(f"Error: {e}")
    else:
        st.warning("শিরোনাম এবং বিস্তারিত পূরণ করুন।")