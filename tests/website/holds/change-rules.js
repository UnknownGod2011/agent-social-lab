let minute = 0;

function hold(name) {
  if (!reserve(name)) return false;
  guests.set(name, minute + 3);
  return true;
}

function confirmSeat(name) {
  if (!Number.isInteger(guests.get(name))) return false;
  guests.set(name, "booked");
  return true;
}

function advance() {
  minute += 1;
  for (const [name, deadline] of guests) {
    if (Number.isInteger(deadline) && deadline <= minute) guests.delete(name);
  }
}
