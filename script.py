import cv2
import mediapipe as mp
import serial
import time

# ESP32 serial connection
# Change COM5 to your ESP32 port
esp = serial.Serial("COM5", 115200, timeout=1)
time.sleep(2)

# MediaPipe setup
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    max_num_hands=2,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

camera = cv2.VideoCapture(0)

last_command = ""
last_sent = 0
cooldown = 0.5

def count_fingers(hand):
    lm = hand.landmark

    fingers = 0

    # Index, middle, ring and little fingers
    tips = [8, 12, 16, 20]
    pips = [6, 10, 14, 18]

    for tip, pip in zip(tips, pips):
        if lm[tip].y < lm[pip].y:
            fingers += 1

    # Thumb detection for a roughly front-facing hand
    if lm[4].x < lm[3].x:
        fingers += 1

    return fingers

def send_command(command):
    global last_command, last_sent

    now = time.time()

    if command != last_command and now - last_sent >= cooldown:
        esp.write((command + "\n").encode())
        last_command = command
        last_sent = now

while True:

    success, frame = camera.read()

    if not success:
        break

    frame = cv2.flip(frame, 1)

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb)

    gesture = "No hand detected"
    command = None

    if result.multi_hand_landmarks:

        for hand in result.multi_hand_landmarks:

            mp_draw.draw_landmarks(
                frame,
                hand,
                mp_hands.HAND_CONNECTIONS
            )

            fingers = count_fingers(hand)

            if fingers == 1:
                gesture = "LED ON"
                command = "LED_ON"

            elif fingers == 2:
                gesture = "LED OFF"
                command = "LED_OFF"

            elif fingers == 3:
                gesture = "FAN ON"
                command = "FAN_ON"

            elif fingers == 4:
                gesture = "FAN OFF"
                command = "FAN_OFF"

            elif fingers == 5:
                gesture = "ALL DEVICES ON"
                command = "ALL_ON"

            elif fingers == 0:
                gesture = "ALL DEVICES OFF"
                command = "ALL_OFF"

            if command:
                send_command(command)

    cv2.putText(
        frame,
        gesture,
        (30, 50),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 0),
        2
    )

    cv2.imshow("Gesture Controlled Home Automation", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

camera.release()
hands.close()
esp.close()
cv2.destroyAllWindows()
print("thank you")