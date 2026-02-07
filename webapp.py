import streamlit as st
from PIL import Image, ImageOps, ImageFile  # <--- Added ImageFile
import io
import zipfile
import random
import os 

# --- CRITICAL FIX FOR OSERROR ---
# This tells the system to load images even if they are missing end-of-file markers
# (Common with phone photos or web uploads)
ImageFile.LOAD_TRUNCATED_IMAGES = True 

# --- CONFIGURATION ---
st.set_page_config(page_title="SnapBatch Pro Web", page_icon="📸", layout="wide")

# --- FUNNY TEXTS ---
tips = [
    "💡 Tip: Lowering quality to 80% saves huge space.",
    "💡 Tip: 'Fit to TV' helps vertical photos look good on screens.",
    "💡 Info: We process files in memory. Nothing is saved to a server.",
    "Let's make some digital space!",
    "Compressing pixels... please wait.",
    "Your hard drive will thank you."
]

# --- SIDEBAR SETTINGS ---
with st.sidebar:
    st.title("📸 SnapBatch Pro")
    st.markdown("### Settings")
    
    target_width = st.number_input("Max Width (px)", value=1920, step=100)
    quality = st.slider("JPEG Quality", 10, 100, 90)
    fit_screen = st.checkbox("Fit to TV (16:9)", value=False)
    force_jpg = st.checkbox("Force convert to JPG", value=True)
    
    st.markdown("---")
    st.write("v1.1 Web Edition (Stable)")

# --- MAIN INTERFACE ---
st.title("Image Batch Processor")
st.write("Select images, process them, and download a ZIP file.")

# 1. FILE UPLOADER
uploaded_files = st.file_uploader("Drop images here", type=['png', 'jpg', 'jpeg', 'webp', 'bmp'], accept_multiple_files=True)

if uploaded_files:
    st.success(f"Loaded {len(uploaded_files)} images.")
    
    # Preview the first few
    with st.expander("👁️ Preview Uploaded Images", expanded=False):
        cols = st.columns(5)
        # Limit preview to first 5 to save memory/time
        for i, file in enumerate(uploaded_files[:5]):
            try:
                # Reset file pointer to ensure we read from start
                file.seek(0)
                img = Image.open(file)
                cols[i].image(img, caption=file.name, use_container_width=True)
            except Exception as e:
                cols[i].error(f"Error loading preview: {file.name}")

    # 2. PROCESS BUTTON
    if st.button("🚀 Start Batch Process", type="primary"):
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Buffer to store the ZIP file in memory
        zip_buffer = io.BytesIO()
        
        with zipfile.ZipFile(zip_buffer, "w") as zf:
            total = len(uploaded_files)
            
            for i, uploaded_file in enumerate(uploaded_files):
                # Update status
                status_text.text(f"Processing {uploaded_file.name}...")
                progress_bar.progress((i + 1) / total)
                
                try:
                    # Reset file pointer again before processing
                    uploaded_file.seek(0)
                    
                    # Load Image
                    image = Image.open(uploaded_file)
                    image = ImageOps.exif_transpose(image) # Fix rotation
                    
                    # --- RESIZE LOGIC ---
                    if fit_screen:
                        target_height = int(target_width / 1.777)
                        image.thumbnail((target_width, target_height), Image.Resampling.LANCZOS)
                    else:
                        width_percent = (target_width / float(image.size[0]))
                        if width_percent < 1:
                            new_height = int((float(image.size[1]) * float(width_percent)))
                            image = image.resize((target_width, new_height), Image.Resampling.LANCZOS)
                    
                    # Convert to RGB if needed
                    if force_jpg or image.mode in ("RGBA", "P"):
                        image = image.convert("RGB")
                        file_ext = ".jpg"
                    else:
                        # Requires 'import os'
                        file_ext = os.path.splitext(uploaded_file.name)[1]

                    # Save to Memory Buffer
                    img_buffer = io.BytesIO()
                    save_format = "JPEG" if file_ext.lower() in ['.jpg', '.jpeg'] else "PNG"
                    
                    # Optimization parameters
                    if save_format == "JPEG":
                        image.save(img_buffer, format=save_format, quality=quality, optimize=True)
                    else:
                        image.save(img_buffer, format=save_format, optimize=True)
                    
                    # Add to ZIP
                    clean_name = os.path.splitext(uploaded_file.name)[0] + file_ext
                    zf.writestr(clean_name, img_buffer.getvalue())
                    
                except Exception as e:
                    st.error(f"Error processing {uploaded_file.name}: {e}")

        # Finalize
        progress_bar.progress(100)
        status_text.text(random.choice(tips))
        
        # 3. DOWNLOAD BUTTON
        st.balloons()
        st.download_button(
            label="💾 Download Processed Images (ZIP)",
            data=zip_buffer.getvalue(),
            file_name="SnapBatch_Output.zip",
            mime="application/zip",
            type="primary"
        )

else:
    st.info("👆 Please upload images to begin.")