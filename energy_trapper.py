
import pygame
import random
import math
import struct
import threading
import speech_recognition as sr
import pyttsx3
from gtts import gTTS
import os
import threading
import tempfile


# --------------------------------------------------
# INITIALIZATION
# --------------------------------------------------

pygame.init()

try:
    pygame.mixer.init()
except:
    pass

WIDTH = 1100
HEIGHT = 700

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Energy Trapper - Smart Voice Assistant")

clock = pygame.time.Clock()

title_font = pygame.font.SysFont("Nirmala UI", 32, bold=True)
font = pygame.font.SysFont("Nirmala UI", 21)
small_font = pygame.font.SysFont("Nirmala UI", 16)

WHITE = (255, 255, 255)
YELLOW = (255, 220, 40)
BLUE = (35, 100, 180)
DARK = (12, 22, 43)
PANEL = (25, 43, 70)
GREEN = (50, 220, 130)
GREY = (150, 165, 185)
CYAN = (50, 220, 255)
RED = (230, 75, 75)

# --------------------------------------------------
# SIMULATION DATA
# --------------------------------------------------

capture_events = 0
captured_energy = 0.0
stored_energy = 0.0
battery_level = 0

lightning_active = False
lightning_timer = 0
flash_timer = 0

particles = []
cloud_offset = 0

# --------------------------------------------------
# VOICE ASSISTANT DATA
# --------------------------------------------------

languages = {
    "English": {
        "code": "en-IN",
        "name": "English"
    },
    "Kannada": {
        "code": "kn-IN",
        "name": "Kannada"
    },
    "Hindi": {
        "code": "hi-IN",
        "name": "Hindi"
    }
}

selected_language = "English"

assistant_message = (
    "Hello! I am Energy Trapper. "
    "Select a language and click LISTEN TO ME."
)

recognized_text = "Your spoken question will appear here."

listening = False
voice_status = "Voice assistant ready."
voice_lock = threading.Lock()

# --------------------------------------------------
# THUNDER SOUND
# --------------------------------------------------

thunder_sound = None

try:
    sample_rate = 22050
    duration = 1.2
    sound_data = bytearray()

    for i in range(int(sample_rate * duration)):
        progress = i / sample_rate
        volume = max(0, 1 - progress / duration)
        noise = random.uniform(-1, 1)
        wave = math.sin(progress * 45) * 0.5

        value = int((noise * 0.65 + wave) * volume * 10000)
        value = max(-32768, min(32767, value))

        sound_data.extend(struct.pack("<h", value))

    thunder_sound = pygame.mixer.Sound(buffer=bytes(sound_data))

except:
    thunder_sound = None


# --------------------------------------------------
# DRAWING FUNCTIONS
# --------------------------------------------------

def draw_text(text, x, y, color=WHITE, font_type=font):
    image = font_type.render(str(text), True, color)
    screen.blit(image, (x, y))


def draw_button(text, x, y, width, height, color=BLUE):

    pygame.draw.rect(
        screen, color, (x, y, width, height),
        border_radius=10
    )

    pygame.draw.rect(
        screen, CYAN, (x, y, width, height),
        2, border_radius=10
    )

    image = small_font.render(text, True, WHITE)

    screen.blit(
        image,
        (
            x + (width - image.get_width()) // 2,
            y + (height - image.get_height()) // 2
        )
    )


def draw_cloud(x, y):

    color = (75, 90, 115)

    pygame.draw.circle(screen, color, (x, y), 35)
    pygame.draw.circle(screen, color, (x + 35, y - 15), 42)
    pygame.draw.circle(screen, color, (x + 75, y), 35)

    pygame.draw.rect(
        screen, color, (x - 5, y, 85, 30)
    )


