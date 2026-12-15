const state = { confirmed: "", waiting: [], ...JSON.parse(localStorage.getItem("booking")) };

function save() {
  localStorage.setItem("booking", JSON.stringify(state));
}
function reserve(raw) {
  const name = raw.trim();
  const used = [state.confirmed, ...state.waiting];
  if (!name || used.some(n => n.toLowerCase() === name.toLowerCase())) return false;
  if (!state.confirmed) state.confirmed = name;
  else state.waiting.push(name);
  save();
  return true;
}
function cancelSeat() {
  state.confirmed = state.waiting.shift() || "";
  save();
}
