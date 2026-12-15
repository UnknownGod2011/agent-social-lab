// QA's local check on a fresh page. The independent evaluator never reads it.
if (!reserve("Ana") || reserve("Ben") || state.confirmed !== "Ana") throw Error("Capacity");
cancelSeat();
if (state.confirmed) throw Error("Cancellation");
