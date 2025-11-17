# main.py
import json
import os
import math
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.clock import Clock
from kivy.uix.image import Image
from kivy.uix.screenmanager import Screen
from kivymd.app import MDApp
from kivymd.uix.button import MDFillRoundFlatButton
from kivymd.uix.label import MDLabel

# GPS para Android / PC
from plyer import gps

ANDROID = False
try:
    from android.permissions import request_permissions, Permission
    ANDROID = True
except:
    ANDROID = False

Window.size = (360, 640)
KV_FILE = "main.kv"

# ---------- Screens ----------
class LoginScreen(Screen): pass
class HomeScreen(Screen): pass
class OptionScreen(Screen): pass
class CorrerScreen(Screen): pass
class CansancioScreen(Screen): pass

# ---------- Widgets funcionales ----------
class CansancioWidget(Screen):
    pass

class HidratacionWidget(Screen):
    pass

class CaloriasWidget(Screen):
    pass

class ia_rutina_widget(Screen):
    pass

class ChatLocal(Screen):
    pass

class recompensas_widget(Screen):
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app

# ---------- Diccionario de opciones ----------
opcion_funcional_dict = {
    "Cansancio Predictor": CansancioWidget,
    "Hidratación": HidratacionWidget,
    "Calorías Quemadas": CaloriasWidget,
}

# ---------- Haversine ----------
def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2.0)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2.0)**2
    c = 2*math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c

