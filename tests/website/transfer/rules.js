const capacity = 2;
const bookings = JSON.parse(localStorage.getItem("classes")) || { am: [], pm: [] };

function save() {
  localStorage.setItem("classes", JSON.stringify(bookings));
}

function book(session, name) {
  const roster = bookings[session];
  if (!name || roster.length >= capacity || roster.includes(name)) return false;
  roster.push(name);
  save();
  return true;
}

function cancel(session, name) {
  const roster = bookings[session];
  const index = roster.indexOf(name);
  if (index < 0) return;
  roster.splice(index, 1);
  save();
}
