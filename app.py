import streamlit as st
import requests, json, subprocess, wave, os, tempfile
from google import genai
from google.genai import types

st.set_page_config(page_title="AI Video Banao", page_icon="🎬")
st.markdown("<h1 style='text-align:center;color:#14532d'>🎬 AI Video Banao</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center;color:#555'>Sirf topic likho, script, awaz aur clip khud lag jayegi</p>", unsafe_allow_html=True)

gkey = st.text_input("Gemini chabi * lazmi", type="password")
pixkey = st.text_input("Pixabay chabi (optional)", type="password")
pexkey = st.text_input("Pexels chabi (optional)", type="password")
topic = st.text_area("Video ka topic", placeholder="Maslan: Bachon ke liye Qurani Arabi class ke naye dakhle")
kisam = st.selectbox("Video ki kisam",
    ["Islamic", "Madrasa / School Admission", "Motivational",
     "Business / Dukaan", "Khana / Recipe", "Safar / Travel", "Aam maloomat"])
col1, col2 = st.columns(2)
scene_ginti = col1.slider("Kitne scene", 3, 8, 4)
awaz_naam = col2.selectbox("Awaz", ["Kore", "Puck", "Charon", "Fenrir", "Aoede"])

def clip_pixabay(key, lafz):
    q = lafz.replace(" ", "+")
    v = requests.get(f"https://pixabay.com/api/videos/?key={key}&q={q}&per_page=3").json()
    return v["hits"][0]["videos"]["medium"]["url"] if v.get("hits") else None

def clip_pexels(key, lafz):
    v = requests.get("https://api.pexels.com/videos/search",
        headers={"Authorization": key},
        params={"query": lafz, "per_page": 1, "orientation": "portrait"}).json()
    return v["videos"][0]["video_files"][0]["link"] if v.get("videos") else None

if st.button("Video Banao", type="primary", use_container_width=True):
    if not gkey or not topic:
        st.error("Gemini chabi aur topic lazmi hai")
        st.stop()
    with st.spinner("Video ban rahi hai, 2-3 minute lagenge..."):
        kaam = tempfile.mkdtemp()
        client = genai.Client(api_key=gkey)
        prompt = f"""Tum professional video director ho.
Video ki kisam: {kisam}. Topic: {topic}
Sirf JSON do, aur kuch nahi. {scene_ginti} scene hon:
[{{"urdu": "Urdu jumla", "search": "english search words for stock video"}}]"""
        r = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
        scenes = json.loads(r.text.strip().replace("```json","").replace("```",""))
        parts = []
        for i, s in enumerate(scenes):
            st.write(f"Scene {i+1}: {s['urdu']}")
            a = client.models.generate_content(
                model="gemini-3.8-flash-tts",
                contents="Pur-asar Urdu me parho: " + s["urdu"],
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=awaz_naam)))))
            pcm = a.candidates[0].content.parts[0].inline_data.data
            awaz = os.path.join(kaam, f"a{i}.wav")
            with wave.open(awaz, "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
            link = None
            if pixkey: link = clip_pixabay(pixkey, s["search"])
            if not link and pexkey: link = clip_pexels(pexkey, s["search"])
            hissa = os.path.join(kaam, f"p{i}.mp4")
            if link:
                clipfile = os.path.join(kaam, f"v{i}.mp4")
                open(clipfile, "wb").write(requests.get(link).content)
                subprocess.run(f"ffmpeg -y -stream_loop -1 -i {clipfile} -i {awaz} "
                    f"-vf scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280 "
                    f"-c:v libx264 -c:a aac -shortest {hissa}", shell=True, capture_output=True)
            else:
                subprocess.run(f"ffmpeg -y -f lavfi -i color=c=0x14532d:s=720x1280:r=25 -i {awaz} "
                    f"-c:v libx264 -c:a aac -shortest {hissa}", shell=True, capture_output=True)
            parts.append(f"file '{hissa}'")
        listfile = os.path.join(kaam, "list.txt")
        open(listfile, "w").write("\n".join(parts))
        final = os.path.join(kaam, "video.mp4")
        subprocess.run(f"ffmpeg -y -f concat -safe 0 -i {listfile} -c copy {final}",
                       shell=True, capture_output=True)
        st.success("Video tayyar hai!")
        st.video(final)
        st.download_button("Video Download Karo", open(final,"rb"), "video.mp4")