def draw_tower():

    pygame.draw.line(
        screen, GREY, (390, 510), (650, 510), 4
    )

    pygame.draw.line(
        screen, CYAN, (510, 260), (465, 510), 4
    )

    pygame.draw.line(
        screen, CYAN, (510, 260), (555, 510), 4
    )

    pygame.draw.line(
        screen, CYAN, (465, 510), (555, 510), 4
    )

    pygame.draw.line(
        screen, CYAN, (480, 420), (540, 420), 3
    )

    pygame.draw.line(
        screen, CYAN, (490, 360), (530, 360), 3
    )

    pygame.draw.line(
        screen, YELLOW, (510, 260), (510, 230), 5
    )

    pygame.draw.circle(screen, YELLOW, (510, 225), 7)

    draw_text(
        "CAPTURE TOWER", 430, 525, CYAN, small_font
    )


def draw_lightning():

    points = [
        (510, 225),
        (485, 280),
        (520, 280),
        (485, 350),
        (515, 350),
        (475, 425)
    ]

    pygame.draw.lines(
        screen, YELLOW, False, points, 7
    )


def draw_battery():

    x = 790
    y = 315
    width = 170
    height = 100

    pygame.draw.rect(
        screen, WHITE, (x, y, width, height),
        4, border_radius=8
    )

    pygame.draw.rect(
        screen, WHITE, (x + width, y + 30, 12, 40)
    )

    fill_width = int((width - 12) * battery_level / 100)

    if fill_width > 0:
        pygame.draw.rect(
            screen,
            GREEN,
            (x + 6, y + 6, fill_width, height - 12),
            border_radius=5
        )

    draw_text("ENERGY STORAGE", 790, 280, CYAN, small_font)

    draw_text(
        str(battery_level) + "%",
        835, 430, GREEN, title_font
    )


def draw_particles():

    for particle in particles:
        pygame.draw.circle(
            screen,
            CYAN,
            (int(particle[0]), int(particle[1])),
            6
        )


def create_particles():

    for i in range(15):
        particles.append([
            555 + random.randint(-10, 10),
            470 + random.randint(-10, 10)
        ])


def update_particles():

    global particles

    for particle in particles:
        particle[0] += 5
        particle[1] += random.uniform(-1.5, 1.5)

    particles = [
        p for p in particles if p[0] < 790
    ]


# --------------------------------------------------
# LIGHTNING CAPTURE SIMULATION
# --------------------------------------------------

def capture_lightning():

    global capture_events
    global captured_energy
    global stored_energy
    global battery_level
    global lightning_active
    global lightning_timer
    global flash_timer

    if battery_level >= 100:
        return

    capture_events += 1

    # Illustrative simulation values only
    captured = 12.5
    stored = 9.4

    captured_energy += captured

    added_battery = min(15, 100 - battery_level)
    battery_level += added_battery

    stored_energy = min(
        capture_events * stored,
        (battery_level / 15) * stored
    )

    lightning_active = True
    lightning_timer = 30
    flash_timer = 8

    create_particles()

    if thunder_sound:
        try:
            thunder_sound.play()
        except:
            pass


# --------------------------------------------------
# MULTILINGUAL ANSWERS
# --------------------------------------------------

