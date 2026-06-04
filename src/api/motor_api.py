import asyncio
from fastapi import FastAPI
from pydantic import BaseModel
import random
import logging
import math

app = FastAPI(title="Everllence SaCoS 5000 API", description="Microservice for HILS Motor Simulation")

log_file = "motor_microservice.log"
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("SaCoS5000_Microservice")

class EverllenceMotor:
    def __init__(self):
        self.model_name = "14V49/60DF"
        self.max_power_base = 18200.0  
        self.max_power = self.max_power_base
        self.max_rpm = 600.0      
        self.emergency_temp = 550.0 
        
        self.power_demand = 0.0      
        self.power_output = 0.0      
        self.rpm = 0.0               
        self.exhaust_temp = 50.0     
        self.scavenge_air_pressure = 1.0 
        self.uptime = 0.0            
        self.sfc = 0.0               
        
        self.sea_state = 0.0         
        self.water_temp = 15.0       
        self.ship_load = 50.0        
        self.actual_load = 50.0 
        
        self.is_running = False
        self.has_failed = False
        self.fail_reason = ""
        
        self.rail_fault = False; self.rail_standby = False
        self.acc_error = False; self.acc_recal = False
        self.tcx_failure = False; self.tcx_bypass = False
        self.ht_leak = False; self.combined_cooling = False
        self.cyber_attack = False; self.local_control = False
        self.overspeed = False; self.governor_active = False
        
        self.high_load_timer = 0.0 
        
    def start(self):
        if self.has_failed: 
            logger.warning("Attempted to start engine while in FAULT state.")
            return False
        self.is_running = True
        logger.info(f"Engine {self.model_name} STARTED.")
        return True
        
    def stop(self):
        self.is_running = False
        self.power_demand = 0.0
        logger.info(f"Engine {self.model_name} STOPPED.")
        
    def reset(self):
        self.is_running = False
        self.has_failed = False
        self.fail_reason = ""
        self.power_demand = 0.0
        self.power_output = 0.0
        self.rpm = 0.0
        self.exhaust_temp = self.water_temp
        self.scavenge_air_pressure = 1.0
        self.uptime = 0.0
        self.sfc = 0.0
        self.high_load_timer = 0.0
        
        self.rail_fault = False; self.rail_standby = False
        self.acc_error = False; self.acc_recal = False
        self.tcx_failure = False; self.tcx_bypass = False
        self.ht_leak = False; self.combined_cooling = False
        self.cyber_attack = False; self.local_control = False
        self.overspeed = False; self.governor_active = False
        self.max_power = self.max_power_base
        self.actual_load = self.ship_load
        logger.info("Engine parameters and faults RESET to default state.")
        
    def trigger_fault(self, fault_type):
        if fault_type == "rail": 
            self.rail_fault = True
            logger.error("FAULT INJECTED: Common Rail Drop! -> REQ PROTOCOL: [Standby HP Pump]")
        elif fault_type == "acc": 
            self.acc_error = True
            logger.error("FAULT INJECTED: ACC 2.0 Error! -> REQ PROTOCOL: [Recalibrate ACC]")
        elif fault_type == "tcx": 
            self.tcx_failure = True
            logger.error("FAULT INJECTED: TCX Turbo Failure! -> REQ PROTOCOL: [TCX Bypass (TCT)]")
        elif fault_type == "ht": 
            self.ht_leak = True
            logger.error("FAULT INJECTED: HT Cooling Leak! -> REQ PROTOCOL: [Combined Cooling]")
        elif fault_type == "cyber": 
            self.cyber_attack = True
            self.local_control = False
            logger.error("FAULT INJECTED: Cyber Attack! -> REQ PROTOCOL: [Local Control / Reboot]")
        elif fault_type == "overspeed": 
            self.overspeed = True
            logger.error("FAULT INJECTED: Overspeed (Load Drop)! -> REQ PROTOCOL: [Ballast Flooding]")

    def trigger_resolution(self, res_type):
        logger.info(f"RESOLUTION PROTOCOL ACTIVATED: {res_type.upper()}")
        if res_type == "rail": self.rail_standby = True
        elif res_type == "acc": self.acc_recal = True
        elif res_type == "tcx": self.tcx_bypass = True
        elif res_type == "ht": self.combined_cooling = True
        elif res_type == "cyber": self.local_control = True
        elif res_type == "overspeed": self.overspeed = False 

    def update(self, time_step):
        if not self.is_running or self.has_failed:
            if self.exhaust_temp > self.water_temp: self.exhaust_temp -= 2.0 * time_step
            self.rpm = max(0.0, self.rpm - 50.0 * time_step)
            self.power_output = max(0.0, self.power_output - 1000.0 * time_step)
            self.scavenge_air_pressure = max(1.0, self.scavenge_air_pressure - 0.5 * time_step)
            return

        self.uptime += time_step
        
        # Natural Faults
        if self.power_output > 17500.0 and not self.ht_leak:
            self.high_load_timer += time_step
            if self.high_load_timer > 15.0:
                logger.critical("THERMAL STRESS DETECTED! Running at MAX LOAD > 15s caused a pipe burst.")
                self.trigger_fault("ht")
        else:
            self.high_load_timer = max(0.0, self.high_load_timer - time_step)

        if self.cyber_attack and not self.local_control:
            if random.random() < 0.05: 
                self.power_demand = random.choice([0.0, self.max_power_base, self.max_power_base/2])

        current_max_power = self.max_power_base
        if self.rail_fault and not self.rail_standby:
            current_max_power = self.max_power_base / 2.0
        if self.tcx_failure:
            if not self.tcx_bypass: current_max_power = 10000.0
            else: current_max_power = 14000.0
                
        self.max_power = current_max_power
        if self.power_output > self.max_power:
            self.power_output -= 1500.0 * time_step 

        if self.ht_leak and not self.combined_cooling:
            self.exhaust_temp += 40.0 * time_step 
            if self.exhaust_temp >= self.emergency_temp:
                self.has_failed = True
                self.fail_reason = "HT COOLING LEAK - ESD TRIPPED (Overheating)"
                logger.critical(f"EMERGENCY SHUTDOWN (ESD): {self.fail_reason}")
                self.stop()
                return
        
        if self.overspeed:
            self.actual_load = 0.0 
        else:
            self.actual_load = self.ship_load

        inertia_factor = 0.5 - ((self.actual_load / 100.0) * 0.4) 
        diff = self.power_demand - self.power_output
        self.power_output += diff * inertia_factor * time_step
        
        if self.rpm > 615.0: 
            if not self.governor_active: logger.warning("SPEED GOVERNOR ACTIVATED - Fuel cut initiated.")
            self.governor_active = True
            self.power_output *= 0.8
        else:
            if self.governor_active: logger.info("SPEED GOVERNOR DEACTIVATED - RPM normalized.")
            self.governor_active = False

        load_factor = self.power_output / self.max_power_base
        
        resistance_multiplier = 1.0
        if not self.overspeed:
            resistance_multiplier = 1.0 - (self.sea_state * 0.03) 
        else:
            resistance_multiplier = 1.2 
            
        if self.max_power_base > 0:
            target_rpm = self.max_rpm * (load_factor ** (1/3)) * resistance_multiplier if load_factor > 0 else 0.0
            self.rpm += (target_rpm - self.rpm) * 1.5 * time_step
        
        if not (self.ht_leak and not self.combined_cooling):
            target_temp = self.water_temp + 35.0 + (load_factor * 450.0)
            cooling_efficiency = 1.0 - (self.water_temp / 100.0) 
            temp_diff = target_temp - self.exhaust_temp
            self.exhaust_temp += temp_diff * 0.1 * cooling_efficiency * time_step
        
        if self.exhaust_temp >= self.emergency_temp:
            self.has_failed = True
            self.fail_reason = f"EMERGENCY SHUTDOWN! Exhaust Overheating ({self.exhaust_temp:.1f}°C)"
            logger.critical(f"EMERGENCY SHUTDOWN (ESD): Exhaust temp exceeded {self.emergency_temp}°C")
            self.stop()
            return
            
        base_pressure = 1.0 + (load_factor * 3.5)
        if self.tcx_failure and not self.tcx_bypass: base_pressure *= 0.5
        elif self.tcx_failure and self.tcx_bypass: base_pressure *= 0.8
        self.scavenge_air_pressure = base_pressure + random.uniform(-0.05, 0.05)
        
        if load_factor < 0.1: current_sfc = 240.0
        elif load_factor < 0.5: current_sfc = 195.0
        elif load_factor >= 0.8 and load_factor <= 0.9: current_sfc = 171.0
        else: current_sfc = 175.0
        
        if self.acc_error and not self.acc_recal:
            current_sfc = 240.0 
            
        if self.power_output > 50.0: self.sfc = current_sfc
        else: self.sfc = 0.0


