from machine import Pin, SDCard
import machine
import ntptime
import time
import os
from camera import Camera, PixelFormat, FrameSize
import jpegenc
from neopixel import NeoPixel
import network
import urequests as requests
import ujson as json
import base64
import gc

###############
machine.freq(240000000)
led_pin = Pin(48, Pin.OUT)
led = NeoPixel(led_pin, 1)
sd = SDCard(slot=1, width=1, sck=39, cmd=38, data=(40,))
local_time = 19800
###############

class esp():
  def set_time():
    while True:
      try:
        ntptime.settime()
        return
      except:
        pass

  def wifi(ssid, passward):
    sta = network.WLAN(network.STA_IF)
    sta.active(True)
    try:
      sta.connect("iot", "ARNAVtab")
    except:
      print("Internet not avalabile")
    else:
      print("Connecting..", end="")
      while not sta.isconnected():
        print(".", end="")
        time.sleep(0.4)
      print(f"\nConnected to {ssid}")
      return sta.ifconfig()

  def hotspot(ssid, passward):
    ap = network.WLAN(network.WLAN.IF_AP)
    ap.active(True)
    ip = ap.ifconfig()
    ap.config(ssid=ssid, password=passward)
    return ip

  def rgb(r, g, b):
    led[0] = (r, g, b)
    led.write()

  def camera_capture(W, H, quality, hflip=False, rotate=0, vflip=False):
    cam = Camera(
        data_pins=[11, 9, 8, 10, 12, 18, 17, 16],
        vsync_pin=6, href_pin=7, sda_pin=4, scl_pin=5,
        pclk_pin=13, xclk_pin=15, xclk_freq=24000000,
        powerdown_pin=-1, reset_pin=-1,
        pixel_format=PixelFormat.YUV422,
        frame_size=FrameSize.VGA,
    )
    time.sleep_ms(100)
    cam.capture()
    frame = cam.capture()
    return jpegenc.encode_yuyv(
        frame, W, H, quality=quality, hflip=hflip, rotate=rotate, vflip=vflip
    )

  def time():
    utc = time.localtime()
    t = time.mktime(utc) + local_time
    dt = time.localtime(t)
    hour = dt[3] - 12 if dt[3] > 12 else dt[3]
    am_pm = "a.m" if dt[3] < 12 else "p.m"
    return [hour, dt[4], am_pm, dt[3]]

  def date():
    utc = time.localtime()
    t = time.mktime(utc) + local_time
    dt = time.localtime(t)
    month = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    return [dt[2], month[dt[1] - 1], dt[0]]

  def weekday():
    utc = time.localtime()
    t = time.mktime(utc) + local_time
    dt = time.localtime(t)
    weekdays = ["Monday", "tuesday", "wednesday", "thursday", "friday", "saturady", "sunday"]
    return weekdays[dt[6]]

  def distance(trig, echo):
    trig = machine.Pin(trig, machine.Pin.OUT)
    echo = machine.Pin(echo, machine.Pin.IN)
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    t = machine.time_pulse_us(echo, 1, 30000)
    if t <= 0:
      return False
    else:
      distance_cm = t * 0.0343 / 2
      distance_inch = t * 0.0135 / 2
      return [distance_cm, distance_inch]


class SDcard:
  def avaliable():
    try:
      if "sd" in os.listdir("/"):
        return True
      sd = machine.SDCard(slot=1, width=1, sck=39, cmd=38, data=(40,))
      os.mount(sd, "/sd")
      return True
    except:
      return False

  def create_folder(folder):
    try:
      os.mkdir(f"/{folder}")
      return "Created!"
    except:
      return "Already exists!"

  def counter():
    try:
      with open("/sd/counter.txt", "r") as file:
        name = int(file.read().strip()) + 1
    except:
      with open("/sd/counter.txt", "w") as file:
        file.write("1")
        return "1"
    with open("/sd/counter.txt", "w") as file:
      file.write(str(name))
    return str(name)

  def reset_counter():
    with open("/sd/counter.txt", "w") as file:
      file.write("")

  def save_image(file_name, img, folder):
    with open(f"/sd/{folder}/{file_name}.jpg", "wb") as file:
      file.write(img)
    return True

  def create_chat(chat_name, Intro):
    with open(f"/sd/Chat/{chat_name}", "w") as file:
      file.write(f"{Intro}\n")
      return

  def save_chat(chat, user_input, ai_input):
    with open(f"/sd/Chat/{chat}", "a") as file:
      file.write(f"User:-{user_input}\n")
      file.write(f"AI:-{ai_input}\n")
      return

  def read_chat(chat):
    with open(f"/sd/Chat/{chat}", "r") as file:
      content = file.read().strip()
      return content

  def last_message(chat):
    with open(f"/sd/Chat/{chat}", "r") as file:
      lines = file.readlines()
      message = [line.strip() for line in lines[-3:]]
      return message