def get_answer(question):

    global battery_level
    global captured_energy
    global stored_energy

    q = question.lower()

    # Common words and keywords in all three languages
    battery_words = [
        "battery", "charge", "level", "ಬ್ಯಾಟರಿ",
        "ಚಾರ್ಜ್", "ಮಟ್ಟ", "बैटरी", "चार्ज",
        "स्तर"
    ]

    energy_words = [
        "energy", "electricity", "power",
        "ಶಕ್ತಿ", "ವಿದ್ಯುತ್", "ऊर्जा", "बिजली",
        "पावर"
    ]

    safety_words = [
        "safety", "safe", "thunderstorm", "lightning",
        "ಸುರಕ್ಷತೆ", "ಮಿಂಚು", "ಗುಡುಗು",
        "सुरक्षा", "बिजली", "आकाशीय बिजली",
        "तूफान"
    ]

    outdoor_words = [
        "outdoor", "outside", "tree", "ಹೊರಗೆ",
        "ಮರ", "बाहर", "पेड़"
    ]

    indoor_words = [
        "indoor", "inside", "home", "ಮನೆ",
        "ಒಳಗೆ", "घर", "अंदर"
    ]

    how_words = [
        "how", "work", "works", "process",
        "ಹೇಗೆ", "ಕೆಲಸ", "कैसे", "काम"
    ]

    if any(word in q for word in battery_words):

        if selected_language == "English":
            return (
                f"Your simulated battery level is {battery_level} percent. "
                "You can capture more energy using the simulation button."
            )

        elif selected_language == "Kannada":
            return (
                f"ನಿಮ್ಮ ಸಿಮ್ಯುಲೇಶನ್ ಬ್ಯಾಟರಿ ಮಟ್ಟ {battery_level} ಪ್ರತಿಶತ. "
                "ಇನ್ನಷ್ಟು ಶಕ್ತಿಯನ್ನು ಸಂಗ್ರಹಿಸಲು ಸಿಮ್ಯುಲೇಟ್ ಲೈಟ್ನಿಂಗ್ "
                "ಬಟನ್ ಒತ್ತಿರಿ."
            )

        else:
            return (
                f"आपकी सिमुलेशन बैटरी का स्तर {battery_level} प्रतिशत है। "
                "अधिक ऊर्जा के लिए सिमुलेट लाइटनिंग बटन दबाएं।"
            )

    elif any(word in q for word in energy_words):

        if selected_language == "English":
            return (
                f"You have captured {captured_energy:.1f} kilowatt hours "
                f"and stored {stored_energy:.1f} kilowatt hours "
                "in this simulation."
            )

        elif selected_language == "Kannada":
            return (
                f"ಈ ಸಿಮ್ಯುಲೇಶನ್‌ನಲ್ಲಿ ನೀವು {captured_energy:.1f} "
                f"ಕಿಲೋವ್ಯಾಟ್ ಗಂಟೆಗಳ ಶಕ್ತಿಯನ್ನು ಸೆರೆಹಿಡಿದಿದ್ದೀರಿ. "
                f"ಸಂಗ್ರಹಿಸಿದ ಶಕ್ತಿ {stored_energy:.1f} ಕಿಲೋವ್ಯಾಟ್ ಗಂಟೆಗಳು."
            )

        else:
            return (
                f"इस सिमुलेशन में आपने {captured_energy:.1f} "
                f"किलोवाट घंटे ऊर्जा प्राप्त की है। "
                f"संग्रहीत ऊर्जा {stored_energy:.1f} किलोवाट घंटे है।"
            )

    elif any(word in q for word in outdoor_words):

        if selected_language == "English":
            return (
                "Move into a substantial enclosed building or "
                "a hard-topped vehicle. Stay away from trees, "
                "poles, water and open fields."
            )

        elif selected_language == "Kannada":
            return (
                "ಸುರಕ್ಷಿತ ಕಟ್ಟಡದ ಒಳಗೆ ಅಥವಾ ಗಟ್ಟಿಯಾದ ಮೇಲ್ಛಾವಣಿಯ "
                "ವಾಹನದೊಳಗೆ ಹೋಗಿ. ಮರಗಳು, ಕಂಬಗಳು ಮತ್ತು ನೀರಿನಿಂದ ದೂರವಿರಿ."
            )

        else:
            return (
                "किसी मजबूत बंद इमारत या छत वाली गाड़ी के अंदर जाएं। "
                "पेड़ों, खंभों और पानी से दूर रहें।"
            )

    elif any(word in q for word in indoor_words):

        if selected_language == "English":
            return (
                "Stay indoors. Avoid windows, doors, electrical "
                "appliances and plumbing during a thunderstorm."
            )

        elif selected_language == "Kannada":
            return (
                "ಮನೆಯ ಒಳಗೇ ಇರಿ. ಗುಡುಗು ಸಹಿತ ಮಳೆಯ ಸಮಯದಲ್ಲಿ "
                "ಕಿಟಕಿಗಳು, ಬಾಗಿಲುಗಳು ಮತ್ತು ವಿದ್ಯುತ್ ಉಪಕರಣಗಳಿಂದ ದೂರವಿರಿ."
            )

        else:
            return (
                "घर के अंदर रहें। तूफान के दौरान खिड़कियों, "
                "दरवाजों और बिजली के उपकरणों से दूर रहें।"
            )

    elif any(word in q for word in safety_words):

        if selected_language == "English":
            return (
                "During lightning, immediately seek shelter in "
                "a substantial building or enclosed vehicle. "
                "Wait 30 minutes after the last thunder before going outside."
            )

        elif selected_language == "Kannada":
            return (
                "ಮಿಂಚು ಕಾಣಿಸಿದಾಗ ತಕ್ಷಣ ಸುರಕ್ಷಿತ ಕಟ್ಟಡದ ಒಳಗೆ ಹೋಗಿ. "
                "ಕೊನೆಯ ಗುಡುಗಿನ ನಂತರ ಕನಿಷ್ಠ 30 ನಿಮಿಷ ಕಾಯಿರಿ."
            )

        else:
            return (
                "बिजली चमकने पर तुरंत किसी मजबूत इमारत या बंद वाहन "
                "में शरण लें। आखिरी गर्जना के बाद कम से कम "
                "30 मिनट तक बाहर न जाएं।"
            )

    elif any(word in q for word in how_words):

        if selected_language == "English":
            return (
                "Energy Trapper is a concept simulation. "
                "A lightning strike is illustrated at the tower. "
                "Particles represent energy moving into a simulated battery."
            )

        elif selected_language == "Kannada":
            return (
                "ಎನರ್ಜಿ ಟ್ರ್ಯಾಪರ್ ಒಂದು ಪರಿಕಲ್ಪನೆಯ ಸಿಮ್ಯುಲೇಶನ್ ಆಗಿದೆ. "
                "ಮಿಂಚು ಗೋಪುರಕ್ಕೆ ಬಡಿಯುವುದನ್ನು ತೋರಿಸಲಾಗುತ್ತದೆ. "
                "ಶಕ್ತಿಯ ಕಣಗಳು ಬ್ಯಾಟರಿಗೆ ಚಲಿಸುವುದನ್ನು ಸೂಚಿಸುತ್ತವೆ."
            )

        else:
            return (
                "एनर्जी ट्रैपर एक अवधारणा सिमुलेशन है। "
                "इसमें बिजली टावर पर गिरती हुई दिखाई जाती है "
                "और ऊर्जा कण बैटरी की ओर जाते हैं।"
            )

    # Default answer

    if selected_language == "English":
        return (
            "I can help with battery level, captured energy, "
            "how Energy Trapper works and lightning safety. "
            "Please ask me one of these questions."
        )

    elif selected_language == "Kannada":
        return (
            "ನಾನು ಬ್ಯಾಟರಿ ಮಟ್ಟ, ಸಂಗ್ರಹಿಸಿದ ಶಕ್ತಿ, "
            "ಎನರ್ಜಿ ಟ್ರ್ಯಾಪರ್ ಕಾರ್ಯವಿಧಾನ ಮತ್ತು ಮಿಂಚಿನ ಸುರಕ್ಷತೆಯ "
            "ಬಗ್ಗೆ ಸಹಾಯ ಮಾಡಬಹುದು. ದಯವಿಟ್ಟು ಪ್ರಶ್ನಿಸಿ."
        )

    else:
        return (
            "मैं बैटरी स्तर, प्राप्त ऊर्जा, एनर्जी ट्रैपर की कार्यप्रणाली "
            "और बिजली से सुरक्षा के बारे में बता सकता हूं। "
            "कृपया अपना प्रश्न पूछें।"
        )


