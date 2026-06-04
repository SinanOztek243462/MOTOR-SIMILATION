import tkinter as tk
from tkinter import ttk
import random
import math
import logging
import requests
import threading
import os

log_file = "hils_ui_client.log"
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.FileHandler(log_file)]
)
logger = logging.getLogger("SaCoS5000_UI_Client")

class GUIHandler(logging.Handler):
    def __init__(self, text_widget):
        logging.Handler.__init__(self)
        self.text_widget = text_widget
        self.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', datefmt='%H:%M:%S'))

    def emit(self, record):
        msg = self.format(record)
        level = record.levelname
        
        tag = "info_tag"
        if level in ["ERROR", "CRITICAL"]:
            tag = "error_tag"
        elif level == "WARNING":
            tag = "warn_tag"

        def append():
            self.text_widget.configure(state='normal')
            self.text_widget.insert(tk.END, msg + "\n", tag)
            self.text_widget.configure(state='disabled')
            self.text_widget.yview(tk.END)
        self.text_widget.after(0, append)

class ToolTip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tooltip_window = None
        self.widget.bind("<Enter>", self.show_tooltip)
        self.widget.bind("<Leave>", self.hide_tooltip)

    def show_tooltip(self, event=None):
        x = self.widget.winfo_rootx() + 25
        y = self.widget.winfo_rooty() + 25
        self.tooltip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(tw, text=self.text, justify='left',
                       background="#f1c40f", foreground="#2c3e50", 
                       relief='solid', borderwidth=1,
                       font=("Segoe UI", 9, "bold"), wraplength=250)
        label.pack(ipadx=4, ipady=4)

    def hide_tooltip(self, event=None):
        if self.tooltip_window:
            self.tooltip_window.destroy()
            self.tooltip_window = None

class EverllenceSimulationApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Everllence SaCoS 5000 - Cloud HILS Thin Client")
        self.root.geometry("1450x950")
        self.root.configure(bg="#1e272e")
        
        style = ttk.Style()
        if 'clam' in style.theme_names(): style.theme_use('clam')
        style.configure("TLabel", background="#1e272e", foreground="#dcdde1", font=("Consolas", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 16, "bold"), background="#1e272e", foreground="#0fbcf9")
        
        self.api_url = "http://localhost:8000"
        self.motor_state = {}
        
        self.anim_t = 0.0 
        self.active_popups = set()
        
        self.setup_ui()
        logger.info("Application initialized. Connected to Cloud Microservice API.")
        self.update_ui_loop()

    def get_api_state(self):
        try:
            resp = requests.get(f"{self.api_url}/status", timeout=0.5)
            if resp.status_code == 200:
                self.motor_state = resp.json()
        except requests.exceptions.RequestException:
            self.motor_state = {}

    def api_post(self, endpoint, payload=None):
        def _post():
            try:
                if payload:
                    requests.post(f"{self.api_url}{endpoint}", json=payload, timeout=2.0)
                else:
                    requests.post(f"{self.api_url}{endpoint}", timeout=2.0)
                
                if "/fault/" in endpoint:
                    logger.error(f"FAULT INJECTION COMMANDED: {endpoint.split('/')[-1].upper()}")
                elif "/resolve/" in endpoint:
                    logger.info(f"RESOLUTION PROTOCOL COMMANDED: {endpoint.split('/')[-1].upper()}")
                else:
                    logger.info(f"API Command Sent: {endpoint}")
            except Exception as e:
                logger.error(f"API Connection Error: {e}")
        threading.Thread(target=_post).start()

    def setup_ui(self):
        main_frame = tk.Frame(self.root, bg="#1e272e")
        main_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        left_frame = tk.Frame(main_frame, bg="#1e272e", width=380)
        left_frame.pack(side="left", fill="y", padx=5)
        
        mid_frame = tk.Frame(main_frame, bg="#2d3436", width=420, bd=2, relief="ridge")
        mid_frame.pack(side="left", fill="y", padx=10)
        
        right_frame = tk.Frame(main_frame, bg="#1e272e")
        right_frame.pack(side="right", fill="both", expand=True, padx=5)
        
        ttk.Label(left_frame, text="SaCoS 5000", style="Title.TLabel").pack(pady=5)
        ttk.Label(left_frame, text="Cloud HILS Testing Platform (Thin Client)", foreground="#0be881").pack(pady=(0,10))

        env_frame = tk.Frame(left_frame, bg="#2f3640", bd=2, relief="ridge")
        env_frame.pack(fill="x", pady=5, ipadx=5, ipady=5)
        ttk.Label(env_frame, text="Sea State (Beaufort):", background="#2f3640").pack()
        self.sea_scale = tk.Scale(env_frame, from_=0, to=10, orient="horizontal", bg="#2f3640", fg="white", highlightthickness=0, length=330, command=self.on_sea_change)
        self.sea_scale.pack()
        
        ttk.Label(env_frame, text="Ship Load Status (%):", background="#2f3640").pack()
        self.load_scale = tk.Scale(env_frame, from_=0, to=100, orient="horizontal", bg="#2f3640", fg="white", highlightthickness=0, length=330, command=self.on_load_change)
        self.load_scale.set(50)
        self.load_scale.pack()

        ctrl_frame = tk.Frame(left_frame, bg="#1e272e", bd=1, relief="solid")
        ctrl_frame.pack(fill="x", pady=10, ipadx=5, ipady=5)
        ttk.Label(ctrl_frame, text="Target Power Demand [kW]:").pack()
        self.power_scale = tk.Scale(ctrl_frame, from_=0, to=18200.0, resolution=100, orient="horizontal", length=330, bg="#1e272e", fg="#0fbcf9", highlightthickness=0, command=self.on_power_change)
        self.power_scale.pack()

        self.vars = {
            'demand': tk.StringVar(), 'output': tk.StringVar(), 'rpm': tk.StringVar(),
            'exhaust': tk.StringVar(), 'fuel': tk.StringVar(), 'status': tk.StringVar(value="STANDBY")
        }
        self.info_frame = tk.Frame(left_frame, bg="#485460", bd=2, relief="groove")
        self.info_frame.pack(fill="both", expand=True, pady=10, ipadx=5, ipady=5)
        
        def add_row(key, label_text):
            f = tk.Frame(self.info_frame, bg="#485460")
            f.pack(fill="x", pady=1)
            ttk.Label(f, text=label_text, background="#485460", width=18, anchor="e").pack(side="left", padx=5)
            lbl = ttk.Label(f, textvariable=self.vars[key], background="#485460", font=("Consolas", 11, "bold"), foreground="#ffd32a")
            lbl.pack(side="left")

        add_row('status', "API STATUS :")
        add_row('demand', "Demand (kW) :")
        add_row('output', "Output (kW) :")
        add_row('rpm', "Speed (RPM) :")
        add_row('exhaust', "Exhaust (°C) :")
        add_row('fuel', "Consumption :")
        
        btn_frame = tk.Frame(left_frame, bg="#1e272e")
        btn_frame.pack(pady=5)
        tk.Button(btn_frame, text="START", bg="#05c46b", fg="white", font=("Segoe UI", 10, "bold"), width=8, command=self.start_motor).grid(row=0, column=0, padx=5)
        tk.Button(btn_frame, text="STOP", bg="#ff3f34", fg="white", font=("Segoe UI", 10, "bold"), width=8, command=self.stop_motor).grid(row=0, column=1, padx=5)
        tk.Button(btn_frame, text="RESET", bg="#3c40c6", fg="white", font=("Segoe UI", 10, "bold"), width=8, command=self.reset_motor).grid(row=0, column=2, padx=5)
        
        ttk.Label(mid_frame, text="TEST AUTOMATION & FAULT INJECTION", background="#2d3436", foreground="#ff4757", font=("Segoe UI", 11, "bold")).pack(pady=10)
        
        grid_frame = tk.Frame(mid_frame, bg="#2d3436")
        grid_frame.pack(pady=5, padx=5, fill="both", expand=False)
        
        ttk.Label(grid_frame, text="INJECT FAULT", background="#2d3436", foreground="#ff4757", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, padx=5, pady=5)
        ttk.Label(grid_frame, text="APPLY RESOLUTION", background="#2d3436", foreground="#2ed573", font=("Segoe UI", 9, "bold")).grid(row=0, column=1, padx=5, pady=5)
        
        def make_row(row_idx, txt_fault, f_code, txt_res, r_code, f_tip, r_tip):
            fb = tk.Button(grid_frame, text=txt_fault, bg="#c0392b", fg="white", font=("Segoe UI", 9, "bold"), width=22, relief="raised", command=lambda: self.inject_fault_ui(f_code, txt_fault, r_code, txt_res))
            fb.grid(row=row_idx, column=0, padx=5, pady=8)
            ToolTip(fb, f_tip)
            
            rb = tk.Button(grid_frame, text=txt_res, bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), width=22, relief="raised", command=lambda: self.api_post(f"/resolve/{r_code}"))
            rb.grid(row=row_idx, column=1, padx=5, pady=8)
            ToolTip(rb, r_tip)

        make_row(1, "Common Rail Drop", "rail", "Standby HP Pump", "rail",
                 "Simulates failure in high-pressure fuel pump.\nOutput power drops by 50%.",
                 "Activates standby HP pump to restore 1600 bar injection pressure.")
        make_row(2, "ACC 2.0 Error", "acc", "Recalibrate ACC", "acc",
                 "Simulates ACC 2.0 software glitch.\nSFC (Fuel Consumption) spikes to 240g/kWh.",
                 "Re-calibrates ACC software, normalizing fuel consumption to 171.0g/kWh.")
        make_row(3, "TCX Turbo Failure", "tcx", "TCX Bypass (TCT)", "tcx",
                 "Two-stage TCX turbo failure.\nExtreme power loss and black smoke due to lack of scavenge air.",
                 "Bypasses TCX and relies only on TCT stage.\nPower capped at 14,000kW (Limp mode).")
        make_row(4, "HT Cooling Leak", "ht", "Combined Cooling", "ht",
                 "Simulates a rupture in High Temperature (HT) cooling circuit.\nExhaust temp rises rapidly.",
                 "Engages emergency combined cooling loop to prevent catastrophic ESD.")
        make_row(5, "Overspeed", "overspeed", "Ballast Flooding", "overspeed",
                 "Propeller breaches water surface (Load drop).\nRPM spikes uncontrollably.",
                 "Simulates ballast water flooding to submerge propeller, restoring physical load.")
        make_row(6, "Cyber Attack", "cyber", "Local Control / Reboot", "cyber",
                 "Simulates external network breach via SaCoS 5000 gateway.\nRandom power demand injections.",
                 "Severs external network link and shifts engine to Local Control Mode.")
        
        log_frame = tk.Frame(mid_frame, bg="#1e272e", bd=1, relief="sunken")
        log_frame.pack(pady=15, padx=5, fill="both", expand=True)
        
        log_header_frame = tk.Frame(log_frame, bg="#1e272e")
        log_header_frame.pack(fill="x", pady=(0,5))
        
        ttk.Label(log_header_frame, text="SYSTEM LIVE LOGS (Thin Client)", background="#1e272e", foreground="#0fbcf9", font=("Consolas", 10, "bold")).pack(side="left")
        
        self.search_var = tk.StringVar()
        tk.Button(log_header_frame, text="Search (🔍)", bg="#34495e", fg="white", font=("Segoe UI", 8), command=self.search_logs).pack(side="right", padx=5)
        tk.Entry(log_header_frame, textvariable=self.search_var, bg="#2d3436", fg="white", insertbackground="white", width=20).pack(side="right")
        
        self.log_text = tk.Text(log_frame, bg="#000000", fg="#ffffff", font=("Consolas", 11), wrap="word", state="disabled", height=12)
        self.log_text.pack(fill="both", expand=True)
        
        self.log_text.tag_config("error_tag", foreground="#ff4757", font=("Consolas", 11, "bold"))
        self.log_text.tag_config("warn_tag", foreground="#ffa502", font=("Consolas", 11, "bold"))
        self.log_text.tag_config("info_tag", foreground="#2ed573")
        self.log_text.tag_config("highlight", background="#f39c12", foreground="black")
        
        gui_handler = GUIHandler(self.log_text)
        logger.addHandler(gui_handler)
        
        self.canvas_w = 700
        self.canvas_h = 750
        self.canvas = tk.Canvas(right_frame, width=self.canvas_w, height=self.canvas_h, bg="#87CEEB", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

    def search_logs(self):
        self.log_text.tag_remove("highlight", "1.0", tk.END)
        query = self.search_var.get()
        if query:
            start_pos = "1.0"
            first_hit = None
            while True:
                start_pos = self.log_text.search(query, start_pos, nocase=True, stopindex=tk.END)
                if not start_pos:
                    break
                if not first_hit:
                    first_hit = start_pos
                end_pos = f"{start_pos}+{len(query)}c"
                self.log_text.tag_add("highlight", start_pos, end_pos)
                start_pos = end_pos
            if first_hit:
                self.log_text.see(first_hit)

    def inject_fault_ui(self, f_code, f_name, r_code, r_name):
        self.api_post(f"/fault/{f_code}")
        self.root.after(2000, lambda: self.show_alarm_popup(f_name, r_code, r_name))
        
    def show_alarm_popup(self, fault_name, res_code, res_name):
        if fault_name in self.active_popups: return
        self.active_popups.add(fault_name)
        
        popup = tk.Toplevel(self.root)
        popup.title("CRITICAL ALARM")
        popup.geometry("450x200")
        popup.configure(bg="#2d3436")
        popup.attributes("-topmost", True)
        
        x = self.root.winfo_x() + (self.root.winfo_width() // 2) - 225
        y = self.root.winfo_y() + (self.root.winfo_height() // 2) - 100
        popup.geometry(f"+{x}+{y}")
        
        msg = f"⚠ SYSTEM ALARM: {fault_name.upper()} ⚠\n\nImmediate protocol execution required."
        tk.Label(popup, text=msg, bg="#2d3436", fg="#ff4757", font=("Segoe UI", 11, "bold"), wraplength=400).pack(pady=20)
        
        def resolve():
            self.api_post(f"/resolve/{res_code}")
            self.active_popups.discard(fault_name)
            popup.destroy()
            
        tk.Button(popup, text=f"EXECUTE PROTOCOL:\n[{res_name}]", bg="#27ae60", fg="white", font=("Segoe UI", 11, "bold"), width=30, height=2, command=resolve).pack()
        
        popup.focus_force()
        popup.grab_set()

    def on_sea_change(self, val): 
        self.api_post("/control/environment", {"sea_state": float(val), "ship_load": self.load_scale.get()})
    def on_load_change(self, val): 
        self.api_post("/control/environment", {"sea_state": self.sea_scale.get(), "ship_load": float(val)})
    def on_power_change(self, val): 
        if not self.motor_state.get('cyber_attack') or self.motor_state.get('local_control'):
            self.api_post("/control/demand", {"power": float(val)})

    def start_motor(self): self.api_post("/control/start")
    def stop_motor(self): 
        self.api_post("/control/stop")
        if not self.motor_state.get('cyber_attack') or self.motor_state.get('local_control'):
            self.power_scale.set(0)
    def reset_motor(self):
        self.api_post("/control/reset")
        self.power_scale.set(0)
        self.sea_scale.set(0)
        self.load_scale.set(50)

    def update_ui_loop(self):
        threading.Thread(target=self.get_api_state).start()
        
        state = self.motor_state
        if not state:
            self.vars['status'].set("OFFLINE - AWAITING REST API")
            self.info_frame.config(bg="#ff3f34")
            self.root.after(100, self.update_ui_loop)
            return

        if state.get('cyber_attack') and not state.get('local_control'):
            self.power_scale.set(state.get('power_demand', 0))

        status_txt = "ACTIVE"
        bg_col = "#485460"
        
        if state.get('has_failed'): 
            status_txt = f"FAULT! {state.get('fail_reason')}"
            bg_col = "#ff3f34"
        elif not state.get('is_running'):
            status_txt = "STANDBY"
        else:
            if state.get('cyber_attack') and not state.get('local_control'):
                status_txt = "NETWORK BREACH DETECTED!"
                bg_col = "#9b59b6"
            elif state.get('ht_leak') and not state.get('combined_cooling'):
                status_txt = "HT COOLING LEAK! TEMP RISING!"
                bg_col = "#e15f41"
                if "HT Cooling Leak" not in self.active_popups:
                    self.show_alarm_popup("HT Cooling Leak", "ht", "Combined Cooling")
            elif state.get('rail_fault') and not state.get('rail_standby'):
                status_txt = "COMMON RAIL PRESSURE DROP!"
                bg_col = "#f19066"
            elif state.get('overspeed') and state.get('governor_active'):
                status_txt = "GOVERNOR ACTIVE - OVERSPEED"
                bg_col = "#eccc68"
            elif state.get('acc_error') and not state.get('acc_recal'):
                status_txt = "ACC 2.0 EMISSION WARNING (240g/kWh)"
                bg_col = "#f3a683"
            elif state.get('tcx_failure'):
                if not state.get('tcx_bypass'):
                    status_txt = "TCX TURBO FAILURE - POWER DROP"
                    bg_col = "#ff4757" 
                else:
                    status_txt = "TCT ONLY MODE (TCX BYPASSED)"
                    bg_col = "#78e08f" 
                
        self.vars['status'].set(status_txt)
        self.info_frame.config(bg=bg_col)

        self.vars['demand'].set(f"{state.get('power_demand', 0):,.0f}")
        self.vars['output'].set(f"{state.get('power_output', 0):,.0f} / {state.get('max_power', 0):,.0f}")
        self.vars['rpm'].set(f"{state.get('rpm', 0):.1f} / 600")
        self.vars['exhaust'].set(f"{state.get('exhaust_temp', 0):.1f} / 550")
        sfc = state.get('sfc', 0)
        self.vars['fuel'].set(f"{sfc:.1f}" if sfc > 0 else "--")
        
        self.draw_animation(state)
        self.root.after(50, self.update_ui_loop) 

    def draw_animation(self, state):
        self.canvas.delete("all")
        self.anim_t += 0.05
        self.canvas.create_rectangle(0, 0, self.canvas_w, self.canvas_h, fill="#b2bec3", outline="")
        
        if state.get('cyber_attack') and not state.get('local_control'):
            if random.random() < 0.2:
                y = random.randint(0, self.canvas_h)
                h = random.randint(10, 50)
                self.canvas.create_rectangle(0, y, self.canvas_w, y+h, fill="#a29bfe", stipple="gray50")

        sea_state = state.get('sea_state', 0)
        amplitude = 5 + (sea_state * 10)
        wave_speed = 1.0 + (sea_state * 2.0)
        sea_level = self.canvas_h / 2 + 100
        
        points = [(0, self.canvas_h)]
        for x in range(0, self.canvas_w + 30, 20):
            y_offset = math.sin(x * 0.015 + self.anim_t * wave_speed) * amplitude
            y_offset += math.sin(x * 0.04 + self.anim_t * wave_speed * 1.5) * (amplitude * 0.4)
            points.append((x, sea_level + y_offset))
        points.append((self.canvas_w, self.canvas_h))
        
        center_x = self.canvas_w / 2
        ship_y_offset = math.sin(center_x * 0.015 + self.anim_t * wave_speed) * amplitude
        ship_pitch = math.cos(center_x * 0.015 + self.anim_t * wave_speed) * (sea_state * 1.5)
        
        if state.get('overspeed'): ship_pitch = 15.0 
            
        vibration = 0
        rpm = state.get('rpm', 0)
        if state.get('is_running') and not state.get('has_failed'):
            vibration = random.uniform(-1, 1) * (rpm / 600.0) * 3
            if state.get('tcx_failure') and not state.get('tcx_bypass'): vibration *= 2.0 
                
        ship_x = center_x
        actual_load = state.get('actual_load', 50)
        load_sink = (actual_load / 100.0) * 45 
        ship_y = sea_level + ship_y_offset - 30 + load_sink + vibration
        
        def transform(px, py):
            angle_rad = math.radians(ship_pitch)
            rx = px * math.cos(angle_rad) - py * math.sin(angle_rad)
            ry = px * math.sin(angle_rad) + py * math.cos(angle_rad)
            return ship_x + rx, ship_y + ry

        hull_pts = [transform(-200, -40), transform(150, -40), transform(220, 0), transform(150, 50), transform(-180, 50)]
        self.canvas.create_polygon(hull_pts, fill="#2d3436", outline="#dfe6e9", width=2)
        
        bridge_pts = [transform(-130, -90), transform(-30, -90), transform(-30, -40), transform(-130, -40)]
        self.canvas.create_polygon(bridge_pts, fill="#636e72", outline="#b2bec3", width=2)
        
        funnel_pts = [transform(-180, -110), transform(-140, -110), transform(-140, -40), transform(-180, -40)]
        self.canvas.create_polygon(funnel_pts, fill="#e17055", outline="#2d3436", width=2)
        
        if state.get('is_running') and rpm > 50:
            smoke_x, smoke_y = transform(-160, -115)
            num_particles = int(rpm / 150) + 1
            if state.get('tcx_failure') and not state.get('tcx_bypass'): num_particles *= 4
            
            for i in range(num_particles):
                sx = smoke_x - (i * 25) - (self.anim_t * 60 % 60) 
                sy = smoke_y - random.uniform(10, 40) - (i * 10)
                sr = random.uniform(8, 20)
                
                s_color = "#b2bec3"
                if state.get('tcx_failure') and not state.get('tcx_bypass'): 
                    s_color = "#2d3436"
                    sr *= 1.5
                self.canvas.create_oval(sx - sr, sy - sr, sx + sr, sy + sr, fill=s_color, outline="")

        self.canvas.create_polygon(points, fill="#0984e3", outline="#74b9ff", width=2)

if __name__ == "__main__":
    root = tk.Tk()
    app = EverllenceSimulationApp(root)
    root.mainloop()