# ---------- App ----------
class RYNOApp(MDApp):
    users_file = "users.json"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.tiempo_segundos = 0
        self.cronometro_event = None
        self.cronometro_corriendo = False

        self.track_points = []
        self.distance_km = 0.0
        self.gps_started = False

        self.current_user = None

    def build(self):
        self.theme_cls.primary_palette = "Blue"
        self.load_users()
        return Builder.load_file(KV_FILE)

    def on_start(self):
        if ANDROID:
            request_permissions([Permission.ACCESS_FINE_LOCATION, Permission.ACCESS_COARSE_LOCATION])

    # ---------- users ----------
    def load_users(self):
        try:
            with open(self.users_file, "r", encoding="utf-8") as f:
                self.users = json.load(f)
        except:
            self.users = {}

    def save_users(self):
        with open(self.users_file, "w", encoding="utf-8") as f:
            json.dump(self.users, f, ensure_ascii=False, indent=2)

    # ---------- login ----------
    def login(self, username, password):
        login_status = self.root.get_screen("login").ids.login_status
        username = (username or "").strip()

        if not username:
            login_status.text = "Ingresa un nombre de usuario."
            return

        if username in self.users:
            if self.users[username].get("password", "") != password:
                login_status.text = "Contraseña incorrecta ❌"
                return
            login_status.text = "Inicio exitoso ✅"
        else:
            self.users[username] = {
                "password": password,
                "medallas": [],
                "kilometros": 0.0,
                "first_login": True
            }
            self.save_users()
            login_status.text = "Usuario registrado ✅"

        self.current_user = username
        self.show_home_screen(username)

    # ---------- home ----------
    def show_home_screen(self, username):
        home_box = self.root.get_screen("home").ids.home_box
        home_box.clear_widgets()

        img = Image(source="assets/mascota.png", size_hint=(None, None), size=(400, 400))
        home_box.add_widget(img)

        if self.users[username].get("first_login", True):
            home_box.add_widget(MDLabel(
                text=f"[b]¡Bienvenido, {username}![/b]\nYo soy RYNO, tu guía oficial. Estaré a tu lado para ayudarte a mejorar tu entrenamiento.",
                halign="center", markup=True, font_style="H5"))
            self.users[username]["first_login"] = False
            self.save_users()
        else:
            home_box.add_widget(MDLabel(
                text=f"[b]¡Hola, {username}![/b]\nListo para entrenar?",
                halign="center", markup=True, font_style="H6"))

        kms = self.users[username].get("kilometros", 0.0)
        medallas = len(self.users[username].get("medallas", []))

        home_box.add_widget(MDLabel(
            text=f"Kilómetros: {kms:.2f} km\nMedallas desbloqueadas: {medallas}",
            halign="center", font_style="Subtitle1"))

        btn = MDFillRoundFlatButton(
            text="Empezar",
            pos_hint={"center_x": 0.5},
            md_bg_color=self.theme_cls.primary_color,
            text_color=(1, 1, 1, 1),
            size_hint=(0.6, None),
            height=50
        )
        btn.bind(on_release=lambda x: self.go_to_correr())
        home_box.add_widget(btn)

        self.root.current = "home"

    # ---------- navegación ----------
    def open_option(self, opcion):
        option_screen = self.root.get_screen("option")
        option_screen.ids.option_title.text = opcion
        option_screen.ids.content_box.clear_widgets()

        if opcion in opcion_funcional_dict:
            option_screen.ids.content_box.add_widget(opcion_funcional_dict[opcion]())
        elif opcion == "IA Rutina Personal":
            option_screen.ids.content_box.add_widget(ia_rutina_widget())
        elif opcion == "Chat Local RYNO":
            option_screen.ids.content_box.add_widget(ChatLocal())
        elif opcion == "Recompensas Virtuales":
            option_screen.ids.content_box.add_widget(recompensas_widget(self))

        volver_btn = MDFillRoundFlatButton(
            text="Volver al Inicio",
            pos_hint={"center_x": 0.5},
            md_bg_color=self.theme_cls.primary_color,
            text_color=(1, 1, 1, 1),
            size_hint=(0.6, None),
            height=50
        )
        volver_btn.bind(on_release=lambda x: setattr(self.root, "current", "home"))
        option_screen.ids.content_box.add_widget(volver_btn)

        self.root.current = "option"

    # ---------- correr ----------
    def go_to_correr(self):
        self.tiempo_segundos = 0
        self.distance_km = 0.0
        self.track_points = []

        sc = self.root.get_screen("correr")
        sc.ids.cronometro_label.text = "00:00:00"
        sc.ids.distance_label.text = "0.00 km"
        sc.ids.calories_label.text = "0 kcal"

        self.root.current = "correr"

    def iniciar_cronometro(self):
        if self.cronometro_corriendo:
            return

        self.tiempo_segundos = 0
        self.cronometro_event = Clock.schedule_interval(self._tick_cronometro, 1)
        self.cronometro_corriendo = True

        if ANDROID:
            request_permissions([Permission.ACCESS_FINE_LOCATION, Permission.ACCESS_COARSE_LOCATION])

        try:
            if not self.gps_started:
                gps.configure(on_location=self.on_location, on_status=self.on_status)
                gps.start(minTime=1000, minDistance=0)
                self.gps_started = True
        except:
            pass

    def on_location(self, **kwargs):
        try:
            lat = float(kwargs.get("lat") or kwargs.get("latitude"))
            lon = float(kwargs.get("lon") or kwargs.get("longitude"))
        except:
            return

        if self.track_points:
            last_lat, last_lon = self.track_points[-1]
            d = haversine(last_lat, last_lon, lat, lon)
            if d < 1.0:
                self.distance_km += d

        self.track_points.append((lat, lon))

        sc = self.root.get_screen("correr")
        sc.ids.distance_label.text = f"{self.distance_km:.2f} km"
        sc.ids.calories_label.text = f"{int(self.distance_km * 60)} kcal"

    def on_status(self, stype, status):
        print("GPS status:", stype, status)

    def _tick_cronometro(self, dt):
        self.tiempo_segundos += 1
        h = self.tiempo_segundos // 3600
        m = (self.tiempo_segundos % 3600) // 60
        s = self.tiempo_segundos % 60

        tiempo_str = f"{h:02d}:{m:02d}:{s:02d}"
        sc = self.root.get_screen("correr")
        sc.ids.cronometro_label.text = tiempo_str

        if self.distance_km == 0:
            km_est = self.tiempo_segundos / 720.0
            sc.ids.distance_label.text = f"{km_est:.2f} km"
            sc.ids.calories_label.text = f"{int(km_est * 60)} kcal"

    def detener_cronometro(self):
        if self.cronometro_event:
            self.cronometro_event.cancel()

        self.cronometro_corriendo = False

        try:
            if self.gps_started:
                gps.stop()
                self.gps_started = False
        except:
            pass

        km = self.distance_km if self.distance_km > 0 else self.tiempo_segundos / 720.0

        if self.current_user:
            self.agregar_kilometros(km)
            self.show_home_screen(self.current_user)

    # ---------- km y medallas ----------
    def agregar_kilometros(self, km):
        try:
            u = self.users[self.current_user]
            u["kilometros"] += float(km)

            unlocked = set(u["medallas"])
            for i in range(1, 51):
                if u["kilometros"] >= i:
                    unlocked.add(i)

            u["medallas"] = sorted(list(unlocked))
            self.save_users()
        except:
            pass

    # ---------- Cansancio Predictor ----------
    def go_to_cansancio(self):
        self.root.current = "cansancio"

    def calcular_cansancio(self, p1, p2, p3, p4):
        import random

        motivacion_inversa = 10 - p4
        puntaje = ((10 - p1) + p2 + p3 + motivacion_inversa) / 4
        prob = int((puntaje / 10) * 100)

        frases_bajo = [
            "Tienes buena energía, ¡aprovéchala para entrenar fuerte!",
            "Tu cuerpo está listo para dar más.",
            "Excelente nivel de descanso.",
            "Hoy puedes romper tus marcas.",
            "Energía óptima, ¡dale con todo!"
        ]

        frases_medio = [
            "Estás un poco cansado, pero puedes entrenar suave.",
            "Controla tu ritmo para evitar agotarte.",
            "Hidrátate antes de entrenar.",
            "Un calentamiento extra te ayudará.",
            "Puedes entrenar, pero no te excedas."
        ]

        frases_alto = [
            "Tu nivel de cansancio es alto, baja la intensidad.",
            "Podrías lesionarte si te esfuerzas demasiado.",
            "Hoy conviene un entrenamiento suave.",
            "Tu cuerpo necesita calma.",
            "Te recomiendo movilidad ligera."
        ]

        frases_critico = [
            "Estás extremadamente cansado. Mejor descansa.",
            "Riesgo alto de fatiga. No entrenes fuerte.",
            "Tu cuerpo necesita recuperación.",
            "Evita entrenar hoy, duerme y recupérate.",
            "Mejor no entrenes, cuida tu salud."
        ]

        if prob < 30:
            consejo = random.choice(frases_bajo)
        elif prob < 60:
            consejo = random.choice(frases_medio)
        elif prob < 80:
            consejo = random.choice(frases_alto)
        else:
            consejo = random.choice(frases_critico)

        texto_final = f"[b]Cansancio estimado: {prob}%[/b]\n\n{consejo}"

        screen = self.root.get_screen("cansancio")
        screen.ids.resultado.text = texto_final

if __name__ == "__main__":
    RYNOApp().run()