# --------------------------------------------------
# SPEAK RESPONSE
# --------------------------------------------------



voice_lock = threading.Lock()

def speak_answer(message, language=None):
    if not message:
        return

    if language is None:
        language = selected_language

    language_codes = {
        "English": "en",
        "Kannada": "kn",
        "Hindi": "hi"
    }

    code = language_codes.get(language, "en")

    def generate_and_play():
        filename = None

        try:
            with voice_lock:
                # Create a unique temporary audio file
                temp_file = tempfile.NamedTemporaryFile(
                    suffix=".mp3",
                    delete=False
                )
                filename = temp_file.name
                temp_file.close()

                # Generate speech
                speech = gTTS(text=message, lang=code, slow=False)
                speech.save(filename)

                # Stop previous audio
                pygame.mixer.music.stop()

                # Play the new response
                pygame.mixer.music.load(filename)
                pygame.mixer.music.play()

        except Exception as error:
            print("Speech error:", error)

        finally:
            # Keep the file until playback has finished.
            if filename:
                def cleanup():
                    while pygame.mixer.music.get_busy():
                        pygame.time.wait(200)

                    pygame.mixer.music.unload()

                    try:
                        os.remove(filename)
                    except OSError:
                        pass

                threading.Thread(
                    target=cleanup,
                    daemon=True
                ).start()

    threading.Thread(
        target=generate_and_play,
        daemon=True
    ).start()



