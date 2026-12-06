from machine import Pin, I2C
import ssd1306
import framebuf
import time
from SUPER_MAX import esp, SDcard

SDA, SCL = 2, 1
BTN = 0                     # BOOT button on ESP32-S3 (active low). Change if you use another pin.

i2c = I2C(0, scl=Pin(SCL), sda=Pin(SDA), freq=400000)
print("I2C scan:", [hex(a) for a in i2c.scan()])
oled = ssd1306.SSD1306_I2C(128, 64, i2c, 0x3C)
btn = Pin(BTN, Pin.IN, Pin.PULL_UP)
W, H = 128, 64              # OLED size
CW, CH = 640, 480           # camera photo size
FOLDER = "Photos"

# ---------- flower bitmaps, 64x64 ----------
CLAUDE = bytes([0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,128,0,0,0,0,0,0,3,192,0,0,0,0,0,0,3,192,0,0,0,0,0,0,7,192,0,0,0,0,0,112,7,192,14,0,0,0,0,120,7,224,30,0,0,0,0,124,7,224,62,0,0,0,0,126,7,224,126,0,0,0,0,127,7,224,254,0,0,0,0,63,15,225,252,0,0,0,0,63,143,241,252,0,0,0,0,63,207,243,248,0,0,0,0,31,239,247,248,0,0,0,0,31,255,255,248,0,0,1,240,31,255,255,240,15,128,1,254,15,255,255,240,127,128,1,255,207,255,255,227,255,0,0,255,247,255,255,239,255,0,0,127,255,255,255,255,254,0,0,63,255,255,255,255,248,0,0,31,255,255,255,255,240,0,0,7,255,255,255,255,224,0,0,3,255,255,255,255,192,0,0,1,255,255,255,255,128,0,0,0,255,255,255,254,0,0,0,15,255,143,241,255,240,0,1,255,255,7,224,255,255,128,15,255,255,7,224,255,255,240,31,255,255,143,241,255,255,248,31,255,255,255,255,255,255,248,15,255,255,255,255,255,255,224,0,255,255,255,255,255,255,0,0,7,255,255,255,255,224,0,0,0,255,255,255,255,0,0,0,1,255,255,255,255,128,0,0,3,255,239,247,255,192,0,0,15,255,247,239,255,224,0,0,31,255,248,31,255,248,0,0,63,255,255,255,255,252,0,0,127,255,255,255,255,254,0,0,255,231,255,255,231,255,0,1,255,143,255,255,241,255,128,1,252,15,255,255,240,63,128,1,224,31,255,255,240,15,128,0,0,31,239,255,248,0,0,0,0,31,239,247,248,0,0,0,0,63,207,243,252,0,0,0,0,63,143,241,252,0,0,0,0,127,15,224,252,0,0,0,0,126,7,224,254,0,0,0,0,124,7,224,126,0,0,0,0,124,7,224,62,0,0,0,0,112,7,224,30,0,0,0,0,96,7,192,6,0,0,0,0,0,3,192,0,0,0,0,0,0,3,192,0,0,0,0,0,0,3,128,0,0,0,0,0,0,1,128,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0])
CLAUDE_BLINK = bytes([0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,128,0,0,0,0,0,0,3,192,0,0,0,0,0,0,3,192,0,0,0,0,0,0,7,192,0,0,0,0,0,112,7,192,14,0,0,0,0,120,7,224,30,0,0,0,0,124,7,224,62,0,0,0,0,126,7,224,126,0,0,0,0,127,7,224,254,0,0,0,0,63,15,225,252,0,0,0,0,63,143,241,252,0,0,0,0,63,207,243,248,0,0,0,0,31,239,247,248,0,0,0,0,31,255,255,248,0,0,1,240,31,255,255,240,15,128,1,254,15,255,255,240,127,128,1,255,207,255,255,227,255,0,0,255,247,255,255,239,255,0,0,127,255,255,255,255,254,0,0,63,255,255,255,255,248,0,0,31,255,255,255,255,240,0,0,7,255,255,255,255,224,0,0,3,255,255,255,255,192,0,0,1,255,255,255,255,128,0,0,0,255,255,255,254,0,0,0,15,255,255,255,255,240,0,1,255,255,255,255,255,255,128,15,255,255,7,224,255,255,240,31,255,255,255,255,255,255,248,31,255,255,255,255,255,255,248,15,255,255,255,255,255,255,224,0,255,255,255,255,255,255,0,0,7,255,255,255,255,224,0,0,0,255,255,255,255,0,0,0,1,255,255,255,255,128,0,0,3,255,239,247,255,192,0,0,15,255,247,239,255,224,0,0,31,255,248,31,255,248,0,0,63,255,255,255,255,252,0,0,127,255,255,255,255,254,0,0,255,231,255,255,231,255,0,1,255,143,255,255,241,255,128,1,252,15,255,255,240,63,128,1,224,31,255,255,240,15,128,0,0,31,239,255,248,0,0,0,0,31,239,247,248,0,0,0,0,63,207,243,252,0,0,0,0,63,143,241,252,0,0,0,0,127,15,224,252,0,0,0,0,126,7,224,254,0,0,0,0,124,7,224,126,0,0,0,0,124,7,224,62,0,0,0,0,112,7,224,30,0,0,0,0,96,7,192,6,0,0,0,0,0,3,192,0,0,0,0,0,0,3,192,0,0,0,0,0,0,3,128,0,0,0,0,0,0,1,128,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0])

