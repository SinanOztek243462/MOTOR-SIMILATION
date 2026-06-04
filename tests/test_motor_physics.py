import unittest
import time
from src.api.motor_api import EverllenceMotor

class TestEverllenceMotor(unittest.TestCase):
    def setUp(self):
        self.motor = EverllenceMotor()
        self.motor.reset()

    def test_start_and_stop(self):
        self.motor.start()
        self.assertTrue(self.motor.is_running)
        self.motor.stop()
        self.assertFalse(self.motor.is_running)

    def test_governor_overspeed(self):
        """Test: Does Governor activate during overspeed?"""
        self.motor.start()
        self.motor.power_demand = 18200.0
        
        for _ in range(100):
            self.motor.update(0.1)
            
        self.motor.trigger_fault("overspeed")
        
        governor_triggered = False
        for _ in range(100):
            self.motor.update(0.1)
            if self.motor.governor_active:
                governor_triggered = True
                
        self.assertTrue(governor_triggered, "Governor must be active during overspeed.")

    def test_thermal_stress_esd(self):
        """Test: HT Leak -> ESD Tripped"""
        self.motor.start()
        self.motor.power_demand = 15000.0
        self.motor.trigger_fault("ht")
        
        for _ in range(150):
            self.motor.update(0.1)
            
        self.assertTrue(self.motor.has_failed, "Engine should trip (ESD) due to overheating.")
        self.assertIn("HT COOLING", self.motor.fail_reason)

if __name__ == "__main__":
    unittest.main()