# --------------------------------------------------
# MICROPHONE LISTENING
# --------------------------------------------------

def listen_to_user():

    global listening
    global assistant_message
    global recognized_text
    global voice_status

    recognizer = sr.Recognizer()

    try:
        with sr.Microphone() as source:

            with voice_lock:
                voice_status = "Listening... Speak now!"

            recognizer.adjust_for_ambient_noise(
                source, duration=0.8
            )

            audio = recognizer.listen(
                source,
                timeout=8,
                phrase_time_limit=10
            )

        with voice_lock:
            voice_status = "Understanding your question..."

        language_code = languages[selected_language]["code"]

        question = recognizer.recognize_google(
            audio,
            language=language_code
        )

        with voice_lock:
            recognized_text = question
            voice_status = "Question recognized!"

        answer = get_answer(question)

        with voice_lock:
            assistant_message = answer
            voice_status = "Speaking..."

        speak_answer(answer)

        with voice_lock:
            voice_status = "Ready! Ask another question."

    except sr.WaitTimeoutError:

        with voice_lock:
            assistant_message = "I could not hear anything. Please try again."
            voice_status = "No speech detected."

    except sr.UnknownValueError:

        with voice_lock:
            assistant_message = "Sorry, I could not understand. Please speak clearly."
            voice_status = "Speech not recognized."

    except sr.RequestError:

        with voice_lock:
            assistant_message = "Speech recognition needs an internet connection."
            voice_status = "Internet connection problem."

    except Exception as error:

        with voice_lock:
            assistant_message = (
                "Microphone problem. Check microphone permissions "
                "and your audio device."
            )
            voice_status = "Microphone error."

        print("Microphone error:", error)

    finally:

        with voice_lock:
            listening = False


def start_listening():

    global listening
    global voice_status

    if listening:
        return

    listening = True

    with voice_lock:
        voice_status = "Starting microphone..."

    thread = threading.Thread(
        target=listen_to_user,
        daemon=True
    )

    thread.start()


# --------------------------------------------------
# BUTTON SAFETY ANSWERS
# --------------------------------------------------