class AI():
  def chatbot(api, url, model, current_chat):
    headers = {
        "Authorization": "Bearer " + api,
        "Content-Type": "application/json",
    }
    body = {
        "model": model,
        "messages": current_chat,
    }
    payload = json.dumps(body).encode("utf-8")
    response = requests.post(url, headers=headers, data=payload)
    result = response.json()
    try:
      reply = result["choices"][0]["message"]["content"]
      return reply
      response.close()
    except Exception as e:
      return e, result

  def search(Question, api, url, points):
    headers = {
        "X-API-KEY": api,
        "Content-Type": "application/json",
    }
    payload = json.dumps({"q": Question, "num": points})
    print("Searching...")
    response = requests.post(url, data=payload, headers=headers)
    if response.status_code == 200:
      try:
        data = json.loads(response.text)
        return data
      except Exception as e:
        raise ValueError(f"Search ERROR: {e}")

  def query(query, api, url, data, model):
    headers = {
        "Authorization": "Bearer " + api,
        "Content-Type": "application/json",
    }
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a query decider you have decide query of which type and answer in one ward here is a example data:- " + data},
            {"role": "user", "content": query},
        ],
    }
    payload = json.dumps(body).encode("utf-8")
    try:
     response = requests.post(url, headers=headers, data=payload)
    except Exception as e:
      raise ValueError(f"EROOR: {e}")
    result = response.json()
    try:
      reply = result["choices"][0]["message"]["content"]
      return reply
    except Exception as e:
      return e, result

  def vision(api, url, model, img, q, content):
    gc.collect()
    base64_image = base64.ram_bytes_to_base64(img)
    url_image = "data:image/jpeg;base64," + base64_image
    headers = {
        "Authorization": "Bearer " + api,
        "Content-Type": "application/json",
    }
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": "write in paragraph and don't use #$^$^:etc. and write small paragraph not in points"},
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": url_image}},
                    {"type": "text", "text": q},
                ],
            },
        ],
    }
    payload = json.dumps(body)
    response = requests.post(url, headers=headers, data=payload)
    result = response.json()
    try:
      reply = result["choices"][0]["message"]["content"]
      return reply
      response.close()
    except Exception as e:
      return e, result

  def future_weather(api, url, lat, lon, lang):
    item = []
    response = requests.get(url)
    print("Status code:", response.status_code)
    if response.status_code == 200:
      data = json.loads(response.text)
      days = data.get("list")
      for num, day in enumerate(days):
        list = []
        description = day.get("weather")[0].get("description")
        pop = str(day.get("pop") * 100) + "%"
        temp = day.get("main").get("temp")
        feels_like = day.get("main").get("feels_like")
        humidity = day.get("main").get("humidity")
        wind_speed = day.get("wind").get("speed")
        visibility = day.get("visibility")
        list.extend([description, pop, temp, feels_like, humidity, wind_speed, visibility])
        item.append(list)
    return item

  def weather(api, url, lat, lon, lang):
    response = requests.get(url)
    if response.status_code == 200:
      day = json.loads(response.text)
      description = day.get("weather")[0].get("description")
      temp = day.get("main").get("temp")
      feels_like = day.get("main").get("feels_like")
      humidity = day.get("main").get("humidity")
      wind_speed = day.get("wind").get("speed")
      visibility = day.get("visibility")
      item = [description, temp, feels_like, humidity, wind_speed, visibility]
    return item