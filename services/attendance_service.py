from collections import defaultdict
from datetime import datetime

class AttendanceService:
    def __init__(self, storage):
        self.storage = storage
        self.entry_state = defaultdict(lambda: False)
        self.exit_state = defaultdict(lambda: False)

    def process(self, name, cam):
        now = datetime.now()
        date = now.strftime("%Y-%m-%d")
        time = now.strftime("%H:%M:%S")

        if cam == "ENTRY_OUT":
            self.entry_state[name] = True

        elif cam == "ENTRY_IN":
            if self.entry_state[name]:
                self.storage.save(name, date, time, "Check-in")
                print("✅ CHECK-IN:", name)
                self.entry_state[name] = False

        if cam == "EXIT_IN":
            self.exit_state[name] = True

        elif cam == "EXIT_OUT":
            if self.exit_state[name]:
                self.storage.save(name, date, time, "Check-out")
                print("🚪 CHECK-OUT:", name)
                self.exit_state[name] = False