fb_flower = framebuf.FrameBuffer(bytearray(CLAUDE), 64, 64, framebuf.MONO_HLSB)
fb_blink = framebuf.FrameBuffer(bytearray(CLAUDE_BLINK), 64, 64, framebuf.MONO_HLSB)

# small 32x32 copy for the photo
fb_small = framebuf.FrameBuffer(bytearray(128), 32, 32, framebuf.MONO_HLSB)
for y in range(32):
    for x in range(32):
        v = (fb_flower.pixel(2 * x, 2 * y) or fb_flower.pixel(2 * x + 1, 2 * y)
             or fb_flower.pixel(2 * x, 2 * y + 1) or fb_flower.pixel(2 * x + 1, 2 * y + 1))
        fb_small.pixel(x, y, 1 if v else 0)


def center_text(txt, y):
    oled.text(txt, max(0, (W - len(txt) * 8) // 2), y)


def corners(x0, y0, x1, y1, n=8):
    oled.hline(x0, y0, n, 1); oled.vline(x0, y0, n, 1)
    oled.hline(x1 - n + 1, y0, n, 1); oled.vline(x1, y0, n, 1)
    oled.hline(x0, y1, n, 1); oled.vline(x0, y1 - n + 1, n, 1)
    oled.hline(x1 - n + 1, y1, n, 1); oled.vline(x1, y1 - n + 1, n, 1)


# ---------- start screen: flower + prompt ----------
def idle_frame(t):
    oled.fill(0)
    blink = (t % 3000) > 2850
    oled.blit(fb_blink if blink else fb_flower, 0, 0)
    oled.text("Press", 70, 14)
    oled.text("button", 70, 26)
    oled.text("to snap", 70, 38)
    if (t // 400) % 2:
        oled.text(">", 62, 26)
    oled.show()


# ---------- camera + SD ----------
def led_blink(r, g, b, times, ms):
    for _ in range(times):
        esp.rgb(r, g, b)
        time.sleep_ms(ms)
        esp.rgb(0, 0, 0)
        time.sleep_ms(ms)


def show_msg(a, b=""):
    oled.fill(0)
    center_text(a, 22)
    if b:
        center_text(b, 34)
    oled.show()


def take_photo():
    if not SDcard.avaliable():
        show_msg("NO SD CARD")
        led_blink(255, 0, 0, 5, 300)
        return

    # 1) focus: viewfinder corners close in on the flower
    for k in range(0, 25, 3):
        oled.fill(0)
        oled.blit(fb_flower, 32, 0)
        corners(4 + k, 1, 123 - k, 62)
        oled.show()
        time.sleep_ms(30)

    # 2) real capture + save to SD
    try:
        esp.rgb(255,255,255)
        img = esp.camera_capture(CW, CH, quality=90, hflip=True, rotate=180)
        esp.rgb(0,0,0)
        file_name = SDcard.counter()
        SDcard.create_folder("sd/" + FOLDER)
        SDcard.save_image(file_name, img, FOLDER)
    except Exception as e:
        print("capture error:", e)
        show_msg("PHOTO ERROR")
        led_blink(255, 0, 0, 3, 300)
        return

    # 3) shutter: flash, then blades close and open
    oled.fill(1); oled.show(); time.sleep_ms(80)
    for i in range(0, 33, 4):
        oled.fill(0)
        oled.fill_rect(0, 0, W, i, 1)
        oled.fill_rect(0, H - i, W, i, 1)
        oled.show()
    for i in range(32, -1, -4):
        oled.fill(0)
        oled.fill_rect(0, 0, W, i, 1)
        oled.fill_rect(0, H - i, W, i, 1)
        oled.show()

    # 4) instant photo slides out, file name shown under it
    for y in range(-46, 3, 4):
        oled.fill(0)
        oled.fill_rect(44, y, 40, 44, 1)
        oled.fill_rect(48, y + 4, 32, 32, 0)
        oled.blit(fb_small, 48, y + 4)
        oled.show()
        time.sleep_ms(25)
    center_text(str(file_name)[:16], 52)
    oled.show()

    # 5) green LED blinks twice = saved
    led_blink(0, 255, 0, 2, 200)
    time.sleep_ms(1000)


# ---------------- run ----------------
start = time.ticks_ms()
while True:
    if btn.value() == 0:
        time.sleep_ms(30)
        if btn.value() == 0:
            take_photo()
            while btn.value() == 0:
                time.sleep_ms(10)
            start = time.ticks_ms()
    idle_frame(time.ticks_diff(time.ticks_ms(), start))
    time.sleep_ms(20)