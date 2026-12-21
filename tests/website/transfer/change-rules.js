function move(from, to, name) {
  const source = bookings[from];
  const destination = bookings[to];
  const index = source.indexOf(name);
  if (index < 0) return "Booking not found.";
  if (destination.length >= capacity) return "That class is full.";
  if (destination.includes(name)) return "This guest already has a seat.";
  source.splice(index, 1);
  destination.push(name);
  save();
  return "";
}