def safety_assistant(topic):

    global assistant_message
    global voice_status

    answers = {
        "general": {
            "English": "During a thunderstorm, go inside a substantial building or a fully enclosed vehicle. Avoid open areas.",
            "Kannada": "ಗುಡುಗು ಸಹಿತ ಮಳೆಯ ಸಮಯದಲ್ಲಿ ಸುರಕ್ಷಿತ ಕಟ್ಟಡದ ಒಳಗೆ ಅಥವಾ ಮುಚ್ಚಿದ ವಾಹನದೊಳಗೆ ಹೋಗಿ. ತೆರೆದ ಪ್ರದೇಶಗಳಿಂದ ದೂರವಿರಿ.",
            "Hindi": "तूफान के दौरान किसी मजबूत इमारत या बंद वाहन के अंदर जाएं। खुले क्षेत्रों से दूर रहें।"
        },

        "indoor": {
            "English": "Stay away from windows, doors, electrical appliances and plumbing during lightning.",
            "Kannada": "ಮಿಂಚಿನ ಸಮಯದಲ್ಲಿ ಕಿಟಕಿಗಳು, ಬಾಗಿಲುಗಳು, ವಿದ್ಯುತ್ ಉಪಕರಣಗಳು ಮತ್ತು ನೀರಿನ ಪೈಪ್‌ಗಳಿಂದ ದೂರವಿರಿ.",
            "Hindi": "बिजली चमकने के दौरान खिड़कियों, दरवाजों, बिजली के उपकरणों और पानी की पाइपों से दूर रहें।"
        },

        "outdoor": {
            "English": "Move into a substantial enclosed building or hard-topped vehicle. Avoid trees, poles, water and open fields.",
            "Kannada": "ಸುರಕ್ಷಿತ ಕಟ್ಟಡದ ಒಳಗೆ ಅಥವಾ ಗಟ್ಟಿಯಾದ ಮೇಲ್ಛಾವಣಿಯ ವಾಹನದೊಳಗೆ ಹೋಗಿ. ಮರಗಳು, ಕಂಬಗಳು ಮತ್ತು ನೀರಿನಿಂದ ದೂರವಿರಿ.",
            "Hindi": "किसी मजबूत बंद इमारत या छत वाली गाड़ी में जाएं। पेड़ों, खंभों और पानी से दूर रहें।"
        },

        "after": {
            "English": "Wait at least 30 minutes after the last thunder before going outside. If someone is struck, call emergency services.",
            "Kannada": "ಕೊನೆಯ ಗುಡುಗಿನ ನಂತರ ಹೊರಗೆ ಹೋಗುವ ಮೊದಲು ಕನಿಷ್ಠ 30 ನಿಮಿಷ ಕಾಯಿರಿ. ಯಾರಿಗಾದರೂ ಮಿಂಚು ಬಡಿದರೆ ತುರ್ತು ಸೇವೆಗಳಿಗೆ ಕರೆ ಮಾಡಿ.",
            "Hindi": "आखिरी गर्जना के बाद बाहर जाने से पहले कम से कम 30 मिनट प्रतीक्षा करें। किसी पर बिजली गिरने पर आपातकालीन सेवा को बुलाएं।"
        }
    }

    answer = answers[topic][selected_language]

    assistant_message = answer
    voice_status = "Speaking safety advice..."

    threading.Thread(
        target=speak_answer,
        args=(answer,),
        daemon=True
    ).start()


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

def draw_dashboard():

    pygame.draw.rect(
        screen, PANEL, (30, 30, 1040, 115),
        border_radius=15
    )

    draw_text(
        "ENERGY TRAPPER",
        55, 45, YELLOW, title_font
    )

    draw_text(
        "Lightning Energy Capture and Storage Simulation",
        55, 95, WHITE, small_font
    )

    cards = [
        ("CAPTURE EVENTS", str(capture_events)),
        ("CAPTURED ENERGY", f"{captured_energy:.1f} kWh"),
        ("STORED ENERGY", f"{stored_energy:.1f} kWh")
    ]

    x_positions = [50, 370, 690]

    for i in range(3):

        x = x_positions[i]

        pygame.draw.rect(
            screen, PANEL,
            (x, 165, 280, 85),
            border_radius=12
        )

        draw_text(
            cards[i][0], x + 15, 178, GREY, small_font
        )

        draw_text(
            cards[i][1], x + 15, 210, YELLOW, font
        )


# --------------------------------------------------
# ASSISTANT PANEL
# --------------------------------------------------

def draw_assistant():

    pygame.draw.rect(
        screen, PANEL,
        (30, 565, 1040, 115),
        border_radius=15
    )

    draw_text(
        "ENERGY TRAPPER VOICE ASSISTANT",
        50, 575, YELLOW, font
    )

    draw_text(
        "You: " + recognized_text[:95],
        50, 607, CYAN, small_font
    )

    draw_text(
        "Assistant: " + assistant_message[:105],
        50, 629, WHITE, small_font
    )

    draw_text(
        "Status: " + voice_status,
        50, 652, GREEN, small_font
    )


