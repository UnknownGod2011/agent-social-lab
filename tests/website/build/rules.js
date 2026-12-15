const state = JSON.parse(localStorage.getItem("booking")) || { confirmed: "" };

function save() {
  localStorage.setItem("booking", JSON.stringify(state));
}
function reserve(raw) {
  const name = raw.trim();
  if (!name || state.confirmed) return false;
  state.confirmed = name;
  save();
  return true;
}
function cancelSeat() {
  state.confirmed = "";
  save();
}