# Initialize Motor globally
motor = EverllenceMotor()

@app.on_event("startup")
async def startup_event():
    logger.info("Starting background physics loop...")
    asyncio.create_task(physics_loop())

async def physics_loop():
    while True:
        motor.update(0.05)
        await asyncio.sleep(0.05)

@app.get("/status")
def get_status():
    return {
        "model_name": motor.model_name,
        "is_running": motor.is_running,
        "has_failed": motor.has_failed,
        "fail_reason": motor.fail_reason,
        "power_demand": motor.power_demand,
        "power_output": motor.power_output,
        "max_power": motor.max_power,
        "rpm": motor.rpm,
        "exhaust_temp": motor.exhaust_temp,
        "sfc": motor.sfc,
        "sea_state": motor.sea_state,
        "ship_load": motor.ship_load,
        "actual_load": motor.actual_load,
        
        "cyber_attack": motor.cyber_attack,
        "local_control": motor.local_control,
        "ht_leak": motor.ht_leak,
        "combined_cooling": motor.combined_cooling,
        "rail_fault": motor.rail_fault,
        "rail_standby": motor.rail_standby,
        "overspeed": motor.overspeed,
        "governor_active": motor.governor_active,
        "acc_error": motor.acc_error,
        "acc_recal": motor.acc_recal,
        "tcx_failure": motor.tcx_failure,
        "tcx_bypass": motor.tcx_bypass
    }

class DemandModel(BaseModel):
    power: float

@app.post("/control/demand")
def set_demand(demand: DemandModel):
    if not motor.cyber_attack or motor.local_control:
        motor.power_demand = demand.power
    return {"status": "ok"}

class EnvironmentModel(BaseModel):
    sea_state: float
    ship_load: float

@app.post("/control/environment")
def set_environment(env: EnvironmentModel):
    motor.sea_state = env.sea_state
    motor.ship_load = env.ship_load
    return {"status": "ok"}

@app.post("/control/start")
def start_motor():
    motor.start()
    return {"status": "ok"}

@app.post("/control/stop")
def stop_motor():
    motor.stop()
    return {"status": "ok"}

@app.post("/control/reset")
def reset_motor():
    motor.reset()
    return {"status": "ok"}

@app.post("/fault/{fault_type}")
def inject_fault(fault_type: str):
    motor.trigger_fault(fault_type)
    return {"status": "fault injected"}

@app.post("/resolve/{res_type}")
def resolve_fault(res_type: str):
    motor.trigger_resolution(res_type)
    return {"status": "resolution applied"}