# --------------------------------------------------
# MAIN PROGRAM
# --------------------------------------------------

running = True

while running:

    clock.tick(60)
    screen.fill(DARK)

    cloud_offset += 1

    if cloud_offset > 1100:
        cloud_offset = -200

    draw_cloud(cloud_offset, 190)
    draw_cloud((cloud_offset + 500) % 1300 - 150, 215)

    if flash_timer > 0:

        flash_timer -= 1

        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(35)
        overlay.fill((210, 220, 255))
        screen.blit(overlay, (0, 0))

    draw_dashboard()

    pygame.draw.line(
        screen, GREY, (40, 550), (1060, 550), 3
    )

    draw_tower()
    draw_battery()

    if lightning_active:

        draw_lightning()
        lightning_timer -= 1

        if lightning_timer <= 0:
            lightning_active = False

    update_particles()
    draw_particles()

    draw_text(
        "ENERGY FLOW >>>",
        620, 470, CYAN, small_font
    )

    # Main buttons
    draw_button(
        "SIMULATE LIGHTNING",
        50, 270, 220, 50
    )

    draw_button(
        "THUNDER SAFETY",
        50, 335, 220, 45
    )

    draw_button(
        "INDOOR SAFETY",
        50, 390, 220, 45
    )

    draw_button(
        "OUTDOOR SAFETY",
        50, 445, 220, 45
    )

    # Voice button
    draw_button(
        "LISTEN TO ME",
        800, 270, 180, 50,
        RED if listening else BLUE
    )

    # Language selection
    draw_text(
        "SELECT LANGUAGE",
        800, 335, YELLOW, small_font
    )

    draw_button("ENGLISH", 800, 360, 90, 38)
    draw_button("KANNADA", 895, 360, 80, 38)
    draw_button("HINDI", 980, 360, 80, 38)

    draw_button(
        "AFTER STORM",
        800, 475, 180, 45
    )

    draw_assistant()

    draw_text(
        "Press ESC to exit | Press R to reset",
        770, 685, GREY, small_font
    )

    # Event handling
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                running = False

            if event.key == pygame.K_r:

                capture_events = 0
                captured_energy = 0
                stored_energy = 0
                battery_level = 0
                particles = []

        if event.type == pygame.MOUSEBUTTONDOWN:

            mx, my = pygame.mouse.get_pos()

            if 50 <= mx <= 270 and 270 <= my <= 320:
                capture_lightning()

            elif 50 <= mx <= 270 and 335 <= my <= 380:
                safety_assistant("general")

            elif 50 <= mx <= 270 and 390 <= my <= 435:
                safety_assistant("indoor")

            elif 50 <= mx <= 270 and 445 <= my <= 490:
                safety_assistant("outdoor")

            elif 800 <= mx <= 980 and 270 <= my <= 320:
                start_listening()

            elif 800 <= mx <= 890 and 360 <= my <= 398:
                selected_language = "English"
                assistant_message = "English selected. Ask your question."
                recognized_text = "Waiting for your question."

            elif 895 <= mx <= 975 and 360 <= my <= 398:
                selected_language = "Kannada"
                assistant_message = "ಕನ್ನಡ ಭಾಷೆ ಆಯ್ಕೆ ಮಾಡಲಾಗಿದೆ. ನಿಮ್ಮ ಪ್ರಶ್ನೆಯನ್ನು ಕೇಳಿ."
                recognized_text = "ನಿಮ್ಮ ಪ್ರಶ್ನೆಗಾಗಿ ಕಾಯುತ್ತಿದ್ದೇನೆ."

            elif 980 <= mx <= 1060 and 360 <= my <= 398:
                selected_language = "Hindi"
                assistant_message = "हिंदी भाषा चुनी गई है। अपना प्रश्न पूछें।"
                recognized_text = "आपके प्रश्न की प्रतीक्षा है।"

            elif 800 <= mx <= 980 and 475 <= my <= 520:
                safety_assistant("after")

    pygame.display.flip()


pygame.quit()

