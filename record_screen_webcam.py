import os
import subprocess
import time
import signal
import sys

# ======== CONFIG ========
FFMPEG_PATH = r"C:\ffmpeg\bin\ffmpeg.exe"  # path to ffmpeg.exe


# Change output directory to project folder

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(PROJECT_DIR, "output")

os.makedirs(OUTPUT_DIR, exist_ok=True)

timestamp = time.strftime("%Y%m%d_%H%M%S")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, f"recording_{timestamp}.mp4")

# Replace with your actual devices (check with: ffmpeg -list_devices true -f dshow -i dummy)
WEBCAM_NAME = "Full HD 1080P PC Camera"
MIC_NAME = "Microphone (Conexant ISST Audio)"

FRAME_RATE = 30
OVERLAY_POSITION = "W-w-10:H-h-10"  # bottom-right corner

# ======== DEVICE VALIDATION ========
def list_available_devices():
    """List all available audio and video devices"""
    print("🔍 Checking available devices...")
    try:
        result = subprocess.run([
            FFMPEG_PATH, 
            "-list_devices", "true", 
            "-f", "dshow", 
            "-i", "dummy"
        ], capture_output=True, text=True, timeout=10)
        
        return result.stderr
    except subprocess.TimeoutExpired:
        print("❌ Device listing timed out")
        return ""
    except Exception as e:
        print(f"❌ Error listing devices: {e}")
        return ""

def validate_devices():
    """Check if specified webcam and microphone exist"""
    device_list = list_available_devices()
    
    if not device_list:
        print("❌ Could not retrieve device list")
        return False
    
    print("\n" + "="*50)
    print("AVAILABLE DEVICES:")
    print("="*50)
    
    # Extract and display available devices
    lines = device_list.split('\n')
    video_devices = []
    audio_devices = []
    
    for line in lines:
        line = line.strip()
        if '"' in line:
            device_name = line.split('"')[1]
            if "video" in line.lower():
                video_devices.append(device_name)
                print(f"📹 Video: {device_name}")
            elif "audio" in line.lower():
                audio_devices.append(device_name)
                print(f"🎙️ Audio: {device_name}")
    
    print("="*50)
    
    # Check if our devices exist
    webcam_found = WEBCAM_NAME in video_devices
    mic_found = MIC_NAME in audio_devices
    
    print(f"\n✅ Webcam '{WEBCAM_NAME}' found: {webcam_found}")
    print(f"✅ Microphone '{MIC_NAME}' found: {mic_found}")
    
    if not webcam_found:
        print(f"❌ Webcam not found. Available webcams: {video_devices}")
    
    if not mic_found:
        print(f"❌ Microphone not found. Available microphones: {audio_devices}")
    
    return webcam_found and mic_found

def test_device_access():
    """Test if we can actually access the devices"""
    print("\n🔧 Testing device access...")
    
    # Test webcam access
    try:
        webcam_test = subprocess.run([
            FFMPEG_PATH, "-y",
            "-f", "dshow",
            "-i", f"video={WEBCAM_NAME}",
            "-t", "1",  # 1 second test
            "-f", "null", "-"
        ], capture_output=True, text=True, timeout=5)
        
        if webcam_test.returncode == 0:
            print("✅ Webcam access: OK")
        else:
            print("❌ Webcam access: FAILED")
            return False
    except Exception as e:
        print(f"❌ Webcam test error: {e}")
        return False
    
    # Test microphone access
    try:
        mic_test = subprocess.run([
            FFMPEG_PATH, "-y",
            "-f", "dshow", 
            "-i", f"audio={MIC_NAME}",
            "-t", "1",  # 1 second test
            "-f", "null", "-"
        ], capture_output=True, text=True, timeout=5)
        
        if mic_test.returncode == 0:
            print("✅ Microphone access: OK")
        else:
            print("❌ Microphone access: FAILED")
            return False
    except Exception as e:
        print(f"❌ Microphone test error: {e}")
        return False
    
    return True

# ======== BUILD FFMPEG COMMAND ========
def build_ffmpeg_command():
    """Build the FFmpeg command with device validation"""
    return [
        FFMPEG_PATH,
        "-y",
        "-f", "gdigrab",
        "-framerate", str(FRAME_RATE),
        "-i", "desktop",
        "-f", "dshow",
        "-i", f"video={WEBCAM_NAME}:audio={MIC_NAME}",
        "-filter_complex", f"[1:v]scale=320:240[cam];[0:v][cam]overlay={OVERLAY_POSITION}",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", 
        "-b:a", "192k",
        "-movflags", "+faststart",
        OUTPUT_FILE
    ]

# ======== RUN FFMPEG ========
def main():
    print("🎥 Starting combined screen + webcam + audio recording...")
    print("➡ Press Ctrl+C to stop.\n")
    
    # Step 1: Validate device names
    if not validate_devices():
        print("\n❌ ERROR: Required devices not found!")
        print("Please update WEBCAM_NAME and MIC_NAME in the script.")
        print("Run this command to see all devices:")
        print(f'"{FFMPEG_PATH}" -list_devices true -f dshow -i dummy')
        sys.exit(1)
    
    # Step 2: Test device access
    if not test_device_access():
        print("\n❌ ERROR: Cannot access one or more devices!")
        print("Possible reasons:")
        print("  • Device is in use by another application")
        print("  • Device permissions are denied")
        print("  • Device drivers need updating")
        sys.exit(1)
    
    # Step 3: Build and run FFmpeg command
    ffmpeg_cmd = build_ffmpeg_command()
    
    print(f"\n🚀 Starting recording...")
    print(f"📁 Output: {OUTPUT_FILE}")
    print("="*50)
    
    start_time = time.time()
    
    try:
        process = subprocess.Popen(ffmpeg_cmd)
        
        # Monitor process
        while process.poll() is None:
            time.sleep(0.5)
            
        # Check if FFmpeg exited with error
        if process.returncode != 0 and process.returncode != 255:  # 255 is normal exit with 'q'
            print(f"\n❌ FFmpeg exited with error code: {process.returncode}")
            return
            
    except KeyboardInterrupt:
        print("\n⏹️ Stopping recording gracefully...")
        try:
            # Send "q" to ffmpeg's stdin (this triggers safe stop)
            process.communicate(input=b"q", timeout=10)
        except subprocess.TimeoutExpired:
            print("⚠️ FFmpeg didn't stop gracefully, forcing termination...")
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
        except Exception as e:
            print(f"⚠️ Error during shutdown: {e}")
            process.terminate()
    
    duration = time.time() - start_time
    print(f"\n✅ Recording saved to: {OUTPUT_FILE}")
    print(f"🕒 Duration: {duration:.1f} seconds")

if __name__ == "__main__":
    main()
