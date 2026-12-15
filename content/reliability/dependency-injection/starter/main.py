class BookingFlow:
    def __init__(self, record_event):
        self.record_event = record_event

    def placed(self, booking_id):
        self.record_event({"booking_id": booking_id})


recorded = []
pending = []
local = BookingFlow(recorded.append)
queued = BookingFlow(pending.append)

local.placed("booking-7")
print(recorded, pending)
queued.placed("booking-8")
print(recorded, pending)
