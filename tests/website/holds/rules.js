const guests = new Map();

function seatsLeft() {
  return 3 - guests.size;
}

function reserve(name) {
  if (!name || guests.has(name) || !seatsLeft()) return false;
  guests.set(name, "booked");
  return true;
}

function cancel(name) {
  return guests.get(name) === "booked" && guests.delete(name);
